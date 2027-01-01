# The Eye roadmap

## Confirmed direction

The program should independently explore data, discover patterns, compare methods and estimate event probabilities. It should be able to explain forecasts, with accuracy and calibration taking priority. Development is open-ended across domains.

Support both user-defined questions and autonomous event discovery. Persistent memory and cross-domain testing are core priorities. The Eye should eventually find and collect relevant online data.

The local web interface comes first, with mouse and keyboard navigation. A desktop version follows. Terminal controls are secondary. Longer-term goals include continuous research and the ability to design and test new algorithms under controlled conditions.

Each Cloud session publishes its work on a separate branch. Merging a reviewed revision into `main` requires explicit user approval under the [session rules](../AGENTS.md).

## Open decisions

- Which real event and time horizon should come first? Where will the observations come from?
- Choose the web framework for the [visual workflow](architecture.md). The training engine uses Python and SQLite.

## Proposed milestones

- [x] Document the vision and evaluation standards.
- [x] Define Cloud start and end commands and keep a [session log](sessions.md).
- [x] **Train and select models on simulated data.** See the [first results](training.md) and [memory checks](memory.md).
- [ ] **Stress-test model selection.** Add a pattern that requires two observations, a changing pattern and independent draws with an unknown base rate. Compare with a learned constant predictor on fresh seeds.
- [ ] **Test reuse of findings.** Verify that retrieval excludes future evidence before introducing historical findings into training.
- [ ] **Complete the first visual workflow.** Start a simulation, compare results and reopen a saved run after restart. Test the entire flow once with only the keyboard and once with only the mouse.
- [ ] **Package the desktop version.** Reuse the web workflow and verify that saved experiments remain accessible.
- [ ] **Discover events without a prompt.** Give the system several simulated series, including independent noise. Log all proposed events and freeze the shortlist before testing on fresh draws. Measure false discoveries across repeated runs.
- [ ] **Find and collect online data.** Start with one public source. Verify usage terms, record when observations became available and check that repeat imports avoid duplicates.
- [ ] **Forecast a real event.** One option is next-day rainfall of at least 1 mm at a single station. Verify observation availability and compare against a seasonal benchmark.
- [ ] **Track performance over time.** Save forecasts before outcomes arrive. Compare calibration and errors across seasons. Test updated methods on fresh observations.
- [ ] **Try another domain.** For example, estimate the chance that a stock closes higher next session. Compare forecasts with and without suggestions from earlier domains under the same search budget. Record whether transfer helped, hurt or made no measurable difference.
- [ ] **Add optional terminal controls.** Replay a saved experiment and verify agreement with the visual interface.
- [ ] **Test automated model design.** Generate a new candidate from allowed operations. Verify that invalid candidates are rejected, resource limits work and the evaluator remains unchanged.
- [ ] **Enable continuous research.** Test pause, resume, cancellation, budget exhaustion and recovery after interruption without duplicating forecasts.

## First experiment protocol

Generate two sequences of zeros and ones. Start each with a fair draw. In one sequence, each value repeats the preceding value with 80% probability. In the other, each draw is independent and fair. Give the program only the observations. Its task is to estimate the chance that the next value is one.

1. Reserve the earliest 60% for discovery, the next 20% for method selection and the last 20% for final evaluation. Fix sample sizes and seeds before running.
2. Compare a constant 50% benchmark with frequency estimates grouped by the last one or two observations. Learn the frequencies from the discovery data.
3. Automatically select the lowest validation Brier score, the mean squared difference between the predicted probability and the actual zero or one. Break ties in favor of the simpler method.
4. Freeze the choice. Score it and the benchmark on the final period. Report results across multiple seeds, including sample counts and calibration by forecast range.

A useful method should approach 80% after a one and 20% after a zero in the first sequence. On independent draws, expect no consistent advantage over 50%. Investigate any persistent advantage before moving on. This test checks whether the program can distinguish a useful pattern from a coincidence.
