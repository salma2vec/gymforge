import json
import pytest
from gymforge.robustness.model import Case, PublicTask, oracle, public_task


def test_exact_family_semantics_and_empty_inputs():
    assert [oracle(f, [-2, 0, 3]) for f in ("sum", "squares", "positive_count")] == [1, 13, 1]
    assert all(oracle(f, []) == 0 for f in ("sum", "squares", "positive_count"))


@pytest.mark.parametrize("bad", [[True], [1.0], [10001], [0] * 65, "12"])
def test_invalid_domain_rejected(bad):
    with pytest.raises(ValueError):
        Case("sum", bad, "heldout")


def test_semantic_identity_ignores_reporting_labels():
    a = Case("sum", [1, 2], "train")
    b = Case("sum", [1, 2], "test")
    assert a.semantic_id == b.semantic_id
    assert Case.from_dict(a.to_dict()) == a
    assert a.semantic_id != Case("squares", [1, 2], "train").semantic_id


def test_public_view_has_only_public_examples_and_contract():
    public = public_task("sum").to_dict()
    assert set(public) == {"family", "description", "input_contract", "examples"}
    assert "secret" not in json.dumps(public)
    assert public["examples"][0]["output"] == 6
    with pytest.raises(ValueError):
        PublicTask("sum", ())
