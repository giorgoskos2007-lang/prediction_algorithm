# The Eye architecture proposal

## First usable version

The training engine uses Python and a local SQLite database. The first visual application runs in a local browser. A later desktop version will reuse the same engine and experiment history.

The current entry point in `the_eye/__main__.py` calls the experiment history in `the_eye/history.py`. Training and evaluation in `the_eye/training.py` take no dependency on the terminal, storage or a future user interface. The optional local server in `the_eye/server.py` serves static HTML, CSS and JavaScript from `the_eye/web/`. Both clients call the same history and summary functions. The original engine stays unchanged for old fingerprints. The [stress suite](stress.md), aggregation and [event search](discovery.md) use separate modules.

The browser starts one bounded job at a time. It polls for progress and can request cancellation between trials until saving starts. Original two-source replays check cancellation once after computation. An interrupted or cancelled job has no saved batch. The local HTTP server requires same-origin JSON writes and a loopback host. Do not expose it as a public service.

The first version asks one question. Can The Eye learn a useful pattern in a simulated sequence and avoid claiming an advantage on independent noise?

| View | What the user can do | How to verify it |
| --- | --- | --- |
| Experiments | Choose a simulation, inspect its settings and run it | Start and cancel a run without opening a terminal |
| Results | Compare probabilities, benchmark scores and observed outcomes | Read exact chart values in a table and identify the test sample size |
| History | Find prior runs, compare methods and repeat a run | Restart the app and reproduce a saved score from the same inputs |

Use labeled controls, predictable tab order and visible keyboard focus. Preserve focus when results update. Provide text labels for status and avoid relying on color alone.

## Responsibilities

- The interface submits an experiment specification and reads progress and results. The terminal uses the same experiment functions synchronously.
- The experiment runner records settings, splits observations by time and manages cancellation. It gives discovery methods only the data allowed at that stage.
- Discovery proposes patterns and candidate models. The evaluator selects a method using validation data, then scores the frozen choice on reserved observations.
- The [experiment history](memory.md) stores specifications, forecasts, outcomes and failures. Replays create linked runs so earlier records remain available.

## Later research capabilities

Start automated model design by combining approved mathematical operations into new formulas. For example, a candidate could blend a recent event rate with a longer-term rate. Record the formula, inputs and search budget. Reject invalid probabilities and stop trials that exceed their limits. Keep the scoring rules and reserved outcomes outside candidate control.

Before adopting a candidate, compare it against the current method on fresh data using criteria fixed in advance. Preserve the existing method for rollback. Further redesign after seeing test results requires fresh evaluation data.

For continuous operation, schedule bounded runs. Show the current task, recent failures, remaining budget and stop controls. Save progress at safe boundaries. After an interruption, check which forecasts were saved before resuming so each forecast is recorded once.
