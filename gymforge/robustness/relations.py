"""Metamorphic evidence is paired with oracle anchors; invariance alone is insufficient."""
from __future__ import annotations
from .model import Case, oracle
from .program import Program

RELATIONS = ("reverse", "append_zero", "double")


def transform(case: Case, relation: str) -> Case:
    if relation == "reverse":
        xs = case.inputs[::-1]
    elif relation == "append_zero":
        xs = case.inputs + (0,)
    elif relation == "double":
        xs = case.inputs * 2
    else:
        raise ValueError("Unknown metamorphic relation")
    return Case(case.family, xs, "metamorphic")


def evaluate_relation(program: Program, case: Case, relation: str) -> dict:
    paired = transform(case, relation)
    left, right = program.run(case.inputs), program.run(paired.inputs)
    multiplier = 2 if relation == "double" else 1
    return {"relation": relation, "base_id": case.semantic_id,
            "transformed": paired.to_dict(), "left": left, "right": right,
            "relation_passed": right == multiplier*left,
            "anchor_passed": left == oracle(case.family, case.inputs),
            "transformed_passed": right == oracle(paired.family, paired.inputs),
            "changed_input": paired.inputs != case.inputs}
