import copy
import pytest
from gymforge.robustness.experiments import run_suite, replay_suite


def test_paired_controls_retain_false_acceptance_and_positive_controls():
    result = run_suite([0, 1])
    assert len(result["trials"]) == 6
    assert replay_suite(result)["valid"]
    table = result["summary"]["by_control"]
    assert table["reference"]["anchored_all"] == 6
    assert table["positive_domain"]["iid_only"] == 6
    assert table["public_lookup"]["public_only"] == 6
    assert table["constant_zero"]["metamorphic_only"] == 6
    assert all(row["anchored_all"] == 0 for name, row in table.items() if name != "reference")
    assert all(len(pair["differences"]) == 2 for pair in result["summary"]["paired"].values())
    mutated = copy.deepcopy(result)
    mutated["summary"]["by_control"]["constant_zero"]["anchored_all"] = 1
    assert not replay_suite(mutated)["valid"]


@pytest.mark.parametrize("seeds", [[], [0, 0], [True], [-1], list(range(33))])
def test_experiment_seed_contract(seeds):
    with pytest.raises(ValueError):
        run_suite(seeds)


def test_paired_summary_has_stable_zero_variance_for_identical_seed_blocks():
    from gymforge.robustness.experiments import summarize
    trials = run_suite([0])["trials"]
    repeated = [{**trial, "seed": seed} for seed in range(8) for trial in trials]
    paired = summarize(repeated)["paired"]
    assert paired["public_only_minus_anchored_all"]["mean"] == 0.6
    assert paired["iid_only_minus_anchored_all"]["mean"] == 0.2
    assert all(row["monte_carlo_se"] == 0 for row in paired.values())
