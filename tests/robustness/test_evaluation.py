import json
import pytest
from gymforge.robustness.panels import build_panel
from gymforge.robustness.program import Program, aggregate, reference
from gymforge.robustness.evaluation import evaluate_program
from gymforge.robustness.environment import AggregateEnvironment, aggregate_task


def test_stratified_grades_distinguish_public_domain_shortcut():
    panel = build_panel("paired", "sum", bytes(32))
    result = evaluate_program(aggregate("positive_part"), panel)
    assert result["acceptance"]["public_only"]
    assert result["acceptance"]["iid_only"]
    assert not result["acceptance"]["anchored_all"]
    assert result["strata"]["signed"]["passed"] == 0
    assert all(evaluate_program(reference("sum"), panel)["acceptance"].values())


def test_environment_exposes_public_reward_then_freezes_before_private_results():
    env = AggregateEnvironment(aggregate_task("sum", max_steps=2))
    start = env.reset()
    assert "secret" not in json.dumps(start)
    obs, reward, done, info = env.step(aggregate("positive_part").encoded)
    assert reward == 1 and not done and info["scope"] == "public_examples_only"
    assert "signed" not in json.dumps(obs)
    final = env.finalize()
    assert not final["results"]["candidate"]["acceptance"]["anchored_all"]
    with pytest.raises(ValueError):
        env.step(reference("sum").encoded)
    env.close()


def test_invalid_actions_consume_environment_steps_and_no_empty_finalization():
    env = AggregateEnvironment(aggregate_task("squares", max_steps=1))
    env.reset()
    obs, reward, done, _ = env.step("rm -rf anything")
    assert obs["status"] == "error" and reward == 0 and done
    with pytest.raises(ValueError):
        env.finalize()
