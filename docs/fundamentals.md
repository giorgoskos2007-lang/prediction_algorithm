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
