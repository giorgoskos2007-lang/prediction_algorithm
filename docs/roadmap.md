# The Eye roadmap

## Confirmed direction

The program should independently explore data, discover patterns, compare methods and estimate event probabilities. It should be able to explain forecasts, with accuracy and calibration taking priority. Development is open-ended across domains.

Support both user-defined questions and autonomous event discovery. Persistent memory and cross-domain testing are core priorities. The Eye should eventually find and collect relevant online data.

The local web interface comes first, with mouse and keyboard navigation. A desktop version follows. Terminal controls are secondary. Longer-term goals include continuous research and the ability to design and test new algorithms under controlled conditions.

## Open decisions

- Which station and timestamped observation source should support the first prospective daily precipitation test?
- Should the [local workspace](architecture.md) move beyond the standard library for desktop packaging?

## Proposed milestones

- [x] Document the vision and evaluation standards.
- [x] Define Cloud start and end commands and keep a [session log](sessions.md).
- [x] **Train and select models on simulated data.** See the [first results](training.md) and [memory checks](memory.md).
- [x] **Stress-test model selection.** Compared six processes against a learned rate and followed up on [the reversal failure](stress.md) with fresh seeds.
- [x] **Audit historical retrieval.** Tested [cutoffs, replay exclusion and reserved streams](memory.md).
- [x] **Test reuse of findings.** Compared [practice retrieval](adaptation.md) against no transfer on two fresh simulated exams. Keep transfer experimental.
- [x] **Complete the first visual workflow.** Tested simulation, inspection, restart, history and replay by keyboard and mouse in Chromium.
- [ ] **Package the desktop version.** Reuse the web workflow and verify that saved experiments remain accessible.
- [x] **Discover events without a prompt.** Evaluated a bounded [blind search](discovery.md) across 200 simulated families, with fair independent controls.
- [x] **Build a fundamentals exam.** Compared the [online learner](learner.md) with the previous engine across [16 simulations](fundamentals.md), including irregular shifts, rare events and biased controls.
- [x] **Inspect individual forecasts offline.** The [interactive demo](../README.md#offline-demo) replays each simulation, shows the weights of all 55 experts and accepts custom binary sequences. Its learner reproduced all 256,000 primary forecasts within rounding error.
- [x] **Search bounded combinations.** Evaluated 15 combinations and a [fresh follow-up](adaptation.md). No change to the active model.
- [ ] **Improve calibration during shifts.** Resolve the remaining warnings on gradual drift, hidden state, reversal and recurrence. Evaluate on new cases.
- [ ] **Evaluate transfer of learned weights.** Investigate the disagreement between validation and exam rankings before relying on a shared prior.
- [x] **Import a pinned public dataset.** Verified [Seattle precipitation](observations.md) for a [600-day retrospective replay](weather.md). Original publication times remain unknown.
- [ ] **Find and collect online data.** Start with one public source. Verify usage terms, record when observations became available and check that repeat imports avoid duplicates.
- [ ] **Forecast prospectively.** The [two-city replay](external-results.md) used daily precipitation of at least 1 mm. Verify release times and save forecasts before outcomes arrive at an identified station.
- [x] **Build forecast tracking and test transfer.** The [ledger](ledger.md) separates live forecasts from replays. [External checks](external-results.md) cover New York and six new simulation families.
- [ ] **Track performance over time.** Save forecasts before outcomes arrive. Compare calibration and errors across seasons. Test updated methods on fresh observations.
- [ ] **Try another domain.** For example, estimate the chance that a stock closes higher next session. Compare forecasts with and without suggestions from earlier domains under the same search budget. Record whether transfer helped, hurt or made no measurable difference.
- [x] **Add optional terminal controls.** Browser and terminal share results and exact replay through the history module.
- [x] **Evaluate dynamic selection and pattern discovery.** Compared seven strategies across [24 simulations](tournament.md) with bounded search and checkpoint recovery. Independent controls still favor the original learner.
- [x] **Test bounded automated model design.** [Boolean formulas](formulas.md), [lag memory](library.md) and context trees were compared in the [expedition](expedition.md) and [follow-up](confirmation.md). The active learner remains unchanged.
- [x] **Verify finite research jobs.** Tested pause, cancellation, sibling failure, fingerprints and restart. Continuous scheduling and crash testing are still open.
- [ ] **Enable continuous research.** Test pause, resume, cancellation, budget exhaustion and recovery after interruption without duplicating forecasts.

## First experiment protocol

Generate two sequences of zeros and ones. Start each with a fair draw. In one sequence, each value repeats the preceding value with 80% probability. In the other, each draw is independent and fair. Give the program only the observations. Its task is to estimate the chance that the next value is one.

1. Reserve the earliest 60% for discovery, the next 20% for method selection and the last 20% for final evaluation. Fix sample sizes and seeds before running.
2. Compare a constant 50% benchmark with frequency estimates grouped by the last one or two observations. Learn the frequencies from the discovery data.
3. Automatically select the lowest validation Brier score, the mean squared difference between the predicted probability and the actual zero or one. Break ties in favor of the simpler method.
4. Freeze the choice. Score it and the benchmark on the final period. Report results across multiple seeds, including sample counts and calibration by forecast range.

A useful method should approach 80% after a one and 20% after a zero in the first sequence. On independent draws, expect no consistent advantage over 50%. Investigate any persistent advantage before moving on. This test checks whether the program can distinguish a useful pattern from a coincidence.
