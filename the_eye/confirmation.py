"""Fresh replication of formula admission on familiar and unfamiliar simulations."""

from concurrent.futures import ProcessPoolExecutor
import csv
from math import sqrt
from pathlib import Path
from statistics import fmean
import sys

from . import (admission, arena, challenges, diagnostics, expedition, formulas,
               holdout, research, rounds, school, tournament)

SEEDS = range(95000, 95016)
TASKS = rounds.TASKS + holdout.TASKS
METHODS = ("combined", "with_formula", "gated")
CONTROLS = ("noise", "biased", "rare", "near_fair", "infrequent")


def trial(job):
    name, seed, practice = job
    generator = (holdout if name in holdout.TASKS else
                 challenges if name in challenges.TASKS else research)
    bits, truth = generator.simulate(name, seed)
    model, search = formulas.fit([y for y in bits[:800] if y is not None])
    accepted = admission.admit(search)
    mix = arena.Portfolio({"combined": .8, "formula": .2})
    forecasts = {k: [] for k in METHODS}
    indices = []
    for t, previous, *_ in tournament.stream(bits, practice):
        ps = dict(combined=previous["combined"], formula=model.predict())
        paired = mix.predict(ps)
        indices.append(t)
        forecasts["combined"].append(ps["combined"])
        forecasts["with_formula"].append(paired)
        forecasts["gated"].append(paired if accepted else ps["combined"])
        mix.update(ps, bits[t])
        model.update(bits[t])
    outcomes = "".join(str(bits[i]) for i in indices)
    oracle = [truth[i] for i in indices]
    return dict(name=name, seed=seed, search=search, accepted=accepted,
                indices=indices, forecasts=forecasts, outcomes=outcomes, oracle=oracle)


def summarize(rows):
    groups = {}
    for task in TASKS:
        cases = [r for r in rows if r["name"] == task]
        methods = {}
        outcomes = "".join(r["outcomes"] for r in cases)
        oracle = [q for r in cases for q in r["oracle"]]
        for k in METHODS:
            metrics = [diagnostics.score(r["forecasts"][k], r["outcomes"], r["oracle"])
                       for r in cases]
            losses = [m["brier"] for m in metrics]
            if k == "combined":
                baseline = losses
            gains = [p-q for p, q in zip(baseline, losses)]
            ps = [p for r in cases for p in r["forecasts"][k]]
            methods[k] = dict(brier=fmean(losses), paired=diagnostics.paired(gains),
                              log_loss=fmean(m["log_loss"] for m in metrics),
                              oracle_mse=fmean(m["oracle_mse"] for m in metrics),
                              bins=diagnostics.calibration(ps, outcomes, oracle,
                                  alpha=.05/(len(TASKS)*len(METHODS))))
        groups[task] = dict(count=len(outcomes), accepted=sum(r["accepted"] for r in cases),
                            methods=methods)
    def average(tasks, key):
        data = [groups[t]["methods"][key] for t in tasks]
        return dict(brier=fmean(r["brier"] for r in data),
                    gain=fmean(r["paired"]["mean"] for r in data),
                    se=sqrt(sum(r["paired"]["se"]**2 for r in data))/len(data))
    overall = {key: average(TASKS, key) for key in METHODS}
    new = {key: average(holdout.TASKS, key) for key in METHODS}
    control = min(groups[t]["methods"]["gated"]["paired"]["mean"] for t in CONTROLS)
    passed = overall["gated"]["gain"] > 2*overall["gated"]["se"] and control >= -.0001
    return dict(groups=groups, overall=overall, new=new, worst_control=control, passed=passed)


def run(folder):
    with expedition.locked(folder):
        plan = dict(previous=expedition.plan(), tasks=list(TASKS), seeds=list(SEEDS),
                    code=school.fingerprint(admission, holdout, sys.modules[__name__]))
        expedition.ensure(folder/"plan.record", plan)
        practice = list(research.practice())
        expedition.ensure(folder/"practice.record", practice)
        jobs = [(name, seed, practice) for name in TASKS for seed in SEEDS
                if not (folder/f"{name}-{seed}.trial").exists()]
        with ProcessPoolExecutor(2) as pool:
            for r in pool.map(trial, jobs):
                rounds.save(folder/f"{r['name']}-{r['seed']}.trial", r)
        rows = []
        for name in TASKS:
            for seed in SEEDS:
                r = rounds.load(folder/f"{name}-{seed}.trial")
                if (r["name"], r["seed"]) != (name, seed):
                    raise ValueError("unexpected trial")
                rows.append(r)
        report = summarize(rows)
        expedition.ensure(folder/"summary.record", report)
        print(report["overall"], report["new"], report["worst_control"], report["passed"])
        with (folder/"comparison.csv").open("w") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["task","cases","admissions","method","brier","gain","se","log_loss"])
            for name, g in report["groups"].items():
                for k, m in g["methods"].items():
                    writer.writerow([name, g["count"], g["accepted"], k, m["brier"],
                                     m["paired"]["mean"], m["paired"]["se"], m["log_loss"]])


if __name__ == "__main__":
    run(Path(sys.argv[1]))
