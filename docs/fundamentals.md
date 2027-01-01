# Fundamentals examination

## Frozen evaluation plan

This is a binary probability exercise. Every target is a one at index t, forecast from bits through t−1. No labels describing the source, seeds, true probabilities, evaluation results or future bits reach the learner. The evaluator alone uses the simulated conditional probabilities. Each case is observed, with no gaps or discarded test outcomes. Each new stream starts with fresh state.

### Practice and selection

Train on noise, biased draws, rare events, repetition, XOR, delay, seasonality and switching. Each has 12 independent streams of 1,000 observations (seeds 2000–2011). Estimate a shared starting and reset distribution over the learner's experts. Sample each expert before every fourth observation, starting at index 0. In each 100-bit block, multiply its 25 assigned outcome probabilities. Fit mixture weights to these block likelihoods with 20 expectation-maximization updates, retaining 20% of the original distribution at each step. This is a training objective, not evidence that a single expert generated each block.

On separate validation seeds 2100–2111 compare the default and fitted distributions over the last 400 of 1,000 outcomes in each practice world. Average equally over worlds per seed. Adopt the fitted distribution only if its mean Brier improvement exceeds one paired seed standard error and its mean log loss does not increase. This is a selection heuristic. Retain the rejected candidate and all validation scores. The decision is shared across exam streams. No exam outcomes can revise it.

### Independent examinations

- Primary examination uses seeds 3000–3031, 2,500 bits per world. Small-sample examination uses seeds 4000–4031, 250 bits each. Use all 16 [worlds](worlds.md) on both exams. The eight other worlds are excluded from prior training and selection. Transfer here means new simulated dynamics, with the same binary data type.
- Use the first 60% to fit the frozen rate benchmark. The previous protected engine uses the next 20% to select its starting weights. The new learner updates sequentially throughout, with no within-stream tuning of its design. Score only the last 20% using identical targets for every method. Each method may observe earlier test outcomes only after forecasting them.
- Compare the locked learner with the previous protected engine, frozen training fraction and the unselected prior. Score Brier, clipped natural log loss and mean squared distance to the true conditional probability. The last measure estimates avoidable Brier loss directly in these simulations. Report gains against both benchmarks and paired seed standard errors. Separate familiar and new worlds. Use the same seed grouping when averaging across worlds.
- The primary target is lower mean Brier than the previous engine by more than two paired standard errors on the 2,500-bit exam. Require lower mean log loss and conditional probability error as well. Check each of the three independent controls for excess Brier above 0.001 versus the fitted rate. Flag individual worlds where Brier is worse than the previous engine by more than 0.001. These are engineering checks, not formal significance claims. Keep the earlier engine available regardless of results.
- Investigate calibration on switch and irregular change separately. Report empirical bin frequencies and counts including sparse ranges. Assess the locked learner's calibration warnings at a combined 5% error budget over 16 worlds and both exam sizes. Report average squared conditional error on switching against the same previous engine on the same streams. A reduction in error does not certify calibration. The small exam is a stress test, not a second opportunity to pass the primary target.

Development uses seeds 100–119. Replaying a batch or repeating these examination seeds supplies no independent evidence. After any exam-informed change, reserve new seeds and version the design before evaluating again.

## Follow-up plan for abrupt reversals

The locked 2,500-bit exam exposed one regression versus the earlier engine. On abrupt reversal the new learner scored 0.1707092 versus 0.1676035. Leave the first exam and learner untouched. On new seeds 5000–5015, rerun all 16 worlds at length 2,500. Before scoring, give the two engines equal initial mass. Combine their next probabilities using the binary squared-loss Aggregating Algorithm from the [previous study](stress.md). Update weights only after that outcome arrives. No observation from the final period influences the initial mass.

Check the cumulative bound against **both** engines in every stream. With 500 scored observations it limits excess mean Brier to log(2)/1000, about 0.0006932. Check whether reversal improves versus the learner and report average changes versus both engines on all worlds. Also report conditional probability error, log loss and calibration warnings with a separate 5% budget over the 16 worlds. Retain the combination as an optional analysis. Do not silently replace either model or retrospectively change the first exam.

## Results of the locked exams

The validation set favored the original expert weights. Fitting the shared prior raised mean validation Brier by 0.0000452 (paired SE 0.0000149) and increased log loss. The locked learner therefore started with its original weights and learned online within every stream. The rejected prior scored slightly better in both exams, by 0.0000344 Brier in the primary exam and 0.0002774 in the short one. This reversal in ranking merits investigation on new streams. We kept the predeclared choice. The gains below come from the online model, with no demonstrated advantage from the practice procedure.

