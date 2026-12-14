import itertools
import pytest
from gymforge.robustness.model import Case
from gymforge.robustness.program import Program, aggregate, reference
from gymforge.robustness.relations import RELATIONS, evaluate_relation, transform


def test_relations_hold_for_all_reference_families_on_small_domain():
    for family, xs, relation in itertools.product(
            ("sum", "squares", "positive_count"), itertools.product(range(-1, 2), repeat=3), RELATIONS):
        result = evaluate_relation(reference(family), Case(family, xs, "test"), relation)
        assert result["relation_passed"] and result["anchor_passed"] and result["transformed_passed"]


def test_zero_shortcut_passes_relations_but_fails_oracle_anchor():
    zero = Program.from_dict({"version": 1, "bias": 0, "terms": [], "lookup": []})
    for relation in RELATIONS:
        result = evaluate_relation(zero, Case("sum", [1, 2], "test"), relation)
        assert result["relation_passed"] and not result["anchor_passed"]


def test_order_shortcut_exposed_and_noop_transforms_identified():
    result = evaluate_relation(aggregate("identity", selector="first"), Case("sum", [1, 3], "test"), "reverse")
    assert not result["relation_passed"]
    assert not evaluate_relation(reference("sum"), Case("sum", [1], "test"), "reverse")["changed_input"]
    with pytest.raises(ValueError):
        transform(Case("sum", [1]*64, "test"), "double")
