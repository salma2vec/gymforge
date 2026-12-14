"""Reduce exact failed inputs with a bounded, explicitly local minimality claim."""
from .model import Case, oracle
from .program import Program


def _moves(xs):
    seen = set()
    for i in range(len(xs)):
        candidate = xs[:i]+xs[i+1:]
        if candidate not in seen:
            seen.add(candidate)
            yield candidate
    for i, value in enumerate(xs):
        for replacement in (0, 1 if value > 0 else -1):
            if abs(replacement) >= abs(value):
                continue
            candidate = xs[:i]+(replacement,)+xs[i+1:]
            if candidate not in seen:
                seen.add(candidate)
                yield candidate


def minimize(program: Program, case: Case, *, max_checks: int = 2048) -> dict:
    if type(max_checks) is not int or not 1 <= max_checks <= 10000:
        raise ValueError("Invalid minimization budget")
    if program.run(case.inputs) == oracle(case.family, case.inputs):
        raise ValueError("Input is not a counterexample")
    current, checks = case.inputs, 0
    status = "one_step_minimal"
    while True:
        changed = False
        for candidate in _moves(current):
            if checks >= max_checks:
                status = "budget_limited"
                break
            checks += 1
            if program.run(candidate) != oracle(case.family, candidate):
                current, changed = candidate, True
                break
        if status == "budget_limited" or not changed:
            break
    reduced = Case(case.family, current, "counterexample")
    return {"program_sha256": program.sha256, "original": case.to_dict(),
            "reduced": reduced.to_dict(), "output": program.run(current),
            "expected": oracle(case.family, current), "checks": checks, "status": status,
            "moves": "delete_one_or_replace_one_by_zero_or_unit"}


def replay(program: Program, witness: dict) -> dict:
    try:
        if witness["program_sha256"] != program.sha256:
            raise ValueError("Witness belongs to another program")
        case = Case.from_dict(witness["reduced"])
        actual, expected = program.run(case.inputs), oracle(case.family, case.inputs)
        if actual == expected or type(witness["output"]) is not int or type(witness["expected"]) is not int:
            raise ValueError("Not an exact failed input")
        if witness["output"] != actual or witness["expected"] != expected:
            raise ValueError("Witness values do not replay")
        if witness["status"] not in ("one_step_minimal", "budget_limited"):
            raise ValueError("Unknown reduction status")
        if witness["status"] == "one_step_minimal" and any(
                program.run(xs) != oracle(case.family, xs) for xs in _moves(case.inputs)):
            raise ValueError("Claimed local minimality is false")
        return {"valid": True, "status": witness["status"]}
    except (ValueError, TypeError, KeyError) as error:
        return {"valid": False, "error": str(error)}
