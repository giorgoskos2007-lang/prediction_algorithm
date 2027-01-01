# Adaptive formula validation

Keep this method as a specialist for additional testing. It reduced average Brier loss in the simulated comparison. The four additional families still showed no benefit. The original browser model is unchanged.

## Why the rule changed

The [earlier screen](confirmation.md) rewarded a formula for beating simple lag models. It often admitted formulas that lost to an adaptive model. The new screen requires improvement on a separate validation period against the existing online challenger. The earlier evaluation informed this design. Seeds 97000–97011 are fresh, but the families are known.

## Test

For each of 28 families, use 12 streams of 1,000 observations. The [formula search](formulas.md) uses observed positions 0–599 only, including its internal chronological split. Freeze the expression. On positions 600–799 compare the formula with the existing regime, context and confidence challenger. Both forecasters update after each observed outcome. Accept a majority, parity or conditional expression only when its mean Brier gain exceeds both .003 and twice the sample standard error of its per-observation gains. This threshold is a heuristic because successive observations can be dependent.

Keep the decision fixed on positions 800–999. On admission, mix 80% prior mass on Combined and 20% on the formula using the [expedition](expedition.md) Brier update. On rejection use Combined exactly. The evaluator counts 66,610 paired one-step forecasts, 590 excluded missing targets and 100,580 formula evaluations across 336 streams. Missing positions follow the same observation policy as earlier rounds. No selection uses simulator probabilities.

## Findings

| Scope | Combined Brier | Validated Brier | Gain ± SE | Wins / losses / ties |
|---|---:|---:|---:|---:|
| All families | .180626 | .180313 | .000313 ± .000047 | 22 / 1 / 313 |
| Four additional families | .159910 | .159914 | −.000004 ± .000004 | 0 / 1 / 47 |

Each stream has equal weight. Standard errors combine independent paired seed variances within each fixed family, as in the expedition. See the [complete table](validation.csv) and summary.record for calibration and log loss. Compared with Combined, every admission on interaction, multiplex and majority helped. One false admission on rare_burst hurt. Many opportunities may have been missed. The two screening studies use different seeds, so their differences cannot be attributed solely to the new rule.

The next decision needs an untouched collection of diverse processes and prospective data with publication times. Preserve all three rounds as development evidence.
