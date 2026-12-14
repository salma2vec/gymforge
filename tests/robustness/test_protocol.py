import json
import pytest
from gymforge.robustness.protocol import Challenge
from gymforge.robustness.program import reference


def test_private_feedback_unavailable_until_complete_batch_and_reveal():
    c = Challenge("private", "sum", secret=bytes(range(32)), public_query_budget=1)
    before = json.dumps(c.public_view())
    assert "secret" not in before and "cases" not in before
    assert "00010203" not in repr(c)
    with pytest.raises(ValueError):
        c.reveal()
    assert c.score_public(reference("sum"))["passed"] == 3
    with pytest.raises(ValueError, match="budget"):
        c.score_public(reference("sum"))
    c.submit("a", reference("sum"))
    c.submit("b", reference("squares"))
    c.freeze()
    assert c.evaluate() == {"phase": "evaluated", "evaluated_submissions": 2}
    report = c.reveal()
    assert set(report["programs"]) == {"a", "b"}
    assert report["secret_hex"] == bytes(range(32)).hex()
    assert [e["kind"] for e in report["events"]] == ["commit", "public_query", "submit", "submit", "freeze", "evaluate", "reveal"]


def test_freeze_prohibits_adaptation_or_reuse_and_empty_batch():
    c = Challenge("closed", "sum", secret=bytes(32))
    with pytest.raises(ValueError):
        c.freeze()
    c.submit("a", reference("sum"))
    with pytest.raises(ValueError):
        c.submit("a", reference("sum"))
    c.freeze()
    for op in (lambda: c.submit("b", reference("sum")), lambda: c.score_public(reference("sum")), c.reveal):
        with pytest.raises(ValueError):
            op()
    c.evaluate()
    c.reveal()
    for op in (c.evaluate, c.reveal, c.freeze):
        with pytest.raises(ValueError):
            op()


def test_public_responses_do_not_depend_on_private_secret():
    a = Challenge("x", "sum", secret=bytes(32))
    b = Challenge("x", "sum", secret=bytes([1])*32)
    assert a.score_public(reference("sum")) == b.score_public(reference("sum"))
    assert a.public_view()["commitment"] != b.public_view()["commitment"]
