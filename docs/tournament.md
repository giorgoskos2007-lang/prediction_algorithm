# Dynamic selection and pattern discovery

The combined method reduced mean Brier score by 2.29% on this set of simulated tasks. Most of the gain came from majority, interaction and multiplex. It lost to the original learner on 13 of 24 task means, including all five independent controls. Keep the existing default. These trials provide no evidence about performance on real data.

## Reproduce the comparison

Follow the [runner instructions](../README.md#evaluate-dynamic-selection-and-memory). The fixed plan used Python 3.12, seeds 80100–80115, 16 [original families](worlds.md), three [additional families](adaptation.md) and five [new challenges](challenges.md). This gives 384 sequences of length 1,000. The target is a one at the next position. All models see only earlier observed outcomes. Score indices 800–999, skipping 795 missing outcomes in gaps. Each method scored the same 76,005 cases. Missing values advance only the cycle clock. The other models count observed positions.

| Method | Mean Brier | Gain over original ± SE | Task means improved |
|---|---:|---:|---:|
| Original | .188063 | 0 | – |
| Challenger | .185995 | .002069 ± .000191 | 9 |
| Raw transfer | .188443 | −.000379 ± .000026 | 11 |
| Selective transfer | .188064 | −.0000011 ± .0000009 | 8 |
| Dynamic selector | .186312 | .001751 ± .000169 | 12 |
| Selected pattern or fallback | .204972 | −.016908 ± .001604 | 3 |
| Combined, primary comparison | .183751 | .004312 ± .000235 | 11 |

Scores weight each stream equally. Standard errors combine independent paired seed variances within fixed tasks, dividing each variance by 16, summing and taking the square root, then dividing by 24. They do not measure uncertainty about unseen task families. The [full score table](tournament.csv) includes log loss, error against simulated probabilities, and per-task wins. The generated scores.json also includes [calibration](diagnostics.md) with .05 allocated across 24 tasks and seven methods. Sparse bins have fewer than 100 observations.

## Decisions and safeguards

- At position 400, retrieve three prior practice streams using [prefix similarity](adaptation.md). Selective transfer discounts past Brier gains at .98 and .80, rejects large disagreements and recent losses, and limits borrowed weight to half. Its cumulative excess Brier budget of .05 starts at 400 and includes validation. Transfer alone hurt on average. Selective transfer was close to neutral.
- At position 800, the dynamic selector starts with masses .70, .23, .05 and .02 on the original, challenger, cycle and selective forecasts. A static track retains 75% of starting mass. A switching track redistributes 2% of its mass after each observation. Both use the binary Brier aggregating algorithm. The static original path bounds cumulative excess Brier loss from initialization by −log(.75 × .70)/2. The audit checked every scored prefix. This bound applies only to the dynamic selector.
- Fit all 120 triples of observed lags 1–10 on positions 0–599 after ten observations, with one pseudocount per outcome. Rank by Brier on 600–799 with the online original as first tie choice, then lexicographic triples. Freeze the winning table. The original remains online if selected. Log every validation score. The search often overfits, selecting a triple on 15 of 16 fair-noise streams.
- The combined forecast starts at 95% dynamic and 5% selected pattern or fallback, then updates by predictive likelihood. It has no claimed Brier bound. In the first ten observations after a late flip, the dynamic selector beat the original on 16 of 16 streams and the combined method on 15 of 16. These windows are descriptive.
- The runner enforces a finite trial budget and checks fingerprints and file integrity on resume. It completed two trials then resumed for 382. All 384 sets of scores were checked against regenerated simulation targets and 24 trials, one per world, reproduced exactly in a separate process. Checkpoints record selected explanations, predictions, sources and outcomes. Run only one writer at a time. This is a bounded research workflow. Crash recovery during initial manifest creation and continuous unattended operation remain untested.

The next evaluation should test stricter pattern admission on fresh families and seeds. Keep the existing results for comparison and never reuse these seeds as a new final test.
