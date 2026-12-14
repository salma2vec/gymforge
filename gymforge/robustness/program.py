"""A bounded, data-only aggregate language; no eval, imports or user callbacks."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from .model import canonical, values

MAPPERS = ("identity", "square", "positive_indicator", "positive_part", "positive_square", "one")
SELECTORS = ("all", "first", "last", "except_last")
MAX_BYTES = 32768


def strict_json(raw: str) -> object:
    if not isinstance(raw, str) or len(raw.encode()) > MAX_BYTES:
        raise ValueError("Program must be UTF-8 JSON of at most 32 KiB")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON field")
            result[key] = value
        return result
    def reject(value):
        raise ValueError("Nonfinite JSON value")
    try:
        return json.loads(raw, object_pairs_hook=unique, parse_constant=reject)
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError("Malformed bounded JSON") from error


def _integer(raw, limit):
    if type(raw) is not int or abs(raw) > limit:
        raise ValueError("Invalid bounded integer")


@dataclass(frozen=True)
class Program:
    """Canonical program bytes are frozen; callers receive copies of the schema."""
    encoded: str

    def __post_init__(self):
        obj = strict_json(self.encoded)
        if not isinstance(obj, dict) or set(obj) != {"version", "bias", "terms", "lookup"}:
            raise ValueError("Invalid program fields")
        if type(obj["version"]) is not int or obj["version"] != 1:
            raise ValueError("Unsupported program version")
        _integer(obj["bias"], 10**12)
        if not isinstance(obj["terms"], list) or len(obj["terms"]) > 8:
            raise ValueError("Expected at most eight aggregate terms")
        for term in obj["terms"]:
            if not isinstance(term, dict) or set(term) != {"map", "select", "weight"}:
                raise ValueError("Invalid aggregate term")
            if term["map"] not in MAPPERS or term["select"] not in SELECTORS:
                raise ValueError("Unsupported aggregate operation")
            _integer(term["weight"], 10**6)
        if not isinstance(obj["lookup"], list) or len(obj["lookup"]) > 64:
            raise ValueError("Expected at most 64 lookup entries")
        seen = set()
        for entry in obj["lookup"]:
            if not isinstance(entry, dict) or set(entry) != {"inputs", "output"}:
                raise ValueError("Invalid lookup entry")
            xs = values(entry["inputs"])
            if xs in seen:
                raise ValueError("Duplicate lookup input")
            seen.add(xs)
            _integer(entry["output"], 10**18)
        object.__setattr__(self, "encoded", canonical(obj))

    @classmethod
    def from_dict(cls, obj: dict) -> "Program":
        try:
            return cls(canonical(obj))
        except (TypeError, RecursionError) as error:
            raise ValueError("Invalid JSON program") from error

    def to_dict(self) -> dict:
        return json.loads(self.encoded)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.encoded.encode()).hexdigest()

    def run(self, raw: object) -> int:
        xs = values(raw)
        obj = self.to_dict()
        for entry in obj["lookup"]:
            if tuple(entry["inputs"]) == xs:
                return entry["output"]
        result = obj["bias"]
        for term in obj["terms"]:
            selected = {"all": xs, "first": xs[:1], "last": xs[-1:],
                        "except_last": xs[:-1]}[term["select"]]
            mapped = {"identity": lambda x: x, "square": lambda x: x*x,
                      "positive_indicator": lambda x: int(x > 0),
                      "positive_part": lambda x: max(0, x),
                      "positive_square": lambda x: max(0, x)**2, "one": lambda x: 1}
            result += term["weight"] * sum(mapped[term["map"]](x) for x in selected)
        if abs(result) > 10**18:
            raise ValueError("Program output exceeds arithmetic bound")
        return result


def aggregate(mapper: str, *, selector: str = "all", bias: int = 0) -> Program:
    return Program.from_dict({"version": 1, "bias": bias, "terms": [
        {"map": mapper, "select": selector, "weight": 1}], "lookup": []})


def reference(family: str) -> Program:
    mapper = {"sum": "identity", "squares": "square",
              "positive_count": "positive_indicator"}.get(family)
    if mapper is None:
        raise ValueError("Unknown task family")
    return aggregate(mapper)
