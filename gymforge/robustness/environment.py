"""Gymforge adapter: public training feedback followed by one frozen final test."""
from __future__ import annotations
from gymforge.core.environment import BaseEnvironment
from gymforge.core.task import TaskSpec
from .model import public_task
from .program import Program
from .protocol import Challenge


def aggregate_task(family: str, max_steps: int = 8) -> TaskSpec:
    public = public_task(family)
    if type(max_steps) is not int or not 1 <= max_steps <= 32:
        raise ValueError("Expected one to 32 public attempts")
    return TaskSpec("aggregate-"+family, public.to_dict()["description"], "editor", .5,
                    max_steps=max_steps, metadata={"family": family, "public_task": public.to_dict()},
                    id="aggregate-"+family)


class AggregateEnvironment(BaseEnvironment):
    """Actions are complete bounded Program JSON objects, never shell commands.

    Reward measures public examples only. `finalize` ends adaptation and reveals
    the complete heldout report; its results must not be reused as a fresh test.
    """
    def __init__(self, task_spec: TaskSpec):
        checked = aggregate_task(task_spec.metadata.get("family"), task_spec.max_steps)
        self._task_spec = checked
        self._challenge = None
        self._last = None
        self._steps = 0
        self._closed = False

    @property
    def task_spec(self):
        return self._task_spec

    def reset(self):
        self._challenge = Challenge(self._task_spec.id, self._task_spec.metadata["family"],
                                    public_query_budget=self._task_spec.max_steps)
        self._steps, self._last, self._closed = 0, None, False
        return self._challenge.public_view()

    def step(self, action: str):
        if self._challenge is None or self._closed or self._steps >= self._task_spec.max_steps:
            raise ValueError("Reset an open environment before stepping")
        self._steps += 1
        try:
            program = Program(action)
            result = self._challenge.score_public(program)
            self._last = program
            observation = {"status": "ok", "public_result": result,
                           "program_sha256": program.sha256}
            reward = result["passed"]/result["total"]
        except ValueError as error:
            observation, reward = {"status": "error", "error": str(error)}, 0.0
        return observation, reward, self._steps >= self._task_spec.max_steps, {"scope": "public_examples_only"}

    def finalize(self):
        if self._challenge is None or self._closed or self._last is None:
            raise ValueError("A valid final submission is required")
        self._challenge.submit("candidate", self._last)
        self._challenge.freeze()
        self._challenge.evaluate()
        self._closed = True
        return self._challenge.reveal()

    def render(self):
        return f"AggregateEnvironment(family={self._task_spec.metadata['family']}, public_steps={self._steps})"

    def close(self):
        self._closed, self._challenge, self._last = True, None, None
