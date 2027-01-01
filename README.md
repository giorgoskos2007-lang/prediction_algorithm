# The Eye

The Eye is a research project for discovering patterns and estimating event probabilities. The long-term goal is to apply this process across different domains and improve forecasts as new outcomes arrive.

**Status** — The local browser workspace and terminal run simulated binary forecasts. Real data and desktop packaging are still open.

## Open the forecast lab

From the repository root with Python 3.11+ and SQLite, run the following command.

```sh
python3 -m the_eye serve
```

Open [the local workspace](http://127.0.0.1:8765). The server binds to loopback on the computer running Python. Use `--port` to change the port. No external packages or accounts are required.

An empty history shows a labeled [reference summary](the_eye/web/reference.json) from the protected stress suite. **New experiment** runs a fundamentals exam, one or all stress tests, or a blind event search. Select a row to compare calibration and model scores. Expand the tables for exact values. **History** reopens saved results. **Replay** verifies the original protocol and forecasts before saving a linked copy. Cancellation before saving leaves no partial batch.

## Train and examine the fundamentals

Choose **New experiment → Fundamentals exam** for a comparison across 16 simulated problems. Start with 1,000 observations and four seeds for a quick check. Each sequence trains a [55-expert probability model](docs/learner.md) one observation at a time. The **Models** tab compares both starting distributions, the previous protected engine and the frozen training rate. **Calibration values** includes simultaneous uncertainty limits and the true conditional mean for each populated range.

The terminal offers the following reproducible experiments. The practice command rebuilds weights from training streams and verifies the stored selection without overwriting it. The next two commands reproduce the predeclared exams. Use one worker by omitting the optional worker flag.

```sh
python3 -m the_eye practice
python3 -m the_eye exam --size 2500 --seeds 32 --first-seed 3000 --workers 2
python3 -m the_eye exam --size 250 --seeds 32 --first-seed 4000 --workers 2
python3 -m the_eye predict 001101011010
```

The last command prints the next-bit probability and contributing evidence for a supplied sequence. It creates no database entry. For a smaller exam, try `python3 -m the_eye exam --scenario irregular --scenario rare`. Use `python3 -m the_eye summary 1` for JSON scores and calibration, substituting the actual batch ID. Keep Python files on LF line endings for byte-identical engine fingerprints. Exact replay requires the recorded Python version.

See the [exam protocol and findings](docs/fundamentals.md), [simulation design](docs/worlds.md) and [diagnostic definitions](docs/diagnostics.md). The first 60% of each sequence fits the benchmark, the previous engine uses the next 20% for selection and the last 20% supplies the reported scores. The new model's initial weights are selected on separate validation streams before the exam.

### Offline demo

Use the ID of a saved fundamentals exam with the default starting weights in place of 7 below. Open the resulting HTML file in a browser. It works offline and does not change the saved exam.

```sh
python3 -m demo.build 7 runs/EYE-Demo.html
```

**Replay** advances through the first seed of each simulation. The dashed line shows the simulator's true probability. The learner sees only earlier outcomes. **Try your own** accepts up to 2,500 bits. **Exam results** includes all seeds.

To compare the JavaScript learner with every saved test forecast and check the controls, run `node demo/test.cjs runs/EYE-Demo.html 7` with Playwright and Chromium installed. Set `CHROMIUM` to use a system browser executable.

### Optional two-engine check

For the abrupt reversal follow-up, run `python3 -m the_eye exam --size 2500 --seeds 16 --first-seed 5000 --workers 2`. Substitute the returned ID for 9 in `python3 -m the_eye guard 9 > runs/guard-9.json`. This read-only analysis combines both engines' forecasts one step at a time, verifies the cumulative Brier bound and returns the full comparison as JSON. It never replaces a saved forecast.

## Run the adaptive forecasting experiments

From the repository root, choose two new output directories. Both experiments run on two worker processes and leave the browser model and SQLite history unchanged.

```sh
python3 -m the_eye.research runs/research-1
python3 -m the_eye.followup runs/research-1 runs/research-2
python3 -m unittest discover -s tests -v
```

Open each `report.json` for paired scores, reversal windows and calibration by range. The first run records the frozen practice bank, candidate scores and selection. Both save the plan and all exam predictions. See [methods and results](docs/adaptation.md) before interpreting the simulations.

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

## Evaluate dynamic selection and memory

Run the [paired tournament](docs/tournament.md) on Python 3.11+ with the standard library. The first command stops after two trials. The second resumes the same directory and finishes the remaining trials. The third audits the complete trial matrix and writes scores.json and scores.csv in that directory.

```sh
python3 -m the_eye.rounds runs/rounds --budget 2
python3 -m the_eye.rounds runs/rounds
python3 -m the_eye.round_report runs/rounds
python3 -m unittest discover -s tests -v
```

Use one runner per directory. Ctrl+C interrupts the run. Restart with the same code, Python version and folder to reuse completed trial files. Unfinished work runs again. Use a fresh directory for a changed implementation. Each file with the .trial extension starts with a SHA-256 checksum line followed by JSON. These files contain research outputs and stay separate from the browser database.

## Run the branch comparisons

The [simulation study](docs/expedition.md) and [Seattle replay](docs/weather.md) are separate research workflows. The active application still uses its existing learner. The research runner uses Python 3.11+ on Linux with two workers and a POSIX file lock. Use an empty directory for a new implementation. The commands below show a four-trial stop followed by a resume.

```sh
python3 -m the_eye.expedition runs/replication --budget 4
python3 -m the_eye.expedition runs/replication --seconds 900
python3 -m the_eye.expedition_report runs/replication
python3 -m the_eye.explorer runs/replication runs/explorer.html
python3 -m the_eye.confirmation runs/confirmation
```

Open the HTML locally in a browser that permits scripts in local files. The explorer reads only its embedded results. The [follow-up](docs/confirmation.md) saves a separate comparison.csv and summary.record. Use `the_eye.rounds.load(Path(...))` to read checksum-prefixed records and trials.

The expedition budget limits newly started trials. Each batch contains up to two trials. Create an empty PAUSE file in its folder to stop after the current batch, move the marker away and rerun to resume. CANCEL records a permanent stop for that folder. The time limit is checked between batches and can overrun by setup or batch time. Completed trials survive restarts. A worker exception logs the failure, saves any successful sibling and stops the run. Resume after checking the failure. The separate confirmation command always uses a fixed matrix and resumes completed trials. It has no PAUSE or CANCEL markers.

For a new weather replay, use unused output filenames. The importer can reuse the verified cache in the archive.

```sh
python3 -m the_eye.observations runs/seattle-weather.csv
python3 -m the_eye.weather_exam runs/seattle-weather.csv runs/weather.json
python3 -m the_eye.weather_report runs/weather.json runs/weather.csv
python3 -m the_eye.weather_view runs/weather.json runs/weather.html
python3 -m unittest discover -s tests -v
```

Use the matching Python version and source revision for existing run directories. The archive contains the full earlier expedition and a byte-identical set of trial records regenerated with the repaired runner. Use runs/replication for current reports. To regenerate HTML or weather results alongside existing files, choose new output names.

## Review the final comparison

The [adaptive validation study](docs/validation.md) narrows formula admission using a separate validation period. Run these commands after generating the two HTML views and confirmation summary above. The dashboard embeds every view and can be copied as a single file.

```sh
python3 -m the_eye.validation runs/validation
python3 -m the_eye.validation_report runs/validation
python3 -m the_eye.decision_view runs runs/review.html
CHROMIUM=/usr/bin/chromium node tests/review.cjs runs/review.html
```

The optional last command uses Playwright with Chromium to verify phone and desktop layouts. The dashboard requires local JavaScript. The Seattle view also works on its own without JavaScript.

## External checks and forecast tracking

Reproduce the [geographic and simulation comparisons](docs/external-results.md) with the following commands. Use a new directory for the two-city replay. To regenerate from the archive, change the output directory and HTML filename, leaving saved ledgers intact.

```sh
python3 -m the_eye.generalization runs/generalization
python3 -m the_eye.observations runs/seattle-weather.csv
python3 -m the_eye.external runs/weather.csv
python3 -m the_eye.city_replay runs/seattle-weather.csv runs/weather.csv runs/cities
python3 -m the_eye.timeline runs/cities runs/timeline.html
python3 -m the_eye.ledger "runs/cities/New York-2.sqlite3" --mode replay summary --as-of 2014-05-12T00:00Z
python3 -m unittest discover -s tests -v
CHROMIUM=/usr/bin/chromium node tests/timeline.cjs runs/timeline.html
```

Open the standalone timeline locally with JavaScript enabled. The last optional command checks the controls at two browser widths using Playwright. [Ledger instructions](docs/ledger.md) cover issuing forecasts, recording subsequent outcomes, preserving corrections and reporting only the evidence available at a cutoff. Keep live logs separate from historical replay files. The archive contains replay examples only.
