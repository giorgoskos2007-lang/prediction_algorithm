# Adaptive forecasting experiments

Keep the existing browser learner as the default. The experimental challenger improved average scores twice, but gains concentrated in a few simulations. Retrieved weights hurt after reversals. Neither experiment establishes real-world accuracy.

## Two held-out exams

Each row averages trial scores equally over 19 worlds and 16 seeds per world. Lower scores are better. Gain is baseline Brier minus method Brier. SE combines independent within-world paired sample variances divided by 16, summed and square-rooted, then divided by 19. This treats the worlds as fixed. See [per-world scores](adaptation.csv) for wins and losses. Each world's score columns pool forecasts, while gains weight each stream equally, which matters for missing data.

| Exam | Method | Brier | Log loss | Mean squared error against simulator probabilities | Gain ± SE |
|---|---|---:|---:|---:|---:|
| 1 | Original learner | .193666 | .567947 | .008523 | 0 |
| 1 | Challenger | .191491 | .562952 | .006438 | .002175 ± .000150 |
| 1 | Transfer | .193875 | .568372 | .008716 | −.000209 ± .000020 |
| 1 | Validation gate | .193870 | .568371 | .008732 | −.000204 ± .000014 |
| 1 | Training rate | .235139 | .655403 | .050052 | −.041473 ± .000808 |
| 2 | Original learner | .193163 | .566068 | .008442 | 0 |
| 2 | Same challenger | .190955 | .561206 | .006236 | .002208 ± .000166 |
| 2 | Conservative mixture | .191520 | .562549 | .006811 | .001643 ± .000144 |
| 2 | Transfer | .193352 | .566449 | .008633 | −.000189 ± .000027 |
| 2 | Guarded transfer | .193167 | .566070 | .008444 | −.000003 ± .000003 |

In exam 1 the challenger improved 7 of 19 world means. Its first ten predictions after a reversal gained .06044 Brier on average across 16 streams, with 15 wins. In exam 2 the conservative mixture gained .03116 over the same window and won all 16. The windows are descriptive. No method receives a change signal, but the reversal coincides with the known evaluation boundary where the conservative mixture starts.

The first gate accepted 185 of 304 transfers. Of those, 45 scored worse than the original, including every reversal. Earlier similarity can be misleading after a change. The second guard reduced that cost, with no clear overall advantage. Keep transfer off by default.

### Calibration

The [diagnostic bands](diagnostics.md) allocate .05 across five methods and 19 worlds per exam. Inspect counts even when bands are wide. In exam 2 the challenger's 10–20% drift forecasts averaged 16.4% over 192 cases, versus 26.6% observed and 23.7% expected from the simulator. The conservative mixture averaged 16.3% over 274 cases with 24.1% observed. The challenger's hidden-state 70–80% bin contained just 11 cases. Different methods put different cases in each bin. Drift remains unresolved. Test unfamiliar slopes, periods and off-boundary reversals before considering adoption.

## Reproduction and safeguards

Use the [README commands](../README.md#run-the-adaptive-forecasting-experiments). All runs forecast one step ahead, targeting a one at index t using observations strictly before t. Each stream has 1,000 positions. The training-rate benchmark uses positions 0–599. Report positions 800–999, updating only after each forecast. Exam 1 used seeds 73100–73115 and scored 59,976 cases. Exam 2 used 74100–74115 and scored 59,980. Respectively 824 and 820 targets were missing.

- Use the 16 [worlds-v1 simulations](worlds.md) plus challenge-v1. Gaps hides 25% of a triangular rate process independently, decoy switches from 85% repetition to noise at 750, and multiplex copies lag 3 or 8 with 75% probability depending on lag 2. Missing bits skip learning and scoring. Observed-bit models compress gaps. The cycle model advances time through gaps.
- Practice uses eight existing practice families and seeds 71100–71103. Store expert weights after 1,000 observations and signatures from the first 400. Practice finishes at logical time 0 before retrieval at 1. Compare observed rate and lag 1, 2, 5 and 7 agreement by squared distance. Mix the three closest final weight vectors equally, then average with the default prior. Replay the target prefix through this learner. Accept transfer only for positive cumulative Brier gain over positions 400–799 in the gated method. The ungated comparator always uses it.
- Search seeds 72100–72103 evaluate every nonempty subset of regime filters, trend forecasts, five-bit contexts and confidence adjustments. Each mixture starts with half its mass on the original learner. Update by predictive likelihood with .001 uniform redistribution. Stop after 15 subsets. Lowest mean validation Brier wins, breaking ties by fewer operations then enumeration order. The selected subset excludes trend. Save selection before generating exam forecasts. This is a fixed search over approved operations with no generated code or automatic deployment.
- Exam 2 follows inspection of exam 1. At index 800 start a likelihood mixture with 90% original, 8% challenger and 2% triangular cycles of periods 160, 240, 320 and 480. Separately test a 90/10 original/transfer mixture. Update both after each observed outcome. These families use known simulator structure. Fresh seeds test new draws within the same families.
