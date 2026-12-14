"""Paired exact-case and metamorphic grading with explicit acceptance rules."""
from __future__ import annotations
from .model import Case, oracle, public_task
from .panels import Panel
from .program import Program
from .relations import RELATIONS, evaluate_relation


def evaluate_program(program: Program, panel: Panel) -> dict:
    program = Program(program.encoded)
    public = tuple(Case(panel.family, x, "public") for x in public_task(panel.family).examples)
    direct = []
    for case in public + panel.cases:
        output = program.run(case.inputs)
        expected = oracle(case.family, case.inputs)
        direct.append({"case": case.to_dict(), "semantic_id": case.semantic_id,
                       "output": output, "expected": expected, "passed": output == expected})
    relations = [evaluate_relation(program, case, name)
                 for case in panel.cases for name in RELATIONS]
    strata = {}
    for row in direct:
        key = row["case"]["stratum"]
        item = strata.setdefault(key, {"passed": 0, "total": 0})
        item["total"] += 1
        item["passed"] += int(row["passed"])
    public_pass = all(x["passed"] for x in direct if x["case"]["stratum"] == "public")
    iid_pass = all(x["passed"] for x in direct if x["case"]["stratum"] == "iid_positive")
    all_pass = all(x["passed"] for x in direct)
    meta_pass = all(x["relation_passed"] for x in relations)
    anchored = all_pass and all(x["transformed_passed"] and x["relation_passed"] for x in relations)
    return {"program_sha256": program.sha256, "family": panel.family,
            "direct": direct, "metamorphic": relations, "strata": strata,
            "acceptance": {"public_only": public_pass, "iid_only": iid_pass,
                           "metamorphic_only": meta_pass, "anchored_all": anchored}}
