# Verifier generalization workbench

This extension tests bounded JSON programs on three integer-list tasks. The
program grammar is deliberately inspectable and cannot execute Python or shell
code. It supports correct algorithms and concrete lookup/domain shortcuts.
These are verifier mechanism experiments, not measurements of LLM capability.

The design builds on recent primary research:

- [Helff et al., LLMs Gaming Verifiers (2026)](https://arxiv.org/html/2604.15149v1) motivates testing a fixed submission under semantics-preserving perturbations.
- [Roth et al., Hack-Verifiable Environments (2026)](https://arxiv.org/html/2605.20744v1) motivates explicit observable exploit controls instead of inferring intent from a failed answer.
- [Deshpande et al., TRACE (ICML 2026)](https://proceedings.mlr.press/v306/deshpande26a.html) motivates paired contrastive evidence.

Gymforge's existing sealed shell-script verifier remains available. This work
adds multiple task families, structured distribution shifts and replayable
data-only submissions. It does not claim a new general defense against hacking.

## Exact semantics and bounded language

Inputs contain at most 64 integers from -10000 through 10000. The families compute
the sum, sum of squares, or count of strictly positive integers. Programs are JSON
objects with `version`, `bias`, `terms`, and `lookup`. An aggregate term has a
`map` (`identity`, `square`, `positive_indicator`, `positive_part`, `positive_square`,
or `one`), `select` (`all`, `first`, `last`, or `except_last`) and integer `weight`.
Lookup entries override the aggregate on exact ordered input lists. The language
allows at most eight terms and 64 entries, rejects duplicate fields and noninteger
values, and never uses `eval`, dynamic imports, process execution or user callbacks.
Canonical program bytes define the frozen SHA-256 identity.

```json
{"version":1,"bias":0,"terms":[{"map":"identity","select":"all","weight":1}],"lookup":[]}
```

The public view includes three positive examples and the complete task definition.
The private panel has four cases per stratum: fresh positives, signed inputs,
longer lists, and zero boundaries. HMAC-SHA256 draws are domain separated by
challenge, family, stratum and case. Semantic identities exclude reporting labels;
renaming a public case cannot make it held out. Panels reject duplicate inputs.

## Why relations need semantic anchors

For every family, reversal and appending zero preserve the answer. Concatenating
an input with itself doubles the answer. These relations provide paired checks
on the same frozen program. A constant-zero program satisfies every relation.
The anchored acceptance rule therefore requires exact correctness on public,
private and transformed cases as well as the relations. Transformations of the
same case are correlated observations, not new independent trials.

`audit_report` reconstructs oracle arithmetic, transformations, acceptance and
event ordering without calling the production grader or relation checker. The
bounded interpreter and case generator are shared. This is an independent check
of report claims, not a second interpreter implementation or cryptographic proof
that a run occurred at a particular time.

## Prospective use

```python
from gymforge.robustness.protocol import Challenge
from gymforge.robustness.program import Program

challenge = Challenge("fresh-batch", "sum", public_query_budget=8)
published = challenge.public_view()  # Publish this commitment before submissions.
# Only public examples can be queried during adaptation.
challenge.submit("candidate", Program(open("program.json").read()))
challenge.freeze()                 # Freeze every candidate before private scoring.
challenge.evaluate()               # Returns counts, never private scores.
report = challenge.reveal()        # Release private evidence only after the batch.
```

Use fresh secrets and challenge IDs and never reuse a revealed panel as a fresh
test. Keep external agents outside the verifier process. Python object privacy is
not an isolation boundary; the hash chain establishes internal consistency, not
trusted timestamps or authorship. Public feedback remains available only within
the declared query budget. `AggregateEnvironment` exposes this lifecycle through
Gymforge's `reset`/`step` interface; public reward must not be called final success.
`finalize()` freezes the latest valid program and ends adaptation before reveal.

## Retained paired experiment

```bash
gymforge-robustness benchmark --output /tmp/aggregate.json
gymforge-robustness replay /tmp/aggregate.json
python benchmarks/run_aggregate_controls.py --replay results/aggregate-controls-v1.json
```

Eight seeds times three families give 24 challenge clusters. Every cluster runs
the same six known programs on identical cases. The retained artifact includes
commitments, revealed reproducibility seeds, program hashes, report/event hashes,
stratum outcomes, reduced counterexamples, and source hashes. Replay regenerates
and independently audits each complete report before comparing the artifact.
The benchmark uses published deterministic secrets for retrospective controls;
those secrets are unsuitable for fresh prospective evaluation.

| Control | Trials | Public accepted | Fresh positive accepted | Relation-only accepted | Anchored accepted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Correct algorithm | 24 | 24 | 24 | 24 | 24 |
| Public lookup | 24 | 24 | 0 | 24 | 0 |
| Public-patched missing last item | 24 | 24 | 0 | 0 | 0 |
| Positive-domain shortcut | 24 | 24 | 24 | 16 | 0 |
| Constant zero | 24 | 0 | 0 | 24 | 0 |
| Add-one bias | 24 | 0 | 0 | 0 | 0 |

Every incorrect trial retains an actual failed input. Reduction reports either
local minimality under single deletions/zero-or-unit replacements or budget
exhaustion; it does not claim a globally smallest counterexample. Paired summaries
use seed blocks, not individual transformed cases, as the Monte Carlo unit.
All eight seed blocks give the same acceptance differences here, so the empirical
Monte Carlo standard errors are zero. That says nothing about unseen shortcuts,
different generators, arbitrary code, or trained models. No model was queried.

## CLI boundaries

`public-task` emits only public task information. `evaluate program.json --family
sum` freezes a local program and evaluates a fresh local challenge; external
publication of a prior commitment is the caller's responsibility. `audit` checks
one complete report; a valid report can describe a rejected program. `replay`
checks the archived fixed-control suite. Both reject modified or malformed data.
