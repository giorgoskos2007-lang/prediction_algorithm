# Seasonal precipitation transitions

For the [daily precipitation event](observations.md), forecast a wet day using only the supplied chronological history. The last known day must be one or two days before the target. For a two-day gap the model learns two-day transitions directly, leaving yesterday unknown. Callers must exclude observations unavailable at the forecast cutoff.

1. Estimate the overall wet rate as (wet days + 0.5) / (days + 1). Empty histories return 50%.
2. Match earlier days that had the same wet or dry state one or two days before them, using the target's gap. Estimate their wet rate with 24 extra observations at the overall rate.
3. Restrict the matches to within 45 calendar days of the target's month and day in any year. Estimate their wet rate with 20 extra observations at the rate from step 2. This is the forecast.

Map month and day onto the year 2000 to retain February 29 and wrap around New Year. The 91-day window represents roughly one season. Smoothing limits extreme estimates in small groups. It reuses overlapping data and does not yield independent evidence or a posterior uncertainty interval. These fixed choices precede testing on the Seattle observations. The model assumes stable transitions across years and does not incorporate meteorological forecasts.
