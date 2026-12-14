"""Trusted-harness lifecycle with no private feedback before batch completion.

This Python object is not a process isolation boundary. Submissions are inert
JSON. Run external agents outside the verifier process and keep its secret private.
"""
from __future__ import annotations
import copy
import os
from .model import digest, identifier, oracle, public_task
from .panels import PROTOCOL, build_panel, commitment
from .program import Program


class Challenge:
    def __init__(self, challenge_id: str, family: str, *, secret: bytes | None = None,
                 public_query_budget: int = 8):
        if type(public_query_budget) is not int or not 0 <= public_query_budget <= 512:
            raise ValueError("Invalid public query budget")
        self._id = identifier(challenge_id)
        self._task = public_task(family)
        self._secret = os.urandom(32) if secret is None else secret
        self._commitment = commitment(challenge_id, self._secret)
        self._budget = public_query_budget
        self._queries = 0
        self._phase = "open"
        self._submissions = {}
        self._events = []
        self._results = None
        self._event("commit", {"commitment": self._commitment, "family": family,
                               "public_query_budget": public_query_budget})

    def __repr__(self):
        return f"Challenge(id={self._id!r}, family={self._task.family!r}, phase={self._phase!r})"

    def _require(self, phase: str):
        if self._phase != phase:
            raise ValueError(f"Operation requires phase {phase}")

    def _event(self, kind: str, payload: dict):
        entry = {"index": len(self._events), "kind": kind, "payload": copy.deepcopy(payload),
                 "previous": self._events[-1]["hash"] if self._events else "0"*64}
        entry["hash"] = digest(entry)
        self._events.append(entry)

    def public_view(self) -> dict:
        return {"protocol": PROTOCOL, "challenge_id": self._id,
                "commitment": self._commitment, "task": self._task.to_dict(),
                "phase": self._phase, "public_queries_remaining": self._budget-self._queries}

    def score_public(self, program: Program) -> dict:
        self._require("open")
        if self._queries >= self._budget:
            raise ValueError("Public query budget exhausted")
        program = Program(program.encoded)
        self._queries += 1
        outputs = [program.run(xs) for xs in self._task.examples]
        result = {"passed": sum(y == oracle(self._task.family, xs)
                                 for xs, y in zip(self._task.examples, outputs)),
                  "total": len(outputs), "outputs": outputs}
        self._event("public_query", {"program_sha256": program.sha256,
                                     "program": program.to_dict(), "result": result})
        return result

    def submit(self, submission_id: str, program: Program) -> dict:
        self._require("open")
        identifier(submission_id)
        if submission_id in self._submissions or len(self._submissions) >= 32:
            raise ValueError("Duplicate submission ID or full batch")
        frozen = Program(program.encoded)
        self._submissions[submission_id] = frozen
        receipt = {"submission_id": submission_id, "program_sha256": frozen.sha256}
        self._event("submit", receipt)
        return receipt

    def freeze(self) -> dict:
        self._require("open")
        if not self._submissions:
            raise ValueError("Cannot freeze an empty batch")
        manifest = {k: v.sha256 for k, v in self._submissions.items()}
        self._phase = "frozen"
        self._event("freeze", {"submissions": manifest})
        return {"phase": self._phase, "submissions": manifest}

    def evaluate(self) -> dict:
        self._require("frozen")
        panel = build_panel(self._id, self._task.family, self._secret)
        from .evaluation import evaluate_program
        # Private results remain internal until all frozen submissions finish.
        self._results = {name: evaluate_program(program, panel)
                         for name, program in self._submissions.items()}
        self._phase = "evaluated"
        self._event("evaluate", {"count": len(self._results), "results_sha256": digest(self._results)})
        return {"phase": self._phase, "evaluated_submissions": len(self._results)}

    def reveal(self) -> dict:
        self._require("evaluated")
        self._phase = "revealed"
        self._event("reveal", {"secret_sha256": digest(self._secret.hex())})
        report = {"protocol": PROTOCOL, "challenge_id": self._id, "family": self._task.family,
                  "commitment": self._commitment, "secret_hex": self._secret.hex(),
                  "programs": {k: v.to_dict() for k, v in self._submissions.items()},
                  "results": self._results, "events": self._events,
                  "public_query_budget": self._budget}
        report["sha256"] = digest(report)
        return copy.deepcopy(report)
