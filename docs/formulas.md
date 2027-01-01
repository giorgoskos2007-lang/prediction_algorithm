# Bounded formula search

Call `the_eye.formulas.fit(bits)` with 64–4096 observed binary outcomes in time order, excluding all reserved outcomes. Lags count observed events, so the caller must record any omitted dates. Each prediction estimates the probability of one at the next observed event. The routine uses no random numbers, network, active learner or external scorer.

For n supplied bits, positions 0–15 initialize lag history. The search fits on indices 16 through floor(3n/4) − 1 and validates on the rest of the prefix. Each Boolean expression partitions the observations into two groups. Given s ones among m training outcomes in the current group, predict (s + 1)/(m + 2). The constant rate uses just one group. Validation freezes counts and uses earlier observations for context.

1. Evaluate the constant, all 16 individual lags and all 120 pairs of lags joined by XOR. Rank pairs on training Brier score. Retain the best two, then fill four distinct parent slots in order of summed single-lag training scores. Training ties preserve enumeration order.
2. Extend each parent pair (a, b) with every distinct lag c from 1 to 16. Test majority and odd parity of all three, and a switch that uses a if c is one and b otherwise. Deduplicate symmetric expressions. Stop after these mutations. The upper limit is 137 + 4 × 14 × 3 = 305 distinct candidates. Reject malformed expressions and abort if the budget would be exceeded.
3. Keep the eight best nonconstant expressions on training data plus the compulsory constant. Select the lowest validation Brier score among these nine, breaking ties by fewer lags and then lexical order. The returned audit records every distinct expression, training and validation scores, parents, finalists and stopping condition.
4. Refit the selected expression on the full supplied prefix. Issue `model.predict()` before calling `model.update(bit)` once per observed outcome. The expression remains fixed while its counts adapt.

Validation scores are selection evidence. Evaluate the entire procedure against the benchmark on fresh reserved observations. The finite grammar misses many possible interactions and can select chance patterns on noise. Run `python3 -m unittest discover -s tests -p test_formulas.py` for arithmetic, cutoff, online update and budget checks.
