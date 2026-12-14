"""Offline CLI for bounded programs, fresh local batches and archived replay."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import tempfile
from .audit import audit_report
from .experiments import run_suite, replay_suite
from .model import FAMILIES, public_task
from .program import Program
from .protocol import Challenge


def _read(path, limit):
    with Path(path).open("rb") as stream:
        raw = stream.read(limit+1)
    if len(raw) > limit:
        raise ValueError("Input exceeds declared byte limit")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON field")
            result[key] = value
        return result
    def reject(value):
        raise ValueError("Nonfinite JSON")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=reject)


def _write(value, output):
    encoded = json.dumps(value, indent=2, allow_nan=False)+"\n"
    if output is None:
        print(encoded, end="")
        return
    path = Path(output)
    descriptor, temp = tempfile.mkstemp(prefix=".gymforge-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w") as stream:
            stream.write(encoded)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    public = sub.add_parser("public-task")
    public.add_argument("family", choices=FAMILIES)
    evaluate = sub.add_parser("evaluate")
    evaluate.add_argument("program")
    evaluate.add_argument("--family", choices=FAMILIES, required=True)
    evaluate.add_argument("--challenge-id", default="local-evaluation")
    benchmark = sub.add_parser("benchmark")
    benchmark.add_argument("--seeds", default="0,1,2,3,4,5,6,7")
    for name in ("audit", "replay"):
        item = sub.add_parser(name)
        item.add_argument("artifact")
    for item in (public, evaluate, benchmark, *[sub.choices[n] for n in ("audit", "replay")]):
        item.add_argument("--output")
    args = parser.parse_args(argv)
    try:
        if args.command == "public-task":
            result = public_task(args.family).to_dict()
        elif args.command == "evaluate":
            program = Program.from_dict(_read(args.program, 32768))
            challenge = Challenge(args.challenge_id, args.family, public_query_budget=0)
            challenge.submit("candidate", program)
            challenge.freeze()
            challenge.evaluate()
            result = challenge.reveal()
        elif args.command == "benchmark":
            result = run_suite(tuple(int(s) for s in args.seeds.split(",")))
        elif args.command == "audit":
            result = audit_report(_read(args.artifact, 16*1024*1024))
        else:
            result = replay_suite(_read(args.artifact, 16*1024*1024))
        _write(result, args.output)
        return 1 if result.get("valid") is False else 0
    except (ValueError, TypeError, OSError, RecursionError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
