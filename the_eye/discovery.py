"""Blind search for binary events with an exact fair-noise holdout test."""

from collections import Counter
from itertools import combinations
from math import comb
from random import Random

from . import training

SCENARIOS = ("repeat", "xor", "delay", "noise-a", "noise-b", "noise-c")
LAGS = tuple((i,) for i in range(1, 9)) + tuple(combinations(range(1, 9), 2))
ALPHA = 0.05
WARMUP = 8


def simulate(source: str, size: int, seed: int) -> str:
    if source not in SCENARIOS:
        raise ValueError("unknown source")
    rng = Random(f"discovery-v1/{source}/{seed}")
    values = []
    for i in range(size):
        if i < WARMUP or source.startswith("noise"):
            bit = rng.randrange(2)
        else:
            if source == "repeat":
                expected = values[-1]
            elif source == "xor":
                expected = values[-1] ^ values[-2]
            else:
                expected = values[-7]
            bit = expected ^ int(rng.random() >= 0.7)
        values.append(bit)
    return "".join(map(str, values))


def rule(values, i, lags):
    return values[i-lags[0]] if len(lags) == 1 else values[i-lags[0]] ^ values[i-lags[1]]


def propose(development: str, cutoff: int) -> dict:
    """Only receives the prefix. All proposals use the same positions."""
    values = list(map(int, development))
    candidates = []
    for lags in LAGS:
        hits = sum(rule(values, i, lags) == values[i] for i in range(WARMUP, cutoff))
        rate = hits / (cutoff - WARMUP)
        forecasts = [rate if rule(values, i, lags) else 1-rate
                     for i in range(cutoff, len(values))]
        candidates.append(dict(lags=list(lags), rate=rate,
                               validation=training.brier(forecasts, development[cutoff:])))
    winner = min(candidates, key=lambda c: c["validation"])
    return dict(candidates=candidates, selected="^".join(map(str, winner["lags"])),
                lags=winner["lags"], rate=winner["rate"])


def fair_tail(hits: int, n: int) -> float:
    """Exact two-sided binomial tail under fair independent conditional draws."""
    edge = min(hits, n-hits)
    term = comb(n, edge)
    total = term
    for i in range(edge, 0, -1):
        term = term*i // (n-i+1)
        total += term
    return min(1., (2 * total) / (1 << n))


def score(bits: str, decision: dict) -> dict:
    start = len(bits)*4//5
    values = list(map(int, bits))
    predicted = [rule(values, i, decision["lags"]) for i in range(start, len(values))]
    hits = sum(x == y for x, y in zip(predicted, values[start:], strict=True))
    rate = decision["rate"]
    forecasts = [rate if x else 1-rate for x in predicted]
    loss = training.brier(forecasts, bits[start:])
    p = fair_tail(hits, len(forecasts))
    return dict(**decision, observations=bits, train_end=len(bits)*3//5, test_start=start,
                forecasts=forecasts, brier=loss, hits=hits, p_value=p,
                confirmed=p <= ALPHA / len(SCENARIOS) and loss < 0.25)


def experiment(plan: training.Plan, progress=None) -> list:
    trials = []
    total = len(SCENARIOS) * plan.seeds
    for seed in range(plan.first_seed, plan.first_seed + plan.seeds):
        # Freeze the entire shortlist for this family before reading test data.
        series = [simulate(source, plan.size, seed) for source in SCENARIOS]
        choices = []
        for bits in series:
            if progress:
                progress(len(trials)+len(choices), total)
            choices.append(propose(bits[:plan.size*4//5], plan.size*3//5))
        for source, bits, decision in zip(SCENARIOS, series, choices, strict=True):
            trials.append(dict(scenario=source, seed=seed, **score(bits, decision)))
    if progress:
        progress(total, total)
    return trials


def summarize(trials: list) -> dict:
    stats = training.summarize(trials)
    confirmed = [t for t in trials if t["confirmed"]]
    stats.update(confirmed=len(confirmed), confirmations=dict(Counter(t["selected"] for t in confirmed)))
    return stats
