# Does the improvement transfer?

The seasonal precipitation model improved on the monthly baseline in both cities when yesterday’s observation was available. With a one-day publication delay, New York scored slightly worse than its baseline. The formula rule rarely changed forecasts on new simulated families. Keep the existing browser defaults.

## Geographic check

The [frozen protocol](generalization-plan.md) preceded the independent evaluation. We used the [Seattle extract](observations.md) and [New York extract](external.md) for the same 600 days, May 11, 2014 through December 31, 2015. The event is at least 1 mm total precipitation. Seattle recorded 179 events and New York 141. The New York series is geographically separate, but the two archives share years and a provider. The Seattle replay reproduced the original probabilities and adds no independent evidence.

| City | Last observation | Seasonal Brier | Month Brier | Gain |
|---|---|---:|---:|---:|
| Seattle | Yesterday | .167290 | .181486 | +.014196 |
| Seattle | Two days earlier | .182152 | .182867 | +.000716 |
| New York | Yesterday | .172078 | .177569 | +.005491 |
| New York | Two days earlier | .180405 | .178525 | −.001880 |

The [seasonal model](rain_model.md) uses earlier transitions with the same gap. The month benchmark smooths the rate for that month using the same input window. Both use the preceding 800 days, removing the most recent day for delayed reports. The [New York comparison](new-york.csv) and [Seattle comparison](weather.csv) include log loss and scores for three successive 200-day blocks. The New York seasonal model improved in two of three blocks under the first assumption.

Reusing the [Seattle block resampling](weather.md) settings, the central 95% resampled gain range for New York was .00077 to .01071 with yesterday available, and −.00709 to .00285 when delayed. These descriptive ranges depend on the block length and the seasons covered.

We saved four separate [replay ledgers](ledger.md) with 600 issues and 600 settlements apiece. At simulated midnight UTC the program records newly available outcomes, then issues a probability for the day ending at the next midnight. Delayed reports are recorded one day later. The input archive lacks actual release times, station IDs and revision histories. No prospective forecast was issued. The offline timeline displays only settlements available on the selected day. It embeds the entire replay, so it is a display tool, not a way to conceal test outcomes.

## Six additional simulation families

The [frozen generators](blind_worlds.md) vary parameters between streams. Seeds 101000–101031 yield 32 streams per family and 38,400 scored targets with zero exclusions. The [existing rule](validation.md) fits on positions 0–599, validates on 600–799 and issues forecasts on 800–999. The reference probability conditions on hidden parameters. It is used only in evaluation. All task means have equal weight. The [full table](generalization.csv) gives per-family paired standard errors and admission counts.

The original Combined score was .203610 and the validated score was .203445. Mean gain was .000165 ± .000095 SE using within-family paired variances divided by 32, summed, square-rooted and divided by six. All four admissions on signed_vote improved and one admission on balance hurt. In 187 streams, including every even_split stream, the rule used Combined unchanged. The small number of changes and concentration in one family limit the evidence for transfer. Retain the rule for research only.

See [reproduction commands](../README.md#external-checks-and-forecast-tracking). Future work should capture actual release times and test prospective calibration at identified stations.
