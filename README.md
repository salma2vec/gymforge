# Gymforge

Gymforge generates terminal and editor tasks with executable verifiers. It provides seeded task manifests, action traces and repeatable evaluation for counting, file discovery, replacement, CSV transformation and script-writing tasks.

Reference solvers and no-op controls check whether a task can be solved and whether its verifier rejects an empty attempt. Terminal tasks run in Docker with networking disabled, an unprivileged user, dropped capabilities and resource limits. Editor tasks use bounded file operations inside a temporary workspace. Ordered workflows retain credit for completed stages.

The sealed-verifier flow commits to hidden cases before submission, freezes the submitted files and reveals the cases after scoring. Reports retain seeds, task digests, execution backends and outcomes.

## Run

Requires Python 3.11+ and a running Docker daemon.

```bash
python -m pip install -e '.[dev]'
python -m pytest -q
docker pull python:3.12-slim
gymforge generate --domain terminal --n 50 --seed 42 --out tasks.jsonl
gymforge verify --n 50 --seed 42 --backend docker --out integrity-report.json
```

## Evidence and scope

The retained [verifier control panel](results/verifier-generalization-summary.json) accepted all 10 legitimate panels. Held-out checks accepted 0 of 45 prespecified incorrect panels, compared with 10 false acceptances from public checks. These are fixed-program controls; they do not estimate resistance to an adaptive adversary.

CI runs unit tests, Docker integrity checks, a 25-task verification run and a wheel build. The current scope is procedural tasks and verifier evaluation. Difficulty labels are heuristic, and learned-agent generalization remains unestablished.

[Sealed-verifier protocol](docs/SEALED_VERIFIER.md) / [verifier challenge](docs/VERIFIER_CHALLENGE.md). Related evaluation infrastructure: [Terminal-Bench 4.0](https://www.tbench.ai/news/terminal-bench-4-0) and [Harbor](https://www.tbench.ai/news/announcement-2-0).

[MIT license](LICENSE).
