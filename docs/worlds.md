# Fundamentals simulation design

Each task asks for the probability that the next recorded bit is one. At position *t*, a learner sees the bits at indices 0 through *t*−1. Every stream uses a separate Python `Random` instance seeded with `worlds-v1/{scenario}/{seed}`. The [generator](../the_eye/worlds.py) draws one uniform variate per observation. There are no missing outcomes or dropped cases. The corruption task scores the bit as recorded.

For auditing, the simulator also returns the conditional probability of a one at each position. This reference knows the process and its schedule. The learner receives neither the reference probabilities nor the scenario. The reference averages over any hidden state still uncertain given the recorded past.

| Scenario | Process |
| --- | --- |
| `noise` | Independent draws, 50% ones |
| `biased` | Independent draws, 73% ones |
| `rare` | Independent draws, 1% ones |
| `repeat` | Repeat the preceding bit with probability 0.80 |
| `xor` | Match the exclusive OR of the last two bits with probability 0.80 |
| `delay` | Match the bit seven positions back with probability 0.72 |
| `seasonal` | Repeat the sequence of probabilities 0.12, 0.27, 0.52, 0.75, 0.84, 0.65, 0.35 starting at index zero |
| `weak` | Repeat the preceding bit with probability 0.54 |
| `switch` | Alternate between repeat probabilities of 0.80 and 0.20 every 200 positions, starting at index zero |
| `irregular` | A hidden state gives repeat probability 0.80 or 0.20. It switches after each position with probability 0.01 |
| `drift` | Rise linearly from 0.15 probability of a one at index zero to 0.85 at index 200, then fall linearly to 0.15 at index 400. Repeat every 400 steps |
| `return` | Cycle through four 96-position blocks with repeat probabilities 0.80, 0.50, 0.20 and 0.50 |
| `hidden` | A hidden state gives probability 0.10 or 0.70 of a one. It switches after each position with probability 0.04 |
| `corrupted` | Start with two independent fair clean bits. Match the XOR of the last two clean bits with probability 0.90. Independently flip each recorded bit with probability 0.10, including the first two |
| `interaction` | If the bit two positions back is one, copy lag one. Otherwise copy lag five. The copy is correct with probability 0.80 |
| `reversal` | Repeat with probability 0.80 until position ⌊4 × length / 5⌋, then repeat with probability 0.20 |

Rules that require unavailable lags start with independent fair bits until the longest required lag is available. The switch, repeat, XOR, reversal and two common independent controls revisit the [stress suite](stress.md) with separate random streams. Only reversal depends on the requested total sequence length. Short streams may contain no regime change in the switch task.

## Checking the reference

In the two-state tasks each state initially has weight ½. Use the weighted average of the two event probabilities to sample the next bit. After seeing the bit, apply Bayes' rule to update both weights. Transfer the specified fraction of each state's weight to the other state before predicting again. In the irregular task the first draw is fair under either state.

The corrupted task tracks a probability for each possible pair of clean bits. Predict the next clean bit by the noisy XOR rule, advance the pair, then average the recording probability over the resulting four states. Update by the likelihood of each observed bit. A uniform pair before the first measurement gives a fair initial bit and, by XOR symmetry, a second independent fair bit. The [tests](../tests/test_worlds.py) independently enumerate latent paths for short sequences to check these filters.

For a forecast *q* and reference *p*, conditional expected Brier loss equals *p*(1−*p*) + (*q*−*p*)². The second term measures excess expected loss above the best informed forecast using the same observations. It can expose errors even in short rare-event trials without any observed ones. The actual Brier score fluctuates around its expectation. These simulations do not establish real-world calibration.
