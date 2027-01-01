# Reading a probability exam

The [diagnostics module](../the_eye/diagnostics.py) scores forecasts after they have been issued. Each row needs a forecast p, the observed bit y and the simulator's conditional probability q of a one given the available history. The simulator supplies q only to the evaluator.

## Accuracy and uncertainty

| Statistic | Meaning |
| --- | --- |
| Brier | Average (p − y)². Lower is better. |
| Log loss | Mean negative natural log of the probability assigned to the realized bit. Clip that probability to [10⁻¹², 1 − 10⁻¹²] for this metric only. Confident errors are expensive. |
| Oracle MSE | Average (p − q)². This measures probability error directly in simulations. |
| Bias | Mean p − y. Positive values indicate overprediction of ones. |
| Oracle bias | Mean p − q. This removes noise from the individual draws. |

For a given past, expected Brier loss equals q(1 − q) + (p − q)². A perfect estimate of a 50% event therefore has expected Brier 0.25 and oracle MSE zero. A low Brier score alone can be misleading on rare events. Compare with a benchmark on exactly the same observations. Oracle MSE measures the predictable part of the loss relative to the simulator, which may know a schedule the learner cannot infer.

For paired comparisons, subtract the candidate's loss from the benchmark's loss within each independently generated seed. Report the mean gain and the sample standard deviation of these differences divided by the square root of the number of seeds. Positive gains favor the candidate. A standard error describes sampling variability across seeds. It gives no guarantee that a small advantage will persist, especially after searching many candidates. Replays contribute no new evidence.

## Calibration with changing probabilities

Group forecasts into ten fixed ranges [0%, 10%), [10%, 20%) and so on, including 100% in the final range. Record the count, mean forecast, observed fraction of ones and mean oracle probability in each populated bin. Mark counts below 100 as sparse. The output also gives lower and upper confidence limits (`low` and `high`) for the average true conditional probability in each bin. A flag means the mean forecast falls outside those limits. No flag can also mean too little data to detect the error. Opposing errors can cancel within a bin.

The default confidence level is 95% simultaneously across all ten bins and all prefixes of **one** sequential evaluation. For joint coverage across K predeclared evaluations, pass `alpha=0.05/K` to each. Choose the reporting scope before seeing scores. Use each outcome once per report, in chronological order within each stream. Forecasts and bin membership must be fixed before observing the corresponding outcome. The calculation allows dependent outcomes and changing conditional probabilities. Never pool duplicate replays or several models' predictions for the same outcome into a single sequence.

### Why these intervals work

For a fixed bin let n be its count, S the sum of y − q for its cases and V = n/4. The forecast determines whether the next observation enters this bin before the outcome arrives. Each selected residual has conditional mean zero and lies in an interval of width one. Hoeffding's lemma therefore gives a nonnegative supermartingale exp(λS − λ²V/2) for every fixed real λ. Its initial value is one.

Average over a centered normal distribution on λ with fixed precision ρ = 8. Completing the square gives the process

> sqrt(ρ / (ρ + V)) × exp(S² / (2(ρ + V))).

Ville's inequality bounds the chance that this process ever reaches 10/α by α/10. Apply a union bound over ten bins. Solving for the average true probability gives the observed fraction plus or minus

> sqrt((ρ + V) × (2 log(10/α) + log(1 + V/ρ))) / n.

Clip the endpoints to [0, 1]. These are conservative confidence sequences for bin averages. They do not predict the next outcome or certify calibration in subgroups. The reported limits and flags use only issued forecasts and observations. The separate oracle column helps diagnose errors that the bounds may miss.
