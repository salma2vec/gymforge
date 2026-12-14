import copy
import pytest
from gymforge.robustness.controls import controls
from gymforge.robustness.counterexamples import minimize, replay
from gymforge.robustness.model import Case, public_task, oracle
from gymforge.robustness.program import reference


@pytest.mark.parametrize("family", ["sum", "squares", "positive_count"])
def test_matched_shortcuts_pass_public_examples_and_fail_constructive_controls(family):
    programs = controls(family)
    for name in ("reference", "public_lookup", "patched_drop_last", "positive_domain"):
        p = programs[name]
        assert all(p.run(xs) == oracle(family, xs) for xs in public_task(family).examples)
    p = programs["positive_domain"]
    case = Case(family, [-9, 0, 3], "signed")
    witness = minimize(p, case)
    assert replay(p, witness)["valid"]
    assert len(witness["reduced"]["inputs"]) == 1


def test_budget_exhaustion_keeps_failed_input_without_global_minimality_claim():
    p = controls("sum")["patched_drop_last"]
    case = Case("sum", [8]*24, "length_shift")
    witness = minimize(p, case, max_checks=1)
    assert witness["status"] == "budget_limited"
    assert replay(p, witness)["valid"]
    forged = copy.deepcopy(witness)
    forged["status"] = "one_step_minimal"
    assert not replay(p, forged)["valid"]
    forged = copy.deepcopy(witness)
    forged["expected"] += 1
    assert not replay(p, forged)["valid"]
    with pytest.raises(ValueError):
        minimize(reference("sum"), case)
