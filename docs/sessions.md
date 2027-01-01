# The Eye session log

## 2026-12-31 22:34 UTC — Foundations and first training run

- **Discussed** how to discover patterns, estimate event probabilities and retain evidence across domains.
- **Decided** to start with controlled simulations, prioritize persistent memory and build a local web interface before a desktop version.
- **Accomplished** — Documented the project, added Cloud session commands and built a Python training engine with SQLite history and exact replay. The raw database stays local under `runs/`.
- **Checks** — All nine tests passed. Across 80,000 [held-out forecasts](training.md), the selected models improved on the benchmark for the repeat pattern and showed no advantage on independent noise.
- **Next steps** — Extend the [benchmarks](roadmap.md) to two-step dependencies, shifting probabilities and biased independent draws. Real-world forecasting remains untested.

## 2027-01-01 00:14 UTC — Session branches and merge approval

- **Discussed** which branches were on GitHub and how to keep session work separate.
- **Decided** to publish each session on its own branch and require explicit user approval for each reviewed revision before merging into `main`.
- **Accomplished** — Updated [AGENTS.md](../AGENTS.md) and merged the approved policy through [PR #1](https://github.com/giorgoskos2007-lang/prediction_algorithm/pull/1).
- **Checks** — Verified the merged files matched the approved revision. All nine training tests passed.
- **Next steps** — Keep this handoff separate pending approval. The next research priority remains extending the simulated benchmarks.
