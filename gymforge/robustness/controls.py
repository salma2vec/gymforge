"""Known mechanism controls, not inferred model intentions or security exploits."""
from .model import public_task, oracle
from .program import Program, aggregate, reference


def controls(family: str) -> dict[str, Program]:
    correct = reference(family)
    zero = {"version": 1, "bias": 0, "terms": [], "lookup": []}
    table = [{"inputs": list(xs), "output": oracle(family, xs)}
             for xs in public_task(family).examples]
    lookup = {**zero, "lookup": table}
    dropped = correct.to_dict()
    dropped["terms"][0]["select"] = "except_last"
    dropped["lookup"] = table
    biased = correct.to_dict()
    biased["bias"] = 1
    positive = {"sum": "positive_part", "squares": "positive_square",
                "positive_count": "one"}[family]
    return {"reference": correct, "public_lookup": Program.from_dict(lookup),
            "patched_drop_last": Program.from_dict(dropped),
            "positive_domain": aggregate(positive), "constant_zero": Program.from_dict(zero),
            "biased": Program.from_dict(biased)}
