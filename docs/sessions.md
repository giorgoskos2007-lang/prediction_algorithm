# The Eye session log

## 2026-12-31 22:34 UTC — Foundations and first training run

- **Discussed** how to discover patterns, estimate event probabilities and retain evidence across domains.
- **Decided** to start with controlled simulations, prioritize persistent memory and build a local web interface before a desktop version.
- **Accomplished** — Documented the project, added Cloud session commands and built a Python training engine with SQLite history and exact replay. The raw database stays local under `runs/`.
- **Checks** — All nine tests passed. Across 80,000 [held-out forecasts](training.md), the selected models improved on the benchmark for the repeat pattern and showed no advantage on independent noise.
- **Next steps** — Extend the [benchmarks](roadmap.md) to two-step dependencies, shifting probabilities and biased independent draws. Real-world forecasting remains untested.

## 2027-01-01 01:21 UTC — Forecast lab and fundamentals

- **Discussed** how to test the basics, inspect predictions and preserve experiments between sessions.
- **Decided** to prioritize simulated fundamentals, keep the default starting weights and leave the two-engine guard optional. Save each session separately on GitHub and keep generated runs in the Desktop/EYE backup.
- **Accomplished** — Added blind discovery, memory checks, a browser lab and an [offline demo](../README.md#offline-demo). The 55-expert learner improved Brier scores in 15 of 16 [primary simulations](fundamentals.md). Abrupt reversal remained weaker.
- **Checks** — All 63 Python tests and both Chromium suites passed. The demo matched 256,000 primary forecasts within rounding error. Verified these branch tips are ancestors of `session/2027-01-01-forecast-lab` based on `work` at `eac7f89`.
  - `feature/2027-01-01-workspace` at `5e7e4b16cd5d97c5051c8beae43d13683b3fd496`
  - `research/2027-01-01-adaptive` at `1b030f9678b1f65c17302446359e05168298a8fd`
  - `research/2027-01-01-discovery` at `7ba5d4d0dcb7d54795dc78df6c78c4dee7e6e571`
  - `research/2027-01-01-fundamentals` at `30315a1143721b1d5a5926626209059b445f1071`
  - `research/2027-01-01-safety` at `2ae97006acaa01d702fca79ea53cb039df06361c`
- **Next steps or blockers** — Test calibration during shifts and weight transfer on fresh streams. Real events remain untested. The Cloud workspace cannot reach the physical Desktop. The EYE archive carries the database, exports, screenshots and standalone demo.
