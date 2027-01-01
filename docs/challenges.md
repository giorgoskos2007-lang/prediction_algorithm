# Additional simulated challenges

Version `challenges-v1` returns 1,000 binary observations and the conditional probability of a one at each zero-based position. Use only earlier observations to predict each target. Keep the probabilities and task identity with the evaluator. Each task and seed use a separate Python random stream keyed by version, task and seed. All outcomes are observed.

| Task | Conditional law | What to check |
|---|---|---|
| late_flip | Seven fair draws encode an integer from 0 to 127, first draw least significant. Add 832 to obtain the switch position. Starting at position 7, repeat the previous bit with probability 84% before the switch and 16% from the switch onward. | The reversal occurs 32–159 positions into a test starting at 800. Every trial includes at least 41 post-switch forecasts. |
| sweep | At position t the event rate is 0.5 + 0.38 sin(2π(t/367 + t²/240000)). | A smooth oscillation speeds up through evaluation. |
| majority | Start with nine fair draws. Match the majority of lags 1, 4 and 9 with probability 83%. | A single lag captures only part of the dependence. |
| near_fair | Independent draws with event rate 48%. | A small imbalance can look like noise. |
| infrequent | Independent draws with event rate 6%. | Check overreaction to long stretches of zeros. |

The reversal time is deterministic given the first seven observations. This keeps the conditional probabilities exact without revealing any latent schedule to the learner. The evaluator may align scores to the actual switch after predictions are complete. These simulated families test particular behaviors and cannot establish real-world performance.
