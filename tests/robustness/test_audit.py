import copy
import pytest
from gymforge.robustness.audit import audit_report
from gymforge.robustness.model import digest
from gymforge.robustness.program import reference
from gymforge.robustness.protocol import Challenge


def report():
    c = Challenge("audit", "sum", secret=bytes(32))
    c.score_public(reference("sum"))
    c.submit("a", reference("sum"))
    c.freeze()
    c.evaluate()
    return c.reveal()


def rehash(r):
    previous = "0"*64
    for i, event in enumerate(r["events"]):
        event.update(index=i, previous=previous)
        event["hash"] = digest({k: v for k, v in event.items() if k != "hash"})
        previous = event["hash"]
    r["sha256"] = digest({k: v for k, v in r.items() if k != "sha256"})


def test_audit_does_not_call_production_grader_or_relation_checker(monkeypatch):
    r = report()
    def forbidden(*a, **k):
        raise AssertionError("Production helper called")
    monkeypatch.setattr("gymforge.robustness.evaluation.evaluate_program", forbidden)
    monkeypatch.setattr("gymforge.robustness.relations.evaluate_relation", forbidden)
    assert audit_report(r)["valid"]


@pytest.mark.parametrize("mutation", [
    lambda r: r["results"]["a"]["acceptance"].update(anchored_all=False),
    lambda r: r["results"]["a"]["direct"][0].update(output=True),
    lambda r: r["results"]["a"]["metamorphic"][0].update(right=123456),
    lambda r: r.update(secret_hex="01"*32),
    lambda r: r["events"].pop(2),
    lambda r: r["events"].insert(-1, copy.deepcopy(r["events"][1])),
    lambda r: r["events"][1]["payload"]["result"].update(passed=0),
])
def test_rehashed_forgery_still_fails_semantic_audit(mutation):
    r = report()
    mutation(r)
    rehash(r)
    assert not audit_report(r)["valid"]
