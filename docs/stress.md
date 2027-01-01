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
