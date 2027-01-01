"""Held-out diagnostics for binary forecasts. Never used to fit a model."""

from bisect import bisect_right
from math import fsum, isfinite, log, log1p, sqrt
from statistics import mean, stdev

EDGES = tuple(i / 10 for i in range(1, 10))
EPSILON = 1e-12
RHO = 8.0  # Fixed precision of the normal mixture in the confidence sequence.


def _validate(probabilities, outcomes, oracle):
    if not isinstance(outcomes, str) or not outcomes or set(outcomes) - {"0", "1"}:
        raise ValueError("expected a nonempty binary outcome string")
    for series in (probabilities, oracle):
        if len(series) != len(outcomes):
            raise ValueError("one forecast and one conditional probability per outcome required")
        if any(type(p) not in (int, float) or not 0 <= p <= 1 for p in series):
            raise ValueError("expected finite probabilities in [0, 1]")


def score(probabilities: list[float], outcomes: str, oracle: list[float]) -> dict:
    """Compare issued forecasts to realized bits and simulator conditionals."""
    _validate(probabilities, outcomes, oracle)
    n = len(outcomes)
    actual = [int(y) for y in outcomes]
    assigned = (p if y else 1 - p for p, y in zip(probabilities, actual))
    return dict(
        brier=fsum((p - y) ** 2 for p, y in zip(probabilities, actual)) / n,
        log_loss=-fsum(log(max(EPSILON, min(1 - EPSILON, p))) for p in assigned) / n,
        oracle_mse=fsum((p - q) ** 2 for p, q in zip(probabilities, oracle)) / n,
        bias=fsum(p - y for p, y in zip(probabilities, actual)) / n,
        oracle_bias=fsum(p - q for p, q in zip(probabilities, oracle)) / n,
    )


def _radius(count: int, alpha: float) -> float:
    # Each selected bit adds 1/4 to the Hoeffding variance proxy. Invert
    # the normal-mixture supermartingale at 10/alpha for simultaneous bins.
    v = count / 4
    threshold = 2 * (log(10) - log(alpha)) + log1p(v / RHO)
    return sqrt((RHO + v) * threshold) / count


def calibration(probabilities: list[float], outcomes: str, oracle: list[float],
                *, alpha: float = 0.05) -> list[dict]:
    """Time-uniform bands for mean true probabilities in predictable bins."""
    _validate(probabilities, outcomes, oracle)
    if type(alpha) not in (int, float) or not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between zero and one")
    bins = [[] for _ in range(10)]
    for p, y, q in zip(probabilities, outcomes, oracle):
        bins[bisect_right(EDGES, p)].append((p, int(y), q))
    rows = []
    for i, group in enumerate(bins):
        if not group:
            continue
        n = len(group)
        predictions, bits, conditionals = zip(*group)
        predicted, observed = fsum(predictions) / n, sum(bits) / n
        radius = _radius(n, alpha)
        low, high = max(0.0, observed - radius), min(1.0, observed + radius)
        rows.append(dict(lower=i / 10, count=n, predicted=predicted, observed=observed,
                         oracle=fsum(conditionals) / n, sparse=n < 100, low=low, high=high,
                         flagged=not low <= predicted <= high))
    return rows


def paired(differences: list[float]) -> dict:
    """Summarize paired gains, one per independent seed. Positive means better."""
    n = len(differences)
    if n < 2 or any(type(d) not in (int, float) or not isfinite(d) for d in differences):
        raise ValueError("expected finite differences from at least two independent seeds")
    return dict(count=n, mean=mean(differences), se=stdev(differences) / sqrt(n),
                wins=sum(d > 0 for d in differences), losses=sum(d < 0 for d in differences),
                ties=sum(d == 0 for d in differences))
