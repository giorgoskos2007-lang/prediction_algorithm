"""One-step fundamentals exams. The simulator and its reference stay outside fitting."""

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from itertools import chain
from statistics import fmean

from . import aggregate, diagnostics, learner, school, stress, training, worlds

METHODS = ("default", "learned", "previous", "rate")
METRICS = ("brier", "log_loss", "oracle_mse")
ALPHA = 0.05 / 32


def specification(plan, scenarios):
    if (not scenarios or len(set(scenarios)) != len(scenarios)
            or set(scenarios) - set(worlds.SCENARIOS)):
        raise ValueError("choose distinct fundamentals scenarios")
    profile = school.load()
    reserved = set(profile["train"] + profile["validation"])
    if any(plan.first_seed <= s < plan.first_seed + plan.seeds for s in reserved):
        raise ValueError("exam seeds cannot overlap practice or validation seeds")
    return dict(plan=asdict(plan), source=worlds.VERSION, mode="fundamentals",
                scenarios=list(scenarios), descriptions=worlds.DESCRIPTIONS,
                target="next recorded bit equals one", horizon=1, missing=0, excluded=0,
                cutoff="through target index minus one", split="chronological 60/20/20",
                baseline="frozen training fraction", comparison="previous protected aggregate",
                selection=school.RULE, profile=profile, experts=learner.SPECS,
                metrics=list(METRICS), bin_family_alpha=ALPHA,
                modules=school.fingerprint(aggregate, diagnostics, learner, school,
                                           stress, training, worlds))


def forecast(bits, profile):
    """The forecasters know only the stream, its split and the frozen prior."""
    if len(bits) < 100 or len(bits) % 5 or set(bits) - {"0", "1"}:
        raise ValueError("expected at least 100 binary observations in five equal blocks")
    end, start = len(bits)*3//5, len(bits)*4//5
    models = {"default": learner.Learner(),
              "learned": learner.Learner(prior=profile["candidates"]["learned"])}
    selected = profile["selected"]
    predictions = {key: [] for key in models}
    for i, bit in enumerate(bits):
        if i == start:
            explanation = models[selected].explain()
        if i >= start:
            for name, model in models.items():
                predictions[name].append(model.predict())
        for model in models.values():
            model.update(int(bit))

    previous = aggregate.evaluate(bits)
    aggregate.verify(previous)
    predictions["previous"] = previous.pop("forecasts")
    previous.pop("observations")
    predictions["rate"] = [bits[:end].count("1") / end] * (len(bits) - start)
    return dict(train_end=end, test_start=start, observations=bits, selected=selected,
                forecasts=predictions.pop(selected), alternatives=predictions,
                previous=previous, first_forecast=explanation)


def _scores(trial):
    start = trial["test_start"]
    targets = trial["observations"][start:]
    streams = {trial["selected"]: trial["forecasts"], **trial["alternatives"]}
    if set(streams) != set(METHODS) or trial["selected"] in trial["alternatives"]:
        raise ValueError("invalid methods")
    return {k: diagnostics.score(streams[k], targets, trial["oracle"]) for k in METHODS}


def _trial(args):
    scenario, seed, size, profile = args
    bits, truth = worlds.simulate(scenario, size, seed)
    trial = forecast(bits, profile)
    trial.update(scenario=scenario, seed=seed, oracle=truth[trial["test_start"]:])
    trial["metrics"] = _scores(trial)
    trial["scores"] = {k: row["brier"] for k, row in trial["metrics"].items()}
    trial["brier"] = trial["scores"][trial["selected"]]
    return trial


def experiment(plan, spec, progress=None, workers=1):
    seeds = range(plan.first_seed, plan.first_seed + plan.seeds)
    profile = spec["profile"]
    args = [(name, seed, plan.size, profile) for name in spec["scenarios"] for seed in seeds]
    if workers == 1:
        trials = []
        for i, arg in enumerate(args):
            if progress:
                progress(i, len(args))
            trials.append(_trial(arg))
    else:
        if workers != 2 or progress:
            raise ValueError("use one worker for cancellable runs or two for terminal batches")
        with ProcessPoolExecutor(max_workers=workers) as pool:
            trials = list(pool.map(_trial, args))
    if progress:
        progress(len(args), len(args))
    return trials


def comparisons(trials):
    """Pair methods by stream and average worlds within seed before computing SE."""
    groups = defaultdict(list)
    for t in trials:
        groups[t["seed"]].append(t)
    selected = trials[0]["selected"]
    result = {}
    for method in METHODS:
        result[method] = {}
        for metric in METRICS:
            values = [fmean(t["metrics"][method][metric] for t in group)
                      for group in groups.values()]
            differences = [v - fmean(t["metrics"][selected][metric] for t in group)
                           for v, group in zip(values, groups.values(), strict=True)]
            result[method][metric] = dict(loss=fmean(values), gain=diagnostics.paired(differences))
    return result


def summarize(trials):
    name, selected = trials[0]["scenario"], trials[0]["selected"]
    if len({t["seed"] for t in trials}) != len(trials):
        raise ValueError("duplicate exam seed")
    for t in trials:
        if (t["scenario"] != name or t["selected"] != selected
                or t["metrics"] != _scores(t)
                or t["scores"] != {k: v["brier"] for k, v in t["metrics"].items()}
                or t["brier"] != t["scores"][selected]
                or t["first_forecast"]["probability"] != t["forecasts"][0]):
            raise ValueError("inconsistent exam trial")
    probabilities = list(chain.from_iterable(t["forecasts"] for t in trials))
    targets = "".join(t["observations"][t["test_start"]:] for t in trials)
    oracle = list(chain.from_iterable(t["oracle"] for t in trials))
    bins = diagnostics.calibration(probabilities, targets, oracle, alpha=ALPHA)
    comparison = comparisons(trials)
    gain = comparison["rate"]["brier"]["gain"]
    return dict(brier=comparison[selected]["brier"]["loss"],
                baseline=comparison["rate"]["brier"]["loss"],
                chosen=selected, comparison=comparison, count=len(targets),
                standard_error=diagnostics.paired([t["brier"] for t in trials])["se"],
                gain=gain["mean"], gain_se=gain["se"], calibration=bins,
                warnings=sum(b["flagged"] for b in bins),
                familiar=name in school.PRACTICE)


def overview(trials, results):
    all_scores = comparisons(trials)
    previous = all_scores["previous"]
    gains = previous["brier"]["gain"]
    controls = ("noise", "biased", "rare")
    checks = dict(brier=gains["mean"] > 2*gains["se"],
                  log_loss=previous["log_loss"]["gain"]["mean"] > 0,
                  oracle_mse=previous["oracle_mse"]["gain"]["mean"] > 0)
    return dict(overall=all_scores, checks=checks,
                excess_on_controls=[k for k in controls if k in results
                                    and results[k]["gain"] < -0.001],
                regressions=[k for k, r in results.items()
                             if r["comparison"]["previous"]["brier"]["gain"]["mean"] < -0.001],
                warnings=sum(r["warnings"] for r in results.values()),
                groups={group: comparisons(rows) for group, members in (
                    ("practice", school.PRACTICE), ("transfer", set(results)-set(school.PRACTICE)))
                    if (rows := [t for t in trials if t["scenario"] in members])})
