"""Binary squared-loss Aggregating Algorithm over causal expert streams."""

from math import exp, fsum, log
from statistics import mean, stdev

from . import stress, training


def prior(selected: str) -> dict:
    return {name: 0.5 / len(stress.MODELS) + 0.5 * (name == selected)
            for name in stress.MODELS}


def combine(predictions: dict, selected: str, targets: str) -> list[float]:
    """Log weights avoid permanently losing a temporarily poor expert."""
    weights = [log(w) for w in prior(selected).values()]
    result = []
    streams = [predictions[name] for name in stress.MODELS]
    for *ps, y in zip(*streams, targets, strict=True):
        zero = [w - 2 * p ** 2 for w, p in zip(weights, ps)]
        one = [w - 2 * (1 - p) ** 2 for w, p in zip(weights, ps)]
        # Normalization cancels in the ratio. At least one log weight is zero.
        g0 = fsum(map(exp, zero))
        g1 = fsum(map(exp, one))
        p = 0.5 + log(g1 / g0) / 4
        result.append(max(0., min(1., p)))
        updated = one if y == "1" else zero
        peak = max(updated)
        weights = [w - peak for w in updated]
    return result


def evaluate(bits: str) -> dict:
    trial = stress.evaluate(bits)
    cutoff, start = trial["train_end"], trial["test_start"]
    streams = stress.streams(bits, cutoff, trial["tables"])
    experts = {k: v[start-cutoff:] for k, v in streams.items()}
    predictions = combine(experts, trial["selected"], bits[start:])
    trial["guarded"] = trial["brier"]
    trial["forecasts"] = predictions
    trial["brier"] = training.brier(predictions, bits[start:])
    return trial


def verify(trial: dict):
    n = len(trial["forecasts"])
    if trial["guarded"] != trial["scores"][trial["selected"]]:
        raise ValueError("inconsistent guarded score")
    for name, weight in prior(trial["selected"]).items():
        regret = n * (trial["brier"] - trial["scores"][name])
        if regret > -log(weight) / 2 + 1e-8:
            raise ValueError("aggregate exceeded its squared-loss bound")


def summarize(trials: list[dict]) -> dict:
    # Preserve guarded selection counts, while calibration refers to the aggregate.
    stats = training.summarize(trials)
    gains = []
    for trial in trials:
        verify(trial)
        targets = trial["observations"][trial["test_start"]:]
        rate = trial["tables"]["rate"]
        baseline = training.brier([rate] * len(targets), targets)
        if baseline != trial["scores"]["rate"]:
            raise ValueError("inconsistent benchmark")
        gains.append(baseline - trial["brier"])
    stats.update(
        baseline=mean(t["scores"]["rate"] for t in trials),
        gain=mean(gains), gain_se=stdev(gains) / len(gains) ** 0.5,
        guarded=mean(t["guarded"] for t in trials),
        raw=mean(t["scores"][t["raw"]] for t in trials),
        static=mean(t["scores"][t["static"]] for t in trials),
        models={k: mean(t["scores"][k] for t in trials) for k in stress.MODELS},
        count=sum(len(t["forecasts"]) for t in trials),
    )
    return stats


def experiment(plan: training.Plan, scenarios, progress=None) -> list[dict]:
    trials = []
    for scenario in scenarios:
        for seed in range(plan.first_seed, plan.first_seed + plan.seeds):
            if progress:
                progress(len(trials), len(scenarios) * plan.seeds)
            trial = evaluate(stress.simulate(scenario, plan.size, seed))
            verify(trial)
            trials.append(dict(scenario=scenario, seed=seed, **trial))
    if progress:
        progress(len(trials), len(trials))
    return trials
