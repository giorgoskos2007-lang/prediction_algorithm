"""One-step forecasts for binary observations in chronological order."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import fsum
from random import Random
from statistics import mean, stdev

SCENARIOS = ("repeat", "noise")
BASELINE = 0.5


@dataclass(frozen=True)
class Plan:
    size: int = 10000
    seeds: int = 20
    first_seed: int = 0

    def __post_init__(self):
        if self.size < 100 or self.size % 5:
            raise ValueError("size must be a multiple of five and at least 100")
        if self.seeds < 2 or self.first_seed < 0:
            raise ValueError("use at least two seeds and a nonnegative first seed")


def simulate(scenario: str, size: int, seed: int) -> str:
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario")
    rng = Random(f"binary-v1/{scenario}/{seed}")
    bit = rng.randrange(2)
    values = [str(bit)]
    for _ in range(1, size):
        if scenario == "noise":
            bit = rng.randrange(2)
        elif rng.random() >= 0.8:
            bit = 1 - bit
        values.append(str(bit))
    return "".join(values)


def fit(train: str, depth: int) -> dict[str, float]:
    """Estimate P(next = 1 | context) using training transitions only."""
    totals = Counter()
    ones = Counter()
    for i in range(depth, len(train)):
        context = train[i-depth:i]
        totals[context] += 1
        ones[context] += int(train[i])
    return {key: ones[key] / count for key, count in totals.items()}


def forecast(bits: str, start: int, depth: int, table: dict) -> list[float]:
    # Earlier outcomes become visible one step at a time. Parameters stay fixed.
    return [table.get(bits[i-depth:i], BASELINE) for i in range(start, len(bits))]


def brier(probabilities: list[float], outcomes: str) -> float:
    if not outcomes:
        raise ValueError("empty evaluation")
    pairs = zip(probabilities, outcomes, strict=True)
    return fsum((p - int(y)) ** 2 for p, y in pairs) / len(outcomes)


def select(development: str, cutoff: int) -> tuple[list[dict], int]:
    candidates = []
    for depth in (0, 1, 2):
        table = fit(development[:cutoff], depth) if depth else {}
        predictions = forecast(development, cutoff, depth, table)
        loss = brier(predictions, development[cutoff:])
        candidates.append(dict(depth=depth, table=table, validation=loss))
    winner = min(candidates, key=lambda c: (c["validation"], c["depth"]))
    return candidates, winner["depth"]


def evaluate(bits: str) -> dict:
    if len(bits) < 100 or len(bits) % 5 or set(bits) - {"0", "1"}:
        raise ValueError("expected at least 100 binary observations in five equal blocks")
    train_end, test_start = 3 * len(bits) // 5, 4 * len(bits) // 5
    candidates, depth = select(bits[:test_start], train_end)
    predictions = forecast(bits, test_start, depth, candidates[depth]["table"])
    return dict(train_end=train_end, test_start=test_start, observations=bits,
                candidates=candidates, selected=depth, forecasts=predictions,
                brier=brier(predictions, bits[test_start:]))


def experiment(plan: Plan) -> list[dict]:
    return [
        dict(scenario=scenario, seed=seed, **evaluate(simulate(scenario, plan.size, seed)))
        for scenario in SCENARIOS
        for seed in range(plan.first_seed, plan.first_seed + plan.seeds)
    ]


def summarize(trials: list[dict]) -> dict:
    """Aggregate equal-sized trials. Use across-seed variation for uncertainty."""
    scores = []
    bins = defaultdict(list)
    for trial in trials:
        targets = trial["observations"][trial["test_start"]:]
        probabilities = trial["forecasts"]
        loss = brier(probabilities, targets)
        if loss != trial["brier"]:
            raise ValueError("stored score does not match saved forecasts")
        scores.append(loss)
        for p, y in zip(probabilities, targets, strict=True):
            bins[min(9, int(p * 10))].append((p, int(y)))
    calibration = []
    for index, pairs in sorted(bins.items()):
        predicted, actual = zip(*pairs)
        calibration.append(dict(lower=index / 10, count=len(pairs),
                                predicted=mean(predicted), observed=mean(actual)))
    return dict(brier=mean(scores), baseline=BASELINE ** 2,
                standard_error=stdev(scores) / len(scores) ** 0.5,
                winners=dict(Counter(t["selected"] for t in trials)),
                calibration=calibration)
