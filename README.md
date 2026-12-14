# Gymforge

Gymforge generates terminal and editor tasks with executable verifiers. It provides seeded task manifests, action traces and repeatable evaluation for counting, file discovery, replacement, CSV transformation and script-writing tasks.

Reference solvers and no-op controls check whether a task can be solved and whether its verifier rejects an empty attempt. Terminal tasks run in Docker with networking disabled, an unprivileged user, dropped capabilities and resource limits. Editor tasks use bounded file operations inside a temporary workspace. Ordered workflows retain credit for completed stages.

The sealed-verifier flow commits to hidden cases before submission, freezes the submitted files and reveals the cases after scoring. Reports retain seeds, task digests, execution backends and outcomes.

The aggregate workbench adds a data-only program environment for sums, squared sums and positive counts. It combines shifted heldout cases with metamorphic checks, enforces public-query budgets and batch freezing, and independently audits report arithmetic and lifecycle evidence. Submitted JSON is interpreted by a bounded aggregate grammar; no submitted Python or shell code runs on this path.

## Run

Requires Python 3.11+. Shell tasks also require a running Docker daemon.

```bash
python -m pip install -e '.[dev]'
python -m pytest -q
docker pull python:3.12-slim
gymforge generate --domain terminal --n 50 --seed 42 --out tasks.jsonl
gymforge verify --n 50 --seed 42 --backend docker --out integrity-report.json
gymforge-robustness benchmark --output aggregate-report.json
gymforge-robustness replay aggregate-report.json
```

## Evidence and scope

The retained [verifier control panel](results/verifier-generalization-summary.json) accepted all 10 legitimate panels. Held-out checks accepted 0 of 45 prespecified incorrect panels, compared with 10 false acceptances from public checks. These are fixed-program controls; they do not estimate resistance to an adaptive adversary.

The new [aggregate control experiment](results/aggregate-controls-v1.json) covers 24 challenges, three families and six known programs. The anchored verifier accepted all 24 reference trials and rejected all 120 witnessed incorrect trials. Public-only, positive-only heldout, and relation-only checks falsely accepted 72, 24 and 64 incorrect trials respectively. This exposes distinct verifier weaknesses; it is not an adaptive-agent security benchmark.

The local suite passes 203 tests with one Docker-only test skipped locally. CI runs Python 3.11/3.12 tests, Docker isolation checks, retained-result replay and an installed-wheel check outside the checkout. Difficulty labels remain heuristic; learned-agent generalization is unestablished.

[Sealed-verifier protocol](docs/SEALED_VERIFIER.md) / [verifier challenge](docs/VERIFIER_CHALLENGE.md). Related evaluation infrastructure: [Terminal-Bench 4.0](https://www.tbench.ai/news/terminal-bench-4-0) and [Harbor](https://www.tbench.ai/news/announcement-2-0).

[Aggregate protocol, mathematics and limitations](docs/robustness.md).

[MIT license](LICENSE).
