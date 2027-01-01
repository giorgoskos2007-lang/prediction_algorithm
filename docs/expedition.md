# Which new methods helped?

The [first comparison](expedition.csv) extended the earlier [tournament](tournament.md). The reference here is **Combined**, the experimental dynamic model with a protected three-lag table. The original 55-expert learner is still the default in the browser.

## Procedure

Use the [reproduction commands](../README.md#run-the-branch-comparisons). Forecast the next binary observation at zero-based positions 800–999 of each length-1,000 sequence. The 24 fixed families use worlds-v1, challenge-v1 and challenges-v1. Evaluate on seeds 91000–91011, 288 streams. Omit missing outcomes from scoring and compress observed lags as before. There were 56,998 scored cases and 602 missing targets. All methods predict the same cases before updating. Only the evaluator sees generator probabilities.

- [Formula search](formulas.md) ran 86,256 candidate evaluations across the streams. This counts repeated expressions in different streams. Each search sees only the observed prefix, splits it chronologically, freezes the expression and updates its probability estimates online.
- [Lag memory](library.md) retains successful and rejected trials from eight practice families on seeds 90100–90102. It admitted suggestions in 154 streams. Empty memory uses the same local estimator with no suggestions. Combined retains the separate weight practice bank from the tournament.
- The context tree averages over prunings to depth ten. It uses half a pseudocount for each binary outcome, zero-padded history, equal split and leaf prior mass at internal nodes and log likelihoods.
- Portfolio starts with weights .80 Combined, .08 tree, .08 formula, .04 library. Each two-method alternative starts with .80 Combined and .20 on one new method. Update static path masses by exp(−2 × squared error) and use the binary Brier substitution. From initialization, excess cumulative Brier loss over Combined is at most −log(.8)/2 for Portfolio. Each scored prefix passed this check. There is no equivalent promise about any arbitrary subperiod.
- The primary comparison was Portfolio versus Combined. All stream scores receive equal weight. For paired gains, combine the 24 within-family sample variances divided by 12, take the square root, then divide by 24. This assumes independent streams and treats the families as fixed. The summary records calibration by forecast range with simultaneous bands across 240 task-method combinations. The explorer also reserves error probability for pooled bins.

## Findings

| Method | Mean Brier | Gain vs Combined ± SE | Families improved |
|---|---:|---:|---:|
| Original | .189613 | −.004021 ± .000302 | 12 |
| Combined | .185592 | 0 | – |
| Formula | .218210 | −.032618 ± .001181 | 5 |
| Context tree | .206948 | −.021356 ± .000570 | 9 |
| Lag library | .229179 | −.043587 ± .001352 | 7 |
| Empty library | .230636 | −.045044 ± .000885 | 5 |
| Combined + formula | .184991 | .000601 ± .000145 | 7 |
| Combined + tree | .185739 | −.000147 ± .000021 | 10 |
| Combined + library | .185871 | −.000279 ± .000008 | 9 |
| Portfolio | .185142 | .000450 ± .000139 | 10 |

The formula mixture benefited mainly from majority, multiplex and interaction. It lost on several switching and drifting processes. We froze a [follow-up rule](admission-plan.md) to check whether a stricter filter preserves those gains. The library slightly improved Brier over an empty one but worsened log loss. The data do not support replacing Combined with a standalone library or tree.

A descriptive uncertainty check compared the highest and lowest of the four component probabilities. When the gap was at least .20, mean squared distance between Portfolio and the true conditional probability was .00848 across 22,542 cases. Below .20 it was .00482 across 34,456 cases. The groups contain different tasks. This is an exploratory signal, not a calibrated uncertainty interval.

The original and repaired runners wrote identical records for all 288 trials. The repeat adds no new evidence. The archived original plan uses the earlier runner fingerprint. Use the replication directory with the final code.
