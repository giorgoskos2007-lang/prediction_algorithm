# How The Eye should remember experiments

Persistent memory should let a future run answer three questions. What have we tried? Under what conditions did it work? What should we test next?

## Current training history

Each completed batch occupies one SQLite row with a UTC timestamp, protocol, optional replay parent and all simulated trials. Each trial retains the observations, chronological boundaries, fitted tables, validation scores, selected depth, test probabilities and final score. Forecast index zero refers to the target at the test boundary. See [training](training.md) for details.

Replaying a past batch never consults later runs. Automatic retrieval of prior findings, logging interrupted jobs and reuse across domains remain future work.

## Proposed records

| Record | What to keep |
| --- | --- |
| Experiment | Unique ID, domain, discovery mode, question, forecast horizon, source version, time boundaries, code version and random seed |
| Candidate | Pattern, method, parameters, benchmark, selection rule and links to any earlier findings that suggested it |
| Forecast | Issue time, event definition, probability and benchmark probability |
| Outcome | Forecast ID, observed result, availability time and any subsequent corrections |
| Finding | Supporting run IDs, evidence available as of a given date, sample size, scores, calibration, limitations and conflicting evidence |

Preserve original forecasts when outcomes arrive. Append corrections and later evaluations so earlier decisions remain reproducible. Retain the source reference and transformation details when raw observations cannot be stored.

## Reusing a finding

Suppose rain often follows a rainy day at one station. The reusable idea is to test whether the previous outcome helps predict the next one. At a different station or in a financial series, estimate the probabilities again from local data. Compare against a local benchmark and keep the result even if the idea fails.

During historical evaluation, retrieve only findings available at the simulated forecast time. Exclude findings derived from the current reserved test observations, including copies under another dataset name.

## First experiment checks

1. Save both simulated runs from the [roadmap](roadmap.md). Restart the program and retrieve the candidates, scores and original forecasts for each run.
2. Recompute the scores from saved forecasts and outcomes. Verify they match the original report.
3. Save a follow-up test linked to an earlier finding. Verify the original record remains unchanged and that unsuccessful candidates are still searchable.
4. Insert a later finding and replay an earlier forecast. Verify that neither the retrieved evidence nor the forecast changes.
