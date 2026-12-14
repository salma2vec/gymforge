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
