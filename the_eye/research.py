"""Run a bounded design search followed by a separate simulated exam."""

import json
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from statistics import fmean

from . import adaptation, diagnostics, learner, school, worlds

EXTRA = ("gaps", "decoy", "multiplex")
TASKS = worlds.SCENARIOS + EXTRA
SIZE = 1000
SEARCH = range(72100, 72104)
FINAL = range(73100, 73116)
RULE = "minimum mean validation Brier, ties by operation count then proposal order"


def simulate(name, seed):
    if name not in EXTRA:
        bits, truth = worlds.simulate(name, SIZE, seed)
        return list(map(int, bits)), truth
    rng = Random(f"challenge-v1/{name}/{seed}")
    bits, truth = [], []
    for t in range(SIZE):
        if name == "gaps":
            p = .15 + .7 * abs(t % 300 - 150) / 150
        elif name == "decoy":
            p = .5 if not t or t >= 750 else (.85 if bits[-1] else .15)
        else:
            lag = 3 if t >= 2 and bits[-2] else 8
            p = .5 if t < lag else (.75 if bits[-lag] else .25)
        truth.append(p)
        bits.append(int(rng.random() < p))
    if name == "gaps":
        # Discard independently of outcomes. Score only revealed targets.
        bits = [None if rng.random() < .25 else y for y in bits]
    return bits, truth


def practice():
    for name in school.PRACTICE:
        for seed in range(71100, 71104):
            bits, _ = simulate(name, seed)
            model = learner.Learner()
            for bit in bits:
                model.update(bit)
            yield dict(id=f"{name}/{seed}", available=0,
                       features=adaptation.signature(bits[:400]), weights=model.weights)


def trial(args):
    name, seed, choices, bank = args
    bits, truth = simulate(name, seed)
    train = [y for y in bits[:600] if y is not None]
    rate = fmean(train)
    series = {}
    indices = []
    for t, row, sources, accepted in adaptation.forecast(bits, choices, bank):
        if bits[t] is None:
            continue
        indices.append(t)
        for key, p in dict(row, rate=rate).items():
            series.setdefault(key, []).append(p)
    outcomes = "".join(str(bits[t]) for t in indices)
    oracle = [truth[t] for t in indices]
    scores = {k: diagnostics.score(ps, outcomes, oracle) for k, ps in series.items()}
    return dict(name=name, seed=seed, sources=sources, accepted=accepted,
                bits=bits, indices=indices, outcomes=outcomes, oracle=oracle,
                forecasts=series, scores=scores)


def summarize(rows, winner):
    result = {}
    for name in TASKS:
        group = [r for r in rows if r["name"] == name]
        outcomes = "".join(r["outcomes"] for r in group)
        oracle = [v for r in group for v in r["oracle"]]
        methods = {}
        for key in group[0]["scores"]:
            ps = [p for r in group for p in r["forecasts"][key]]
            gain = diagnostics.paired([r["scores"]["base"]["brier"] -
                                       r["scores"][key]["brier"] for r in group])
            methods[key] = dict(gain=gain, **diagnostics.score(ps, outcomes, oracle),
                bins=diagnostics.calibration(ps, outcomes, oracle, alpha=.05/(5*len(TASKS))))
        result[name] = dict(count=len(outcomes), accepted=sum(r["accepted"] for r in group),
                            methods=methods)
    reversal = [r for r in rows if r["name"] == "reversal"]
    windows = {}
    for a, b in ((0, 10), (10, 50), (50, 200)):
        windows[f"{a}-{b}"] = diagnostics.paired([
            fmean((p-int(y))**2 - (q-int(y))**2 for p, q, y in zip(
                r["forecasts"]["base"][a:b], r["forecasts"][winner][a:b],
                r["outcomes"][a:b])) for r in reversal])
    return dict(worlds=result, reversal_windows=windows)


def save(path, data):
    with path.open("x") as f:
        json.dump(data, f, allow_nan=False, indent=2)
        f.write("\n")


def run(folder):
    folder.mkdir(parents=True)
    choices = adaptation.proposals()
    save(folder/"plan.json", dict(version="challenge-v1", python=platform.python_version(),
         code=school.fingerprint(sys.modules[__name__], adaptation, diagnostics, learner, worlds, school),
         tasks=TASKS, size=SIZE, search=list(SEARCH), final=list(FINAL), choices=choices, rule=RULE))
    save(folder/"practice.json", list(practice()))
    bank = json.loads((folder/"practice.json").read_text())
    with ProcessPoolExecutor(2) as pool:
        def evaluate(stage, seeds, candidates):
            jobs = ((name, seed, candidates, bank) for name in TASKS for seed in seeds)
            rows = []
            with (folder/f"{stage}.jsonl").open("x") as f:
                for row in pool.map(trial, jobs):
                    print(json.dumps(row, allow_nan=False), file=f)
                    rows.append(row)
            return rows

        validation = evaluate("search", SEARCH, choices)
        scores = {"+".join(c): fmean(r["scores"]["+".join(c)]["brier"]
                                     for r in validation) for c in choices}
        winner = min(scores, key=scores.get)
        save(folder/"selection.json", dict(winner=winner, scores=scores))
        final = evaluate("exam", FINAL, [tuple(winner.split("+"))])
        report = summarize(final, winner)
        save(folder/"report.json", report)
        print(winner, sum(v["count"] for v in report["worlds"].values()), folder)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
