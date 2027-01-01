"""One-step binary probability forecasts from observed bits alone."""

from math import fsum, isfinite

# No scenario labels or sequence lengths enter the learner. The registry also
# supplies the saved experiment specification. Keep all values JSON-compatible.
SHARE = 1 / 2000
PRIOR = 0.5
GRID = [i / 16 for i in range(1, 16)]


def _registry():
    experts = []

    def add(name, mass, **details):
        experts.append(dict(name=name, mass=mass, **details))

    add("fair", 0.20, kind="fixed", probability=0.5)
    add("rate", 0.20, kind="context", depth=0)
    for depth in range(1, 5):
        add(f"context-{depth}", 0.03, kind="context", depth=depth)
    # Agreement with a past bit or parity of several past bits. Under
    # exchange of the rule's two labels this swaps success and failure.
    masks = [1 << i for i in range(16)] + [3, 5, 6, 7, 9, 10, 12, 15]
    for mask in masks:
        lags = [i+1 for i in range(mask.bit_length()) if (mask >> i) & 1]
        name = "match-" + "^".join(map(str, lags))
        add(name, 0.12 / len(masks), kind="match", mask=mask)
    periods = [*range(2, 17), 24, 30]
    for period in periods:
        add(f"phase-{period}", 0.12 / len(periods), kind="phase", period=period)
    for decay in (0.90, 0.98):
        for depth in (0, 1):
            add(f"recent-{depth}-{decay}", 0.03, kind="context", depth=depth, decay=decay)
    add("jump", 0.03, kind="filter", transition="reset", hazard=0.01)
    add("jump-match", 0.03, kind="filter", transition="reset", hazard=0.01, match=True)
    add("reverse", 0.03, kind="filter", transition="reflect", hazard=0.0625)
    add("reverse-match", 0.03, kind="filter", transition="reflect", hazard=0.01, match=True)
    return experts


SPECS = {
    "experts": _registry(),
    "aggregation": "predictive likelihood then fixed share back to initial masses",
    "share": SHARE,
    "prior": "default masses or normalized supplied weights for initialization and reset",
    "symmetric_pseudocount_per_outcome": PRIOR,
    "latent_rates": GRID,
    "initial_latent_distribution": "uniform",
    "startup": "predict half until context available, skip incomplete contexts",
    "recent": "discount previous counts every step before adding new observation",
}


class _Counts:
    """The key for the upcoming target is prepared after each observation."""

    def __init__(self, spec):
        self.depth = spec.get("depth", 0)
        self.mask = spec.get("mask", 0)
        self.period = spec.get("period", 0)
        self.decay = spec.get("decay", 1.0)
        self.counts = [[0., 0.] for _ in range(self.period or 1 << self.depth)]
        self.key = None if self.depth or self.mask else 0
        self.flip = False
        self.p = 0.5

    def observe(self, y, n, history):
        if self.decay != 1.0:
            for pair in self.counts:
                pair[0] *= self.decay
                pair[1] *= self.decay
        if self.key is not None:
            self.counts[self.key][y ^ self.flip] += 1
        if self.mask:
            if n < self.mask.bit_length():
                return
            self.key = 0
            self.flip = (history & self.mask).bit_count() % 2 == 0
        elif self.period:
            self.key = n % self.period
        else:
            if n < self.depth:
                return
            self.key = history & ((1 << self.depth) - 1)
        pair = self.counts[self.key]
        self.p = (pair[1 ^ self.flip] + PRIOR) / (pair[0] + pair[1] + 2 * PRIOR)

    def support(self):
        if self.key is None:
            return dict(count=0, ready=False)
        pair = self.counts[self.key]
        return dict(count=sum(pair), ready=True, ones=pair[1 ^ self.flip])


class _Filter:
    """Bayesian filtering over a finite grid of possible Bernoulli rates."""

    def __init__(self, spec):
        self.match = spec.get("match", False)
        self.reflect = spec["transition"] == "reflect"
        self.hazard = spec["hazard"]
        self.dist = [1 / len(GRID)] * len(GRID)
        self.p = 0.5

    def observe(self, y, n, history):
        if self.match:
            if n == 1:
                return
            event = y == ((history >> 1) & 1)
        else:
            event = y
        likelihoods = GRID if event else reversed(GRID)
        post = [w * q for w, q in zip(self.dist, likelihoods)]
        total = sum(post)
        stay = (1 - self.hazard) / total
        if self.reflect:
            switch = self.hazard / total
            self.dist = [stay * w + switch * v for w, v in zip(post, reversed(post))]
        else:
            reset = self.hazard / len(GRID)
            self.dist = [stay * w + reset for w in post]
        rate = sum(q * w for q, w in zip(GRID, self.dist))
        self.p = 1 - rate if self.match and not y else rate

    def support(self):
        return dict(rate_distribution=self.dist.copy())


class _Fixed:
    def __init__(self, spec):
        self.p = spec["probability"]

    def observe(self, y, n, history):
        pass

    def support(self):
        return {}


def _prior(prior):
    default = {s["name"]: s["mass"] for s in SPECS["experts"]}
    if prior is None:
        return list(default.values())
    if not isinstance(prior, dict) or prior.keys() != default.keys():
        raise ValueError("supply exactly one weight per registered expert")
    values = [prior[name] for name in default]
    if any(type(w) not in (int, float) or not w > 0 for w in values):
        raise ValueError("weights must be positive finite numbers")
    try:
        total = fsum(values)
    except OverflowError as exc:
        raise ValueError("weights sum outside numeric range") from exc
    if not isfinite(total):
        raise ValueError("weights must be finite")
    weights = [w / total for w in values]
    if any(w * SHARE == 0 for w in weights):
        raise ValueError("weights too small to represent the reset distribution")
    return weights


class Learner:
    """A fresh learner per series. Read predict() before update(outcome)."""

    def __init__(self, prior: dict | None = None):
        self.n = 0
        self.history = 0
        self.mask = (1 << max(s.get("mask", 0).bit_length() for s in SPECS["experts"])) - 1
        constructors = {"fixed": _Fixed, "filter": _Filter}
        self.experts = [constructors.get(s["kind"], _Counts)(s) for s in SPECS["experts"]]
        self.prior = _prior(prior)
        self.reset = [SHARE * w for w in self.prior]
        self.weights = self.prior.copy()
        self.probability = 0.5

    def predict(self) -> float:
        return self.probability

    def update(self, y: int) -> None:
        if type(y) is not int or y not in (0, 1):
            raise ValueError("outcome must be the integer 0 or 1")
        self.n += 1
        self.history = ((self.history << 1) | y) & self.mask
        # Score the predictions made *before* this outcome, then train all
        # experts, even those that currently have little influence.
        post = [w * (e.p if y else 1 - e.p) for w, e in zip(self.weights, self.experts)]
        factor = (1 - SHARE) / fsum(post)
        self.weights = [w * factor + reset for w, reset in zip(post, self.reset)]
        for expert in self.experts:
            expert.observe(y, self.n, self.history)
        self.probability = fsum(w * e.p for w, e in zip(self.weights, self.experts))

    def explain(self) -> dict:
        experts = [dict(name=s["name"], weight=w, probability=e.p,
                        contribution=w * e.p, **e.support())
                   for s, w, e in zip(SPECS["experts"], self.weights, self.experts, strict=True)]
        return dict(probability=self.probability, observations=self.n,
                    experts=sorted(experts, key=lambda x: -x["weight"]))
