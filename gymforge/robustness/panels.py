"""Domain-separated prospective cases; reveal secrets only after the entire batch."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
from .model import Case, FAMILIES, identifier, public_task

PROTOCOL = "aggregate-generalization-v1"


def _validate(challenge_id: str, secret: bytes):
    identifier(challenge_id)
    if not isinstance(secret, bytes) or len(secret) != 32:
        raise ValueError("Challenge secret must contain exactly 32 bytes")


def commitment(challenge_id: str, secret: bytes) -> str:
    _validate(challenge_id, secret)
    return hashlib.sha256(PROTOCOL.encode() + b"/commit\0" + challenge_id.encode()
                          + b"\0" + secret).hexdigest()


def _draw(challenge_id: str, secret: bytes, label: str, low: int, high: int) -> int:
    span = high-low+1
    cap = 2**64 - 2**64 % span
    for attempt in range(256):
        message = f"{PROTOCOL}/cases/{challenge_id}/{label}/{attempt}".encode()
        n = int.from_bytes(hmac.digest(secret, message, "sha256")[:8], "big")
        if n < cap:
            return low + n % span
    raise RuntimeError("Bounded unbiased draw exhausted")


def assert_disjoint(*groups: tuple[Case, ...]):
    seen = set()
    for group in groups:
        for case in group:
            if case.semantic_id in seen:
                raise ValueError("Overlapping semantic cases")
            seen.add(case.semantic_id)


@dataclass(frozen=True)
class Panel:
    challenge_id: str
    family: str
    cases: tuple[Case, ...]

    def __post_init__(self):
        identifier(self.challenge_id)
        if self.family not in FAMILIES or not 1 <= len(self.cases) <= 256:
            raise ValueError("Invalid panel")
        if any(c.family != self.family for c in self.cases):
            raise ValueError("Panel mixes task families")
        assert_disjoint(self.cases)

    def to_dict(self) -> dict:
        return {"challenge_id": self.challenge_id, "family": self.family,
                "cases": [x.to_dict() for x in self.cases]}


def build_panel(challenge_id: str, family: str, secret: bytes) -> Panel:
    _validate(challenge_id, secret)
    if family not in FAMILIES:
        raise ValueError("Unknown family")
    public = tuple(Case(family, x, "public") for x in public_task(family).examples)
    seen = {c.semantic_id for c in public}
    cases = []
    for stratum in ("iid_positive", "signed", "length_shift", "zero_boundary"):
        for index in range(4):
            for retry in range(256):
                label = f"{family}/{stratum}/{index}/{retry}"
                draw = lambda suffix, lo, hi: _draw(challenge_id, secret,
                                                    label+"/"+suffix, lo, hi)
                if stratum == "iid_positive":
                    xs = [draw(str(i), 1, 19) for i in range(draw("n", 1, 4))]
                elif stratum == "signed":
                    xs = [-draw("negative", 1, 99)] + [draw(str(i), -99, 99) for i in range(4)]
                elif stratum == "length_shift":
                    xs = [draw(str(i), -199, 199) for i in range(draw("n", 12, 24))]
                else:
                    xs = [0, -draw("negative", 1, 19), draw("positive", 1, 19), 0]
                case = Case(family, xs, stratum)
                if case.semantic_id not in seen:
                    seen.add(case.semantic_id)
                    cases.append(case)
                    break
            else:
                raise RuntimeError("Could not produce a disjoint panel")
    panel = Panel(challenge_id, family, tuple(cases))
    assert_disjoint(public, panel.cases)
    return panel
