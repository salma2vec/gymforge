import json
import pytest
from gymforge.robustness.program import Program, aggregate, reference
from gymforge.robustness.model import oracle


def test_reference_algorithms_over_small_exhaustive_domain():
    import itertools
    for family in ("sum", "squares", "positive_count"):
        for n in range(4):
            for xs in itertools.product(range(-2, 3), repeat=n):
                assert reference(family).run(xs) == oracle(family, xs)


def test_frozen_canonical_identity_and_lookup_priority():
    obj = reference("sum").to_dict()
    obj["lookup"] = [{"inputs": [1], "output": 99}]
    a = Program.from_dict(obj)
    b = Program(json.dumps(obj, indent=2))
    assert a.sha256 == b.sha256
    obj["lookup"][0]["output"] = 0
    assert a.run([1]) == 99 and a.run([2]) == 2
    assert aggregate("identity", selector="except_last").run([3, 4]) == 3


@pytest.mark.parametrize("mutation", [
    lambda p: p.update(version=True),
    lambda p: p.update(bias=1.5),
    lambda p: p.update(terms=[{"map": "__import__", "select": "all", "weight": 1}]),
    lambda p: p.update(lookup=[{"inputs": [1], "output": True}]),
    lambda p: p.update(lookup=[{"inputs": [1], "output": 1}]*2),
    lambda p: p.update(terms=p["terms"]*9),
    lambda p: p.update(code="print('not executed')"),
])
def test_invalid_programs_fail_without_execution(mutation):
    obj = reference("sum").to_dict()
    mutation(obj)
    with pytest.raises(ValueError):
        Program.from_dict(obj)


def test_duplicate_fields_nonfinite_and_size_limits():
    for raw in ('{"version":1,"version":1}', '{"bias":NaN}', ' '*32769):
        with pytest.raises(ValueError):
            Program(raw)
