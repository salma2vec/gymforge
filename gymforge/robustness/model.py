"""Strict public task views and private exact-integer case specifications."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re

FAMILIES = ("sum", "squares", "positive_count")
DESCRIPTIONS = {
    "sum": "Return the sum of every integer in the input list; empty lists return zero.",
    "squares": "Return the sum of the squares of every input integer; empty lists return zero.",
    "positive_count": "Return the number of strictly positive input integers; zero is not positive.",
}
IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}\Z")


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False)


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def identifier(value: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError("Expected a bounded ASCII identifier")
    return value


def values(raw: object) -> tuple[int, ...]:
    if not isinstance(raw, (tuple, list)) or len(raw) > 64:
        raise ValueError("Input must contain at most 64 integers")
    if any(type(x) is not int or abs(x) > 10000 for x in raw):
        raise ValueError("Input integers must be in [-10000, 10000]")
    return tuple(raw)


def oracle(family: str, raw: object) -> int:
    xs = values(raw)
    if family == "sum":
        return sum(xs)
    if family == "squares":
        return sum(x * x for x in xs)
    if family == "positive_count":
        return sum(x > 0 for x in xs)
    raise ValueError("Unknown task family")


@dataclass(frozen=True)
class Case:
    family: str
    inputs: tuple[int, ...]
    stratum: str

    def __post_init__(self):
        if self.family not in FAMILIES:
            raise ValueError("Unknown task family")
        object.__setattr__(self, "inputs", values(self.inputs))
        identifier(self.stratum)

    @property
    def semantic_id(self) -> str:
        # Stratum labels never make duplicate inputs count as new evidence.
        return digest({"family": self.family, "inputs": self.inputs})

    def to_dict(self) -> dict:
        return {"family": self.family, "inputs": list(self.inputs), "stratum": self.stratum}

    @classmethod
    def from_dict(cls, raw: dict) -> "Case":
        if not isinstance(raw, dict) or set(raw) != {"family", "inputs", "stratum"}:
            raise ValueError("Invalid case fields")
        return cls(**raw)


@dataclass(frozen=True)
class PublicTask:
    family: str
    examples: tuple[tuple[int, ...], ...]

    def __post_init__(self):
        if self.family not in FAMILIES or not 1 <= len(self.examples) <= 32:
            raise ValueError("Invalid public task")
        object.__setattr__(self, "examples", tuple(values(x) for x in self.examples))

    def to_dict(self) -> dict:
        return {"family": self.family, "description": DESCRIPTIONS[self.family],
                "input_contract": {"max_length": 64, "minimum": -10000, "maximum": 10000},
                "examples": [{"inputs": list(x), "output": oracle(self.family, x)}
                             for x in self.examples]}


def public_task(family: str) -> PublicTask:
    # Deliberately narrow examples expose shortcut acceptance as a negative control.
    return PublicTask(family, ((1, 2, 3), (2, 4), (7,)))
