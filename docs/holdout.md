# Independent simulated holdout

Each `holdout-v1` stream has 1,000 observations and no missing days. Python's random generator uses a separate seed string `holdout-v1/{name}/{seed}`. The target at index t is a one given observations strictly before t. The returned conditional probability uses only the model law, t and that prefix. Keep this probability, seed and task name with the evaluator.

| Name | Generation rule |
|---|---|
| renewal | Start with a fair bit. Flip the last bit with probability 5% after runs of length 1–2, 32% after 3–5 and 91% after 6 or more. |
| feedback | Start at 50%. The next rate equals 80% of the current rate plus 16% of the observed bit plus 0.02. The resulting rate moves continuously and tends back toward the center in expectation. |
| remote_gate | Start with 23 fair draws. Copy the bit 23 positions back, inverting it if lags 3 and 12 are both one. Follow that rule with 86% probability. |
| rare_burst | The base event rate cycles through 0.8%, 3.5% and 1.2% every 127 observations per level. Add 18 percentage points if any of the preceding four available positions contained a one. |

Freeze methods before scoring. If results inform later design, use new evaluation data for confirmation. These artificial processes test behavior under changing dependence and prevalence. They provide no direct evidence of accuracy on real events.
