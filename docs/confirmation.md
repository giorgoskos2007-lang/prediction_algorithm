# Formula admission on fresh simulations

The [frozen rule](admission-plan.md) at commit 964d0b0 met its screening threshold for more investigation. It failed to demonstrate a benefit on [four additional families](holdout.md). Keep it experimental.

Across 448 independent streams, 134,138 formula evaluations used only prefixes. The experiment scored 88,754 paired predictions after excluding 846 unobserved targets. The reference was Combined. All methods kept their previous settings. See [per-task outcomes](confirmation.csv) and [the commands](../README.md#run-the-branch-comparisons).

| Forecast | Mean Brier, all 28 tasks | Mean Brier, four new tasks |
|---|---:|---:|
| Combined | .180292 | .156921 |
| Always include formula mixture | .179834 | .157083 |
| Admit after validation | .179654 | .156985 |

Mean paired gain was .000638 ± .000112 SE with equal weight per task. The new families alone showed −.000064 ± .000015. SE uses within-family paired variances divided by 16, summed and square-rooted, then divided by the number of families. All five independent controls tied Combined.

Of 101 admissions, the 48 on interaction, majority and multiplex all improved the reference. Every other admission lost ground. Another 347 streams kept Combined. Beating a constant or one lag during selection did not ensure improvement over an adaptive forecaster. This motivated a separate test on unused seeds with an adaptive validation comparator.
