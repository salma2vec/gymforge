"""Reproducible known-control experiments with seed-blocked paired comparisons."""
from __future__ import annotations
import hashlib
import math
from pathlib import Path
from .audit import audit_report
from .controls import controls
from .counterexamples import minimize, replay
from .model import Case, FAMILIES, digest
from .protocol import Challenge

METHODS = ("public_only", "iid_only", "metamorphic_only", "anchored_all")
SOURCES = ("model.py", "program.py", "panels.py", "relations.py", "protocol.py",
           "evaluation.py", "audit.py", "controls.py", "counterexamples.py", "experiments.py")


def source_hashes():
    root = Path(__file__).parent
    return {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in SOURCES}


def _trial(seed: int, family: str) -> dict:
    challenge_id = f"controls-{seed}-{family}"
    # Published deterministic seeds are appropriate for retrospective controls,
    # never for a fresh prospective challenge against an adaptive participant.
    secret = hashlib.sha256(f"gymforge/retrospective-controls/{seed}/{family}".encode()).digest()
    c = Challenge(challenge_id, family, secret=secret, public_query_budget=6)
    programs = controls(family)
    for name, program in programs.items():
        c.score_public(program)
        c.submit(name, program)
    c.freeze()
    c.evaluate()
    report = c.reveal()
    checked = audit_report(report)
    if not checked["valid"]:
        raise RuntimeError("Generated report failed independent audit")
    outcomes = {}
    for name, result in report["results"].items():
        failed = next((r for r in result["direct"] if not r["passed"]), None)
        witness = minimize(programs[name], Case.from_dict(failed["case"])) if failed else None
        if witness and not replay(programs[name], witness)["valid"]:
            raise RuntimeError("Counterexample did not replay")
        outcomes[name] = {"program_sha256": programs[name].sha256,
                          "acceptance": result["acceptance"], "strata": result["strata"],
                          "counterexample": witness}
    return {"seed": seed, "family": family, "challenge_id": challenge_id,
            "commitment": report["commitment"], "secret_hex": secret.hex(),
            "full_report_sha256": report["sha256"], "event_tip": report["events"][-1]["hash"],
            "audited": True, "outcomes": outcomes}


def summarize(trials: list[dict]) -> dict:
    by_control, blocks = {}, {}
    for trial in trials:
        seed = trial["seed"]
        block = blocks.setdefault(seed, {m: [0, 0] for m in METHODS})
        for name, outcome in trial["outcomes"].items():
            row = by_control.setdefault(name, {"trials": 0, **{m: 0 for m in METHODS}})
            row["trials"] += 1
            for method in METHODS:
                row[method] += int(outcome["acceptance"][method])
                if name != "reference":
                    # Each named negative control has a concrete retained failure.
                    if outcome["counterexample"] is None:
                        raise ValueError("Negative control lacks a failed-input witness")
                    block[method][0] += int(outcome["acceptance"][method])
                    block[method][1] += 1
    paired = {}
    for method in METHODS[:-1]:
        differences = [v[method][0]/v[method][1]-v["anchored_all"][0]/v["anchored_all"][1]
                       for _, v in sorted(blocks.items())]
        # math.fsum is explicit across Python3.11/3.12; built-in sum changed its
        # float summation algorithm in3.12 and altered archived report digests.
        mean = math.fsum(differences)/len(differences)
        mcse = (math.sqrt(math.fsum((x-mean)**2 for x in differences)/(len(differences)-1)/len(differences))
                if len(differences) > 1 else None)
        paired[method+"_minus_anchored_all"] = {
            "unit": "seed_block_false_acceptance_fraction", "seed_blocks": len(differences),
            "differences": differences, "mean": mean, "monte_carlo_se": mcse}
    return {"by_control": by_control, "paired": paired,
            "scope": "Fixed known controls; seed blocks vary cases. No population or model-safety inference."}


def run_suite(seeds=tuple(range(8))) -> dict:
    seeds = tuple(seeds)
    if not 1 <= len(seeds) <= 32 or len(set(seeds)) != len(seeds) or any(
            type(s) is not int or not 0 <= s < 2**32 for s in seeds):
        raise ValueError("Expected one to32 distinct bounded integer seeds")
    trials = [_trial(seed, family) for seed in seeds for family in FAMILIES]
    report = {"protocol": "aggregate-controls-v1", "mode": "retrospective_known_controls",
              "seeds": list(seeds), "source_sha256": source_hashes(), "trials": trials,
              "summary": summarize(trials)}
    report["sha256"] = digest(report)
    return report


def replay_suite(report: dict) -> dict:
    try:
        if not isinstance(report, dict) or set(report) != {
                "protocol", "mode", "seeds", "source_sha256", "trials", "summary", "sha256"}:
            raise ValueError("Invalid experiment fields")
        if report["source_sha256"] != source_hashes():
            raise ValueError("Source hashes changed")
        expected = run_suite(report["seeds"])
        if digest(report) != digest(expected):
            raise ValueError("Experiment does not exactly replay")
        return {"valid": True, "trials": len(report["trials"]), "summary": expected["summary"]}
    except (ValueError, TypeError, KeyError, RuntimeError) as error:
        return {"valid": False, "error": str(error)}
