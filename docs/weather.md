# Seattle precipitation replay

The event is at least 1 mm total precipitation on the target day. The [pinned daily extract](observations.md) includes all 1,461 dates from 2012 through 2015. The station, original publishing times and revision history are unknown. This limits the exercise to a retrospective replay. Do not treat it as an operational weather forecast.

We evaluated the last 600 days, May 11, 2014 through December 31, 2015, with 179 events and no missing days. Each of three chronological blocks starts with 800 earlier observations and scores the following 200 days. The experimental binary models reset between blocks and update after each revealed outcome. The calendar models use rolling histories. No weather model was fit using same-day observations. The first 61 days fall before the first rolling window.

| Method | Brier | Gain vs matching month benchmark |
|---|---:|---:|
| Monthly rate | .181486 | 0 |
| Original learner | .171684 | .009802 |
| Combined | .171202 | .010284 |
| Portfolio | .170741 | .010745 |
| Seasonal transition | .167290 | .014196 |
| Monthly rate, delayed | .182867 | 0 |
| Seasonal transition, delayed | .182152 | .000716 |

The benchmark uses wet counts in the target calendar month over the previous 800 days with half a pseudocount per outcome. The [seasonal model](rain_model.md) conditions on the last known wet or dry day and smooths nearby calendar dates. Both assume the previous day's observation is known. A second comparison removes that day from both histories and uses a two-day transition. The small delayed gain shows why real publication times matter.

[All scores](weather.csv) include three block scores and a descriptive sensitivity check. Resample circular blocks of 30 consecutive paired losses 4,000 times using seed 93002. The central 95% resampled gain range was .00257 to .02672 for seasonal and −.01001 to .01072 for delayed seasonal. These intervals depend on the block length, wraparound and the seasons present. They do not correct for multiple comparisons or establish future skill. The models must be tested on fresh dates at an identified station before deployment.
