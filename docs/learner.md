# Online binary learner

The learner predicts a one at the next position. It sees earlier bits in order. It has no access to generator labels, true probabilities, stream length or reserved outcomes. Each sequence starts with a fresh instance. An optional positive weight per expert can carry prior information learned on separate data.

```python
from the_eye.learner import Learner

model = Learner()
for bit in "011010":
    issued = model.predict()
    model.update(int(bit))

# Forecast for position 6 and the three experts with highest current weights.
print(model.predict(), model.explain()["experts"][:3])
```

Repeated calls to `predict` and `explain` leave the state unchanged. Pass integer zero or one to `update` only after that outcome becomes available. The [registry](../the_eye/learner.py) fixes 55 experts, their starting masses and update rules. This setup uses bounded tables and retains the most recent 16 bits for context.

## Where evidence comes from

| Expert family | Count | Default mass for family | Evidence |
| --- | ---: | ---: | --- |
| Fair | 1 | 20% | Constant ½ |
| Rate | 1 | 20% | All observations |
| Context | 4 | 12% | Prior transitions after the same suffix of length 1–4 |
| Match | 24 | 12% | Agreement with lag 1–16 or eight predefined parity rules |
| Phase | 17 | 12% | Prior positions in the same phase of a candidate period from 2–16, 24 or 30 |
| Recent | 4 | 12% | Discounted rate or one-bit context with decay 0.90 or 0.98 |
| Latent rate | 4 | 12% | Changing probability of one or of repeating the previous bit |

Count-based rules add half an observation per outcome, giving (ones + ½)/(count + 1). The prior pulls small samples toward ½. A match rule first estimates how often a bit agrees with its proposed value. When the rule proposes zero, its chance of a one is the complement of the estimated agreement rate. A mask's least significant bit selects lag one. A rule missing a required lag forecasts ½ and skips that transition. Recent rules multiply previous counts by their decay before adding new evidence. Their counts measure discounted mass.

Each latent filter begins with equal weights over probabilities 1/16 through 15/16. Upon seeing the event, multiply each weight by the probability it assigned to that outcome and normalize. Before the next step, the **jump** filters redistribute 1% of the mass uniformly. The **reverse** filters move a fraction from each rate q to 1−q. That fraction is 1/16 for the marginal rate and 1/100 for the repetition rate. This allows rapid changes in direction while retaining evidence about how strong the relationship is. These are assumptions about possible changes. A shift that falls outside them may go undetected.

## How experts compete

1. Issue the weighted mean of all expert probabilities.
2. When the bit arrives, multiply each weight by its expert's probability of that outcome and normalize. These likelihoods use forecasts issued before seeing the bit.
3. Redistribute 1/2,000 of the weight according to the initial masses. A previously unsuccessful model therefore has a route to recovery.
4. Update every expert with the observed bit and prepare the next prediction.

This is a fixed-share mixture under log loss. Its likelihood for any realized sequence of length n ≥ 1 is at least the contribution of the path that stays with a single expert i throughout. Thus in exact arithmetic the mixture's cumulative log loss in nats exceeds that expert's by at most −log(initial mass of i) − (n−1) log(1−1/2,000). This applies to the whole sequence from initialization. For an evaluation suffix the bound uses the weights at its start. It gives no corresponding guarantee of empirical calibration, detection delay or Brier improvement.

## Interpreting explanations

`explain()` reports the number of observations and the next probability. Each expert's contribution equals its weight times its probability. Contributions sum to the forecast. Count-based support describes the relevant past cases, with matches expressed in terms of the next bit. Latent filters expose their predictive distribution over the grid, using agreement rates for the match variants. Weights reflect relative predictive performance within this family. They do not measure the probability that a relationship is causal, or that a rule will remain valid. Forecast uncertainty and calibration require separate checks on unseen outcomes.
