# Frozen generalization families

The generator version is `blind-worlds-v1`. Each family and nonnegative integer seed identifies two Python Random streams with distinct suffixes for parameter draws and outcome innovations. Draw parameters once per 1,000-position series. At each position t starting at zero, sample one if the innovation is below the specified probability.

The reference probability conditions on the sampled environment and all outcomes strictly before t. A forecaster observes only the past outcomes. The reference therefore has an information advantage. Error against it includes uncertainty about unknown parameters. Keep family labels, seeds, environment parameters and reference probabilities outside model fitting and selection.

| Family | Probability law |
|---|---|
| signed_vote | Pick five distinct lags from 1–15 and independently negate each input with probability one half. Match the majority of these inputs except for a random error rate between .09 and .24. |
| even_split | Pick four distinct lags from 1–12. Favor one when exactly two inputs are ones, with a fair coin deciding whether to reverse that rule for the entire stream. Error rate ranges from .08 to .22. |
| random_rate | Independent draws given a single rate between .035 and .965. |
| phase_table | Repeat a table of 9–23 independently sampled probabilities between .08 and .92, starting at its first entry. |
| smooth_step | Start from .5 and add a signed height times tanh((t − center) / width). The sign is fair, height .19–.40, center 490–935 and width 28–140. |
| balance | Over the most recent 5–21 observations, count ones minus zeros as d. Predict .5 − .42 tanh(strength × d), with strength .30–1.15. Use all available observations before the window fills. |

Parameter draws are uniform over the stated ranges, with integer bounds inclusive for lags, lengths, center and width. Both nonlinear lag rules predict .5 until all requested lags exist. All outcomes are observed.

The generator was separated from forecasting code before evaluation. The generator tests use seeds 37 and 38 and contain no forecasting model. Reserve fresh seeds for evaluation and publish the comparison protocol separately.
