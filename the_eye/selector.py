"""Conservative online method selection by binary Brier aggregation."""

from math import exp, fsum, log

PRIOR = {"base": .70, "challenger": .23, "cycle": .05, "transfer": .02}
STATIC = .75
SHARE = .02
BOUND = -log(STATIC * PRIOR["base"]) / 2


class Selector:
    """Combine four already-issued forecasts, then reveal one binary outcome.

    A static track retains the option of using one method throughout. A second
    track redistributes SHARE of its own mass according to PRIOR after each
    outcome to allow switching. The Brier aggregating algorithm guarantees
    cumulative loss at most L_base + BOUND from initialization, since staying
    on the static base path costs -log(STATIC * PRIOR['base']) / 2. This
    guarantee does not apply to arbitrary subintervals or to log loss.
    """

    def __init__(self):
        # Log weights prevent long runs from permanently eliminating a track.
        self._static = [log(STATIC * w) for w in PRIOR.values()]
        self._switch = [log((1 - STATIC) * w) for w in PRIOR.values()]
        self._pending = None
        self._n = 0

    def _posterior(self):
        return [exp(a) + exp(b) for a, b in zip(self._static, self._switch)]

    def predict(self, ps: dict[str, float]) -> float:
        if self._pending is not None:
            raise ValueError("update the pending forecast first")
        if not isinstance(ps, dict) or ps.keys() != PRIOR.keys():
            raise ValueError("expected base, challenger, cycle and transfer")
        values = tuple(ps[k] for k in PRIOR)
        if any(type(p) not in (int, float) or not 0 <= p <= 1 for p in values):
            raise ValueError("expected probabilities in [0,1]")
        mass = self._posterior()
        g0 = fsum(w * exp(-2 * p**2) for w, p in zip(mass, values))
        g1 = fsum(w * exp(-2 * (1-p)**2) for w, p in zip(mass, values))
        # The substitution lies in the convex hull. Clip only roundoff.
        p = min(max(values), max(min(values), .5 + log(g1/g0) / 4))
        self._pending = values, p
        return p

    def update(self, y: int) -> None:
        if self._pending is None or type(y) is not int or y not in (0, 1):
            raise ValueError("predict first, then supply one binary outcome")
        losses = [2 * (p-y)**2 for p in self._pending[0]]
        static = [a-v for a, v in zip(self._static, losses)]
        switch = [a-v for a, v in zip(self._switch, losses)]
        peak = max(switch)
        relative = [exp(a-peak) for a in switch]
        total = fsum(relative)
        switch = [peak + log((1-SHARE)*w + SHARE*total*q)
                  for w, q in zip(relative, PRIOR.values())]
        norm = log(fsum(exp(a) for a in static + switch))
        self._static = [a-norm for a in static]
        self._switch = [a-norm for a in switch]
        self._n += 1
        self._pending = None

    def explain(self) -> dict:
        """Return posterior mass and one convex representation of the forecast.

        The Brier substitution is nonlinear. For attribution only, shift the
        posterior mean toward the relevant extreme to match the issued value.
        Split that shift equally across ties. Between forecasts return the
        posterior alone, since the next inputs are still unknown.
        """
        mass = self._posterior()
        weights = mass
        p = None
        if self._pending is not None:
            values, p = self._pending
            mean = fsum(w * v for w, v in zip(mass, values))
            if p != mean:
                extreme = max(values) if p > mean else min(values)
                fraction = (p-mean) / (extreme-mean)
                part = fraction / values.count(extreme)
                weights = [(1-fraction)*w + (part if v == extreme else 0)
                           for w, v in zip(mass, values)]
        return dict(observations=self._n, probability=p, bound=BOUND,
                    posterior=dict(zip(PRIOR, mass)), weights=dict(zip(PRIOR, weights)))
