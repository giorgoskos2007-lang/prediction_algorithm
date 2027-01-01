"""Chronological stress tests. All adaptive forecasts precede their updates."""

from collections import Counter
from math import fsum
from random import Random
from statistics import mean, stdev

from . import training

SCENARIOS = ("repeat", "xor", "switch", "reversal", "biased", "noise")
STATIC = ("rate", "fair", "one", "two")
MODELS = (*STATIC, "recent", "blend")
RULE = ("minimum validation Brier in listed order, fall back to training rate "
        "unless gain exceeds two standard errors across 20 validation blocks")
SHARE = 0.005
DECAY = 0.97


def simulate(scenario: str, size: int, seed: int) -> str:
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario")
    rng = Random(f"stress-v1/{scenario}/{seed}")
    values = []
    for i in range(size):
        if scenario == "biased":
            p = 0.73
        elif scenario == "noise" or i == 0 or (scenario == "xor" and i == 1):
            p = 0.5
        else:
            likely = values[-1]
            if scenario == "xor":
                likely ^= values[-2]
            elif scenario == "switch" and (i // 200) % 2:
                likely ^= 1
            elif scenario == "reversal" and i >= 4 * size // 5:
                likely ^= 1
            p = 0.8 if likely else 0.2
        values.append(int(rng.random() < p))
    return "".join(map(str, values))


def streams(bits: str, start: int, tables: dict) -> dict[str, list[float]]:
    """Run on a prefix. A new blend starts at the validation boundary."""
    predictions = {name: [] for name in MODELS}
    # Each context has exponentially decayed zero and one counts.
    counts = {"0": [0., 0.], "1": [0., 0.]}
    # Include the reversed one-bit expert to handle an abrupt sign change.
    n = len(MODELS)  # all non-blend models plus reversed one-bit
    weights = [1 / n] * n
    for i in range(1, len(bits)):
        context = bits[i-1]
        if i >= start:
            zeros, ones = counts[context]
            one = tables["one"].get(context, 0.5)
            experts = (tables["rate"], 0.5, one, tables["two"].get(bits[i-2:i], 0.5),
                       (ones + 0.5) / (zeros + ones + 1), 1 - one)
            blend = fsum(w * p for w, p in zip(weights, experts))
            for name, p in zip(MODELS, (*experts[:-1], blend), strict=True):
                predictions[name].append(p)

        outcome = int(bits[i])
        if i >= start:
            likelihoods = [w * (p if outcome else 1 - p) for w, p in zip(weights, experts)]
            total = fsum(likelihoods)
            weights = [(1 - SHARE) * v / total + SHARE / n for v in likelihoods]
        for pair in counts.values():
            pair[0] *= DECAY
            pair[1] *= DECAY
        counts[context][outcome] += 1
    return predictions


def validate(development: str, cutoff: int) -> dict:
    train, outcomes = development[:cutoff], development[cutoff:]
    tables = dict(rate=train.count("1") / len(train),
                  one=training.fit(train, 1), two=training.fit(train, 2))
    predictions = streams(development, cutoff, tables)
    scores = {k: training.brier(p, outcomes) for k, p in predictions.items()}
    raw = min(MODELS, key=scores.get)
    # A conservative heuristic, not a significance test after model search.
    gains = [(tables["rate"] - int(y)) ** 2 - (p - int(y)) ** 2
             for y, p in zip(outcomes, predictions[raw], strict=True)]
    edges = [i * len(gains) // 20 for i in range(21)]
    blocks = [mean(gains[a:b]) for a, b in zip(edges, edges[1:])]
    threshold = 2 * stdev(blocks) / len(blocks) ** 0.5
    selected = raw if scores["rate"] - scores[raw] > threshold else "rate"
    return dict(tables=tables, validation=scores, threshold=threshold, raw=raw,
                static=min(STATIC, key=scores.get), selected=selected)


def evaluate(bits: str) -> dict:
    if len(bits) < 100 or len(bits) % 5 or set(bits) - {"0", "1"}:
        raise ValueError("expected at least 100 binary observations in five equal blocks")
    train_end, test_start = 3 * len(bits) // 5, 4 * len(bits) // 5
    decision = validate(bits[:test_start], train_end)
    # Recreate validation state before scoring. The winning rule never changes.
    predictions = streams(bits, train_end, decision["tables"])
    forecasts = {k: p[test_start-train_end:] for k, p in predictions.items()}
    scores = {k: training.brier(p, bits[test_start:]) for k, p in forecasts.items()}
    selected = decision["selected"]
    return dict(train_end=train_end, test_start=test_start, observations=bits, **decision,
                forecasts=forecasts[selected], brier=scores[selected], scores=scores)


def experiment(plan: training.Plan, scenarios=SCENARIOS, progress=None) -> list[dict]:
    trials = []
    for scenario in scenarios:
        for seed in range(plan.first_seed, plan.first_seed + plan.seeds):
            if progress:
                progress(len(trials), len(scenarios) * plan.seeds)
            trials.append(dict(scenario=scenario, seed=seed,
                               **evaluate(simulate(scenario, plan.size, seed))))
    if progress:
        progress(len(trials), len(trials))
    return trials


def summarize(trials: list[dict]) -> dict:
    stats = training.summarize(trials)
    gains = []
    for trial in trials:
        targets = trial["observations"][trial["test_start"]:]
        rate = trial["tables"]["rate"]
        baseline = training.brier([rate] * len(targets), targets)
        scores = trial["scores"]
        if baseline != scores["rate"] or scores[trial["selected"]] != trial["brier"]:
            raise ValueError("inconsistent benchmark or selected score")
        gains.append(baseline - trial["brier"])
    stats.update(
        baseline=mean(t["scores"]["rate"] for t in trials),
        gain=mean(gains), gain_se=stdev(gains) / len(gains) ** 0.5,
        raw=mean(t["scores"][t["raw"]] for t in trials),
        static=mean(t["scores"][t["static"]] for t in trials),
        raw_winners=dict(Counter(t["raw"] for t in trials)),
        models={k: mean(t["scores"][k] for t in trials) for k in MODELS},
        count=sum(len(t["forecasts"]) for t in trials),
    )
    return stats
