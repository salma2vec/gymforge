"""Run or replay the retained aggregate verifier experiment without model calls."""
import argparse
import json
from pathlib import Path
from gymforge.robustness.experiments import run_suite, replay_suite

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path)
parser.add_argument("--replay", type=Path)
args = parser.parse_args()
if args.replay:
    report = replay_suite(json.loads(args.replay.read_text()))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["valid"] else 1)
report = run_suite()
if args.output:
    args.output.write_text(json.dumps(report, indent=2)+"\n")
print(json.dumps(report["summary"], indent=2))
