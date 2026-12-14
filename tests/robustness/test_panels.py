import pytest
from gymforge.robustness.model import Case, public_task
from gymforge.robustness.panels import build_panel, commitment, assert_disjoint


def test_panel_reproducibility_coverage_and_semantic_disjointness():
    secret = bytes(range(32))
    a = build_panel("trial", "sum", secret)
    assert a == build_panel("trial", "sum", secret)
    assert len(a.cases) == 16
    assert {x.stratum for x in a.cases} == {"iid_positive", "signed", "length_shift", "zero_boundary"}
    assert_disjoint(a.cases, tuple(Case("sum", x, "public") for x in public_task("sum").examples))
    assert a != build_panel("trial-b", "sum", secret)
    assert a != build_panel("trial", "sum", bytes(reversed(range(32))))


def test_commitment_is_domain_separated_and_challenge_bound():
    a = commitment("a", bytes(32))
    assert len(a) == 64 and a != commitment("b", bytes(32))
    assert a != commitment("a", bytes([1])*32)
    for secret in (bytes(31), "a"*32):
        with pytest.raises(ValueError):
            commitment("a", secret)


def test_relabelling_does_not_avoid_overlap_detection():
    with pytest.raises(ValueError, match="Overlapping"):
        assert_disjoint((Case("sum", (1,), "train"),), (Case("sum", (1,), "heldout"),))
