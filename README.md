# The Eye

The Eye is a research project for discovering patterns and estimating event probabilities. The long-term goal is to apply this process across different domains and improve forecasts as new outcomes arrive.

**Status** — The local browser workspace and terminal run simulated binary forecasts. Real data and desktop packaging are still open.

## Open the forecast lab

From the repository root with Python 3.11+ and SQLite, run the following command.

```sh
python3 -m the_eye serve
```

Open [the local workspace](http://127.0.0.1:8765). The server binds to loopback on the computer running Python. Use `--port` to change the port. No external packages or accounts are required.

An empty history shows a labeled [reference summary](the_eye/web/reference.json) from the protected stress suite. **New experiment** runs one simulation, all six stress tests, or a blind event search. Select a row to compare calibration and model scores. Expand the tables for exact values. **History** reopens saved results. **Replay** verifies the original protocol and forecasts before saving a linked copy. Cancellation before saving leaves no partial batch.

## Reproduce the research

```sh
python3 -m the_eye stress --first-seed 500 --seeds 50
python3 -m the_eye stress --protect --first-seed 700 --seeds 50
python3 -m the_eye discover --first-seed 900 --seeds 200
```

Read the [stress results](docs/stress.md) for the abrupt reversal failure and the follow-up with online aggregation. The [event search](docs/discovery.md) records all 36 candidate rules per stream, including failures. These seeds reproduce published results. Use fresh seeds for new evaluations.

To audit earlier evidence, substitute the reserved run ID and a UTC cutoff at or before that run's timestamp in `python3 -m the_eye evidence 5 --before 2027-01-01T00:30:00Z`. The [memory notes](docs/memory.md) describe exclusions.

## Verify the workspace

```sh
python3 -m unittest discover -s tests -v
```

An optional browser test requires Node.js and Playwright with Chromium. Run `node tests/browser.cjs` or set the executable explicitly with `CHROMIUM=/usr/bin/chromium node tests/browser.cjs`. It starts temporary servers and separate databases, runs the mouse and keyboard workflows, restarts the server and checks replay.

## Run the training experiment

Use Python 3.11 or newer with SQLite support. The first experiment uses only the standard library. Run these commands from the repository root.

```sh
python3 -m the_eye train
python3 -m the_eye history
```

The training command fits probability tables, selects a model and reports scores on unseen outcomes. Each batch gets an ID in `runs/history.sqlite3`, excluded from Git. Use the ID printed by training in place of 1 below.

```sh
python3 -m the_eye show 1
python3 -m the_eye replay 1
python3 -m the_eye export 1 > runs/batch-1.json
```

A replay checks the engine fingerprint, Python version and every trial before saving a linked copy. For a fresh evaluation, use unused seeds, for example `python3 -m the_eye train --first-seed 200 --seeds 20 --size 10000`. See the [training protocol and first results](docs/training.md) for interpretation and limitations.

## Using The Eye

The workspace supports mouse and keyboard controls. The terminal also supports full JSON export, evidence audits and larger batches.

Over time, The Eye should be able to run unattended and design new models and algorithms in a controlled environment. Mathematical correctness, scientific validation, reproducibility and a modular design take priority over rapid feature development.

See the [proposed architecture](docs/architecture.md) for the first workflow and how it can grow.

## Two ways to start

- **Directed discovery** starts with a question you choose, such as “Will it rain tomorrow?”
- **Undirected discovery** starts with observations. The Eye proposes measurable events and searches for patterns that could help forecast them. It must test promising findings on fresh observations.

Both modes share a [persistent experiment history](docs/memory.md). The Eye should remember what worked, what failed and under which conditions. A finding in one domain can suggest what to test in another. The longer-term plan includes finding and collecting relevant online data and tracking its source.

## What should the program tell us?

Imagine asking whether a weather station will record at least 1 mm of rain tomorrow. Here is an illustrative result using invented numbers.

| Question | Example answer |
| --- | --- |
| How often does it rain here at this time of year? | 30% of days |
| What pattern did the program find? | Falling pressure combined with high humidity |
| What happened on similar days in the discovery data? | Rain followed 60 of 100 times |
| What probability does the selected model give tomorrow? | 55% |

The historical frequency describes a group of past cases. The forecast can differ because the model considers other information and the limited number of examples. To check calibration, look at many new days assigned probabilities near 55%. Rain should occur on roughly 55% of those days.

## How it should work

1. Define an event, a forecast time and the information available then.
2. Automatically search past observations for patterns such as repeated sequences, trends and combinations of conditions.
3. Compare simple rules, statistical methods and machine learning on later observations. Include a benchmark such as the seasonal rain rate.
4. Select the method that performs best in validation. Test the entire selection process on fresh data. If the evidence for improvement is weak, report that and keep the benchmark.
5. Present the event probability alongside its benchmark. Offer a brief explanation and supporting evidence on request.
6. Record outcomes, check calibration and repeat the comparison as new data arrives.

The [roadmap](docs/roadmap.md) tracks development milestones. See [AGENTS.md](AGENTS.md) for development and evaluation standards.

See the [session log](docs/sessions.md) for recent decisions and next steps.