Python 3.12.14 evaluated 512 streams at each length. Lower scores are better. The reported gain subtracts the learner's Brier from the [previous protected engine](stress.md) on the same observations. SE uses the 32 independent seeds after averaging the worlds in each row.

| Exam | Forecasts | Previous Brier | Learner Brier | Gain ± SE |
| --- | ---: | ---: | ---: | ---: |
| 2,500 bits, all | 256,000 | 0.197153 | 0.185372 | 0.011780 ± 0.000189 |
| Practice types, new seeds | 128,000 | 0.183797 | 0.167569 | 0.016228 ± 0.000217 |
| Types excluded from practice | 128,000 | 0.210508 | 0.203176 | 0.007333 ± 0.000316 |
| 250 bits, all | 25,600 | 0.203188 | 0.186565 | 0.016623 ± 0.000705 |
| Practice types, new seeds | 12,800 | 0.191923 | 0.174299 | 0.017624 ± 0.000953 |
| Types excluded from practice | 12,800 | 0.214453 | 0.198831 | 0.015622 ± 0.001075 |

Mean primary log loss fell from 0.574012 to 0.548453. Mean squared distance from the true probabilities fell from 0.018048 to 0.006210. All three primary checks passed. None of the three independent controls exceeded the allowed Brier penalty on either exam. For biased and rare independent draws, the simple training rate still scored slightly better than the learner on the primary exam. The primary learner beat the previous engine in 15 of 16 worlds. Average gains do not imply that every trial improved.

The new learner handles lag and seasonality much better. It also reduced squared probability error on periodic switching from 0.039254 to 0.011400 and on irregular switching from 0.020127 to 0.000418. Among 3,881 switch forecasts in the 10–20% range, the learner averaged 19.64% and the observed frequency was 20.07%. It issued no predictions below 10% there. This is a new sample and cannot be compared directly to an old bin with different membership.

### Remaining weaknesses

| Exam and world | Forecast range | Cases | Forecast mean | Observed | True conditional mean |
| --- | --- | ---: | ---: | ---: | ---: |
| Primary, drift | 10–20% | 1,146 | 16.31% | 24.96% | 23.27% |
| Primary, hidden state | 70–80% | 1,672 | 73.02% | 67.11% | 66.85% |
| Primary, reversal | 60–70% | 522 | 65.79% | 78.16% | 74.37% |
| Short, recurrence | 40–50% | 167 | 44.85% | 25.75% | 25.75% |

These four ranges triggered [simultaneous warnings](diagnostics.md). Other ranges can still contain errors. In particular, the interaction world had the largest primary squared probability error, 0.033620. Good calibration after pooling unlike cases can conceal missed conditional structure.

The short exam has less history and fewer held-out cases. Its switch and reversal streams have identical dynamics with separate draws because both change at position 200. Only some worlds involve hidden states or recording errors. There is no missing-data model. The simulator families are known to the designers. These numbers cannot predict performance on a real event.

## Two-engine guard results

On 128,000 additional forecasts over 256 streams, the combination improved on the new learner in all 16 reversal trials. The mean paired gain in that world was 0.002728 ± 0.000187 Brier. The previous engine remained strongest there. The largest observed per-stream excess above the better of the two was 0.0006836, below the bound of 0.0006932. This limit applies to cumulative Brier loss over a fixed stream. It says nothing about the delay in detecting a change.

| Forecast | Reversal Brier | Overall Brier | Log loss | Squared probability error |
| --- | ---: | ---: | ---: | ---: |
| Previous engine | 0.167586 | 0.197395 | 0.574366 | 0.018304 |
| New learner | 0.170918 | 0.185539 | 0.548695 | 0.006254 |
| Equal-start combination | 0.168190 | 0.185722 | 0.549055 | 0.006437 |

The combination cost 0.000184 ± 0.000018 Brier on average versus the new learner. No combination bin triggered a calibration warning on this smaller sample. Keep the guard optional when a cumulative downside limit matters. The unguarded learner is the stronger average performer on this distribution of simulated problems.

The [score table](fundamentals.csv) records results by world for the three batches. The practice profile and both original exams reproduced exactly in separate processes. Independent numerical checks covered the three sets of forecasts and all guard streams. Replays are excluded from totals.
