# Stress suite

## Evaluation plan

Before inspecting final scores, fix the six scenarios below, 10,000 observations each, seeds 500–549. Use seeds 100–119 for development only. Treat the results as simulations. Each stream has its own Python Random seed string `stress-v1/{scenario}/{seed}`. There are no missing cases or exclusions.

- **Repeat** starts fair, then repeats the last value with probability 0.8.
- **XOR** starts with two fair draws. The next value equals the exclusive OR of the last two with probability 0.8. A single bit alone gives no information in the stationary distribution.
- **Switch** alternates between 80% repetition and 80% flipping every 200 positions, starting with repetition.
- **Reversal** follows repeat until the first test position, then flips with probability 0.8. This deliberately breaks the validation assumption.
- **Biased** and **noise** are independent draws with probability 0.73 and 0.50 of one, respectively. Neither probability is handed to the learner.

Each forecast predicts a one at index t using observations through t−1. Fit on [0, 6000), select on [6000, 8000), evaluate once on [8000, 10000). The primary metric is the reduction in mean test Brier against the training fraction of ones. Report paired standard errors across independent seeds, not across correlated individual forecasts. For other lengths the split stays 60/20/20.

## Candidates in tie order

1. **Rate** always predicts the training fraction.
2. **Fair** always predicts 0.5.
3. **One** and **two** use frozen frequencies by context, falling back to 0.5 for unseen contexts.
4. **Recent** uses the preceding bit as context and discounts all counts by 0.97 per step before adding each newly observed transition. Add half a count per outcome when forecasting. Warm up on training transitions.
5. **Blend** starts validation with equal weights on the preceding five experts and the complement of the one-bit forecast. Predict their weighted mean. After each outcome, multiply weights by the probabilities each assigned to that outcome and normalize. Redistribute 0.5% uniformly after each update so a poorly performing expert can recover. This is a fixed-share mixture.

The raw winner minimizes validation Brier. The guarded selector falls back to rate unless the raw winner's mean gain exceeds twice the estimated standard error from 20 contiguous validation blocks. This heuristic does not guarantee a false positive rate. Freeze the choice and update rules at the test boundary. Continue online state across that boundary.

Compare with the raw selector and the validation winner among the first four (static) models. Also report each individual test score for diagnostics. Never use those diagnostics to pick a winner on the same data. The [original experiment](training.md) stays separately replayable.

## Follow-up plan after the reversal failure

In the first suite the guarded selector scored 0.520866 on reversal. It kept the previously accurate static model throughout the test. For a separate evaluation, freeze the six experts, generators and sample size, enable `--protect` and use **new seeds 700–749**. Compare against guarded selection on the exact same streams. Check the bound below on every trial. This follow-up tests a redesign motivated by the original results.

Use the squared-loss Aggregating Algorithm for binary outcomes. At test start put half the mass on the guarded choice and divide the rest equally across all six experts. For each possible outcome y calculate G(y) as the weighted sum of exp(−2(p−y)²) over expert probabilities p. Issue ½ + log(G(1)/G(0))/4. Only then multiply weights by the corresponding factor for the observed outcome. Store log weights to allow recovery after long losing streaks.

For binary Brier loss, this substitution satisfies exp(−2(f−y)²) ≥ G(y) for normalized weights and combined forecast f. Multiplying the inequalities over time telescopes the weight normalizers. Thus the total loss exceeds any individual expert's by at most −log(initial weight)/2. At 2,000 test cases this gives a mean excess of at most log(12)/4,000 ≈ 0.0006213 versus any of the six, including the learned rate. This comparison is cumulative against each whole stream. It does not bound short-term losses, ensure calibration or guarantee that any expert is good.

## Results

Python 3.12.14 reproduced both batches exactly in separate processes. Each batch contains 600,000 held-out forecasts across 300 streams. Each row represents 50 seeds and 100,000 forecasts per batch. Lower Brier is better.

| Process | Rate 500–549 | Guarded 500–549 | Rate 700–749 | Guarded 700–749 | Aggregate 700–749 | Gain vs rate ± paired SE, 700–749 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeat | 0.2501712 | 0.1601875 | 0.2502358 | 0.1604783 | 0.1605464 | +0.0896894 ± 0.0007531 |
| XOR | 0.2501921 | 0.1595484 | 0.2500721 | 0.1603563 | 0.1604603 | +0.0896118 ± 0.0006537 |
| Switch | 0.2501039 | 0.1939573 | 0.2501165 | 0.1941892 | 0.1941677 | +0.0559489 ± 0.0005751 |
| Reversal | 0.2501849 | 0.5208660 | 0.2501226 | 0.5204100 | 0.1630257 | +0.0870968 ± 0.0007171 |
| Biased | 0.1967084 | 0.1967086 | 0.1976224 | 0.1976220 | 0.1976765 | −0.0000541 ± 0.0000058 |
| Noise | 0.2500396 | 0.2500383 | 0.2500122 | 0.2500135 | 0.2500276 | −0.0000154 ± 0.0000136 |

- The guarded selector picked the two-bit model on all 100 XOR streams across both batches. On switch, its first-batch score of 0.1939573 improved on the static selector's 0.2179960.
- On the same fresh reversal cases, aggregation cut Brier by 68.7% relative to guarded selection. The blend alone scored slightly better at 0.1624303. All 300 aggregate trials satisfied their loss bounds.
- Aggregation had a small measurable cost on biased independent data. Its fair-noise loss was close to the estimated rate's loss. Neither control supports claiming a predictive advantage.
- The switch process remains miscalibrated. For example, 346 forecasts below 10% averaged 8.83%, yet 22.54% were ones. The [reference summary](../the_eye/web/reference.json) contains every populated bin, sample size, model comparison and seed range.

These tests use constructed sources. Results cannot establish performance on real events. An irregular shift schedule on unused streams would be a useful follow-up.
