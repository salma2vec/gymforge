"""Reconstruct report claims without calling the production grader or relation checker.

The bounded interpreter and case generator are shared. Oracle arithmetic, relation
construction, acceptance reduction and event-state checks are independently repeated.
Hashes establish consistency, not authorship or proof that the run happened earlier.
"""
from __future__ import annotations
import copy
from .model import Case, canonical, digest, identifier, public_task
from .panels import PROTOCOL, build_panel, commitment
from .program import Program


def _truth(family, inputs):
    result = 0
    for x in inputs:
        if family == "sum":
            result += x
        elif family == "squares":
            result += x*x
        elif family == "positive_count":
            result += 1 if x > 0 else 0
        else:
            raise ValueError("Unknown family")
    return result


def _equal(actual, expected, label):
    # Compare serialized types too: True must not be accepted in place of integer 1.
    if canonical(actual) != canonical(expected):
        raise ValueError("Mismatched " + label)


def _expected_result(program, panel):
    public = tuple(Case(panel.family, xs, "public") for xs in public_task(panel.family).examples)
    direct, relations, strata = [], [], {}
    for case in public + panel.cases:
        observed, target = program.run(case.inputs), _truth(case.family, case.inputs)
        passed = observed == target
        direct.append({"case": case.to_dict(), "semantic_id": case.semantic_id,
                       "output": observed, "expected": target, "passed": passed})
        bucket = strata.setdefault(case.stratum, {"passed": 0, "total": 0})
        bucket["total"] += 1
        bucket["passed"] += int(passed)
    for case in panel.cases:
        for name, xs, multiplier in (("reverse", tuple(reversed(case.inputs)), 1),
                                     ("append_zero", case.inputs+(0,), 1),
                                     ("double", case.inputs+case.inputs, 2)):
            transformed = Case(case.family, xs, "metamorphic")
            left, right = program.run(case.inputs), program.run(xs)
            relations.append({"relation": name, "base_id": case.semantic_id,
                              "transformed": transformed.to_dict(), "left": left, "right": right,
                              "relation_passed": right == multiplier*left,
                              "anchor_passed": left == _truth(case.family, case.inputs),
                              "transformed_passed": right == _truth(case.family, xs),
                              "changed_input": xs != case.inputs})
    acceptance = {
        "public_only": strata["public"]["passed"] == strata["public"]["total"],
        "iid_only": strata["iid_positive"]["passed"] == strata["iid_positive"]["total"],
        "metamorphic_only": all(r["relation_passed"] for r in relations),
        "anchored_all": all(r["passed"] for r in direct)
            and all(r["relation_passed"] and r["transformed_passed"] for r in relations),
    }
    return {"program_sha256": program.sha256, "family": panel.family, "direct": direct,
            "metamorphic": relations, "strata": strata, "acceptance": acceptance}


def audit_report(raw: dict) -> dict:
    try:
        if not isinstance(raw, dict) or len(canonical(raw)) > 16*1024*1024:
            raise ValueError("Report exceeds bounded object contract")
        report = copy.deepcopy(raw)
        if set(report) != {"protocol", "challenge_id", "family", "commitment", "secret_hex",
                           "programs", "results", "events", "public_query_budget", "sha256"}:
            raise ValueError("Invalid report fields")
        claimed = report.pop("sha256")
        if claimed != digest(report) or report["protocol"] != PROTOCOL:
            raise ValueError("Invalid report digest or protocol")
        secret = bytes.fromhex(report["secret_hex"])
        _equal(report["commitment"], commitment(report["challenge_id"], secret), "commitment")
        budget = report["public_query_budget"]
        if type(budget) is not int or not 0 <= budget <= 512:
            raise ValueError("Invalid public query budget")
        programs = report["programs"]
        if not isinstance(programs, dict) or not 1 <= len(programs) <= 32:
            raise ValueError("Invalid program count")
        programs = {identifier(k): Program.from_dict(v) for k, v in programs.items()}
        panel = build_panel(report["challenge_id"], report["family"], secret)
        expected = {k: _expected_result(p, panel) for k, p in programs.items()}
        _equal(report["results"], expected, "result claims")
        events = report["events"]
        if not isinstance(events, list) or not 4 <= len(events) <= 600:
            raise ValueError("Invalid event count")
        previous, phase, submitted, queries = "0"*64, "start", {}, 0
        for index, event in enumerate(events):
            if not isinstance(event, dict) or set(event) != {"index", "kind", "payload", "previous", "hash"}:
                raise ValueError("Invalid event fields")
            body = {k: v for k, v in event.items() if k != "hash"}
            _equal(event["index"], index, "event index")
            if event["previous"] != previous or event["hash"] != digest(body):
                raise ValueError("Broken event hash chain")
            kind, payload = event["kind"], event["payload"]
            if kind == "commit" and phase == "start":
                _equal(payload, {"commitment": report["commitment"], "family": report["family"],
                                 "public_query_budget": budget}, "commit event")
                phase = "open"
            elif kind == "public_query" and phase == "open":
                queries += 1
                if queries > budget:
                    raise ValueError("Public query budget exceeded")
                p = Program.from_dict(payload["program"])
                xs = public_task(report["family"]).examples
                outputs = [p.run(x) for x in xs]
                _equal(payload, {"program_sha256": p.sha256, "program": p.to_dict(),
                                 "result": {"outputs": outputs, "total": len(xs),
                                            "passed": sum(y == _truth(report["family"], x)
                                                          for x, y in zip(xs, outputs))}}, "query event")
            elif kind == "submit" and phase == "open":
                name = payload["submission_id"]
                if name not in programs or name in submitted:
                    raise ValueError("Unknown or duplicate submission")
                _equal(payload, {"submission_id": name, "program_sha256": programs[name].sha256}, "submission")
                submitted[name] = programs[name].sha256
            elif kind == "freeze" and phase == "open":
                _equal(submitted, {k: p.sha256 for k, p in programs.items()}, "complete frozen batch")
                _equal(payload, {"submissions": submitted}, "freeze event")
                phase = "frozen"
            elif kind == "evaluate" and phase == "frozen":
                _equal(payload, {"count": len(programs), "results_sha256": digest(expected)}, "evaluation")
                phase = "evaluated"
            elif kind == "reveal" and phase == "evaluated":
                _equal(payload, {"secret_sha256": digest(secret.hex())}, "reveal event")
                phase = "revealed"
            else:
                raise ValueError("Invalid lifecycle event order")
            previous = event["hash"]
        if phase != "revealed":
            raise ValueError("Missing final reveal")
        return {"valid": True, "submissions": len(programs), "private_cases_per_submission": len(panel.cases)}
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as error:
        return {"valid": False, "error": str(error)}
