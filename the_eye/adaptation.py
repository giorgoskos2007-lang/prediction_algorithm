"""Online challengers. Inputs are observed bits only, never simulator metadata."""

from itertools import combinations
from math import fsum

from .learner import Learner, SPECS


def signature(bits):
    """Short-series features for retrieving prior trials."""
    return [sum(bits) / len(bits)] + [
        sum(a == b for a, b in zip(bits, bits[k:])) / (len(bits) - k)
        for k in (1, 2, 5, 7)
    ]


def retrieve(prefix, bank, cutoff):
    """Practice time precedes target time on a discrete experiment clock."""
    features = signature(prefix)
    eligible = [row for row in bank if row["available"] < cutoff]

    def distance(row):
        return fsum((x-y)**2 for x, y in zip(features, row["features"], strict=True))

    nearest = sorted(eligible, key=distance)[:3]
    if not nearest:
        return None, []
    prior = {spec["name"]: (spec["mass"] + fsum(row["weights"][i] for row in nearest)
                            / len(nearest)) / 2
             for i, spec in enumerate(SPECS["experts"])}
    return prior, [row["id"] for row in nearest]


class Regime:
    """Bayesian two-state filter with symmetric switching, optionally on repeats."""

    def __init__(self, low, high, hazard, match=False):
        self.low, self.high, self.hazard = low, high, hazard
        self.match = match
        self.mass = 0.5
        self.last = None

    def predict(self):
        p = self.low + (self.high - self.low) * self.mass
        if not self.match:
            return p
        if self.last is None:
            return 0.5
        return p if self.last else 1 - p

    def update(self, bit):
        if not self.match or self.last is not None:
            event = bit == self.last if self.match else bit
            a = self.mass * (self.high if event else 1 - self.high)
            b = (1 - self.mass) * (self.low if event else 1 - self.low)
            self.mass = self.hazard + (1 - 2*self.hazard) * a / (a + b)
        self.last = bit


GROUPS = ("regime", "trend", "context", "confidence")


def proposals():
    """Enumerate nonempty subsets of approved operations, then stop."""
    return [choice for n in range(1, len(GROUPS)+1) for choice in combinations(GROUPS, n)]


APPROVED = frozenset(proposals())


class Challenger:
    def __init__(self):
        self.filters = [Regime(.2, .8, h, True) for h in (.001, .01, .05)]
        self.filters += [Regime(lo, hi, .04) for lo, hi in ((.1, .7), (.3, .9), (.2, .8))]
        self.fast = self.slow = .5
        self.counts = [[1, 1] for _ in range(32)]
        self.key = self.n = 0
        self.weights = {}

    def predict(self, base):
        trend = min(.98, max(.02, 1.5*self.fast - .5*self.slow))
        pair = self.counts[self.key]
        groups = dict(regime=[r.predict() for r in self.filters],
                      trend=[self.fast, trend],
                      context=[pair[1]/sum(pair) if self.n >= 5 else .5],
                      confidence=[.5, .8*base + .1, base**2/(base**2 + (1-base)**2)])
        return {"base": base, **{(name, i): p for name, ps in groups.items()
                                 for i, p in enumerate(ps)}}

    def mix(self, forecasts, choice):
        if not choice or choice not in APPROVED:
            raise ValueError("unapproved operation set")
        if choice not in self.weights:
            self.weights[choice] = {"base": .5}
            for name in choice:
                keys = [k for k in forecasts if k[0] == name]
                self.weights[choice].update({k: .5/len(choice)/len(keys) for k in keys})
        return fsum(w * forecasts[k] for k, w in self.weights[choice].items())

    def update(self, bit, forecasts):
        for weights in self.weights.values():
            post = {k: w * (forecasts[k] if bit else 1-forecasts[k])
                    for k, w in weights.items()}
            scale = .999 / fsum(post.values())
            for k, value in post.items():
                weights[k] = scale*value + .001/len(post)
        for model in self.filters:
            model.update(bit)
        self.fast += .06*(bit-self.fast)
        self.slow += .02*(bit-self.slow)
        if self.n >= 5:
            self.counts[self.key][bit] += 1
        self.key = (2*self.key + bit) % 32
        self.n += 1


def forecast(bits, choices, bank, cutoff=1):
    """Yield before updating. At 40% retrieve, at 80% freeze the transfer gate."""
    base, challenger = Learner(), Challenger()
    start, boundary = 2*len(bits)//5, 4*len(bits)//5
    gain = 0.
    sources = []
    for t, bit in enumerate(bits):
        if t == start:
            prior, sources = retrieve([y for y in bits[:t] if y is not None], bank, cutoff)
            transfer = Learner(prior)
            for y in bits[:t]:
                if y is not None:
                    transfer.update(y)
        p = base.predict()
        predictions = challenger.predict(p)
        row = {"+".join(c): challenger.mix(predictions, c) for c in choices}
        if t >= start:
            q = transfer.predict()
            if t == boundary:
                accept = bool(sources) and gain > 0
            if t >= boundary:
                yield t, dict(row, base=p, transfer=q, gated=q if accept else p), sources, accept
            if bit is not None:
                if t < boundary:
                    gain += (p-bit)**2 - (q-bit)**2
                transfer.update(bit)
        if bit is not None:
            challenger.update(bit, predictions)
            base.update(bit)
