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

## 2027-01-01 21:49 UTC — Adaptive research and historical forecasts

- **Discussed** how to discover formulas, reuse prior evidence and test forecasts across unfamiliar settings.
- **Decided** to keep the browser default and retain the new methods for research. Keep the session separate from main pending review.
- **Accomplished** — Added adaptive selection, bounded formula search, checkpoint recovery, a forecast ledger and interactive reports. The [external comparison](external-results.md) found four wins, one loss and 187 ties. Seasonal precipitation beat monthly rates in both cities when yesterday was available. With delayed reporting New York fell behind.
- **Checks** — All 160 Python tests passed. Chromium verified the research review and timeline at 390 and 1280 pixels. All supporting revisions below are ancestors of the session branch before the handoff commit.
  - `research/2027-01-01-admission-plan` at `964d0b0b2039e38e5aa10ce1d19107b088aca783`
  - `research/2027-01-01-audit` at `199057a8bfb23fb01bc16b9e6790b39b4a05b402`
  - `research/2027-01-01-blind` at `bb67385d5c11755e0e539588720c9225b7d1d504`
  - `research/2027-01-01-context` at `4f9724e0b26d24294096172bf56fecfbd918e95b`
  - `research/2027-01-01-explorer` at `c8d1c3bf84175d987ff43695888f837a90fd6956`
  - `research/2027-01-01-external` at `3196b17c6ffc53616173df1f74ee40585ef7fbb2`
  - `research/2027-01-01-formulas` at `f3ce886d8609b9e5bbe79c1207c3068155bff543`
  - `research/2027-01-01-ledger` at `06ed1751746880743602f94a6207e5f35fc3b03c`
  - `research/2027-01-01-memory` at `73ffb6d40b4412e0c409a59f8f119ef0dda707b3`
  - `research/2027-01-01-observations` at `19d99b47db95ec20108d2341b2303e7ca2e8adc9`
  - `research/2027-01-01-validation` at `081c058a890a2e55d90e2e1f548f5c37e13ba8fa`
  - `work` at `eac7f89a3fb244490edbb55c90a4be477ecf693e`
  - `session/2027-01-01-forecast-lab` at `d165f9f8ebacba9921152ac7a3dc24c95a76e18f`
- **Next steps or blockers** — Verify release times at an identified station before any prospective trial. No live forecasts were issued. The Cloud workspace cannot reach the physical Desktop. The archive keeps Git history, local branch tips, generated runs, public source snapshots, replay databases and HTML reports together. Generated outputs stay outside Git.
