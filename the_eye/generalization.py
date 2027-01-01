"""Frozen out-of-family test. Neither rule sees generator names or parameters."""

import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

from . import (arena, blind_worlds, expedition, research, rounds, school, tournament,
               validation, validation_report)

SEEDS = range(101000, 101032)


def evaluate(bits, practice):
    """Emit the two paths under the existing validation rule."""
    model, audit = validation.screen(bits[:800])
    mix = arena.Portfolio({"combined": .8, "formula": .2})
    forecasts = {"combined": [], "validated": []}
    for t, previous, *_ in tournament.stream(bits, practice):
        ps = dict(combined=previous["combined"], formula=model.predict())
        forecasts["combined"].append(ps["combined"])
        forecasts["validated"].append(mix.predict(ps) if audit["accepted"] else ps["combined"])
        mix.update(ps, bits[t])
        model.update(bits[t])
    return dict(forecasts=forecasts, **audit)


def trial(job):
    name, seed, practice = job
    bits, truth = blind_worlds.simulate(name, seed)
    if len(bits) != 1000 or len(truth) != 1000 or any(y not in (0, 1) for y in bits):
        raise ValueError("incomplete external series")
    return dict(name=name, seed=seed, outcomes="".join(map(str, bits[800:])),
                oracle=truth[800:], **evaluate(bits, practice))


def summarize(folder):
    groups = {}
    for task in blind_worlds.TASKS:
        rows = []
        for seed in SEEDS:
            row = rounds.load(folder/f"{task}-{seed}.trial")
            bits, truth = blind_worlds.simulate(task, seed)
            if (row["name"] != task or row["seed"] != seed or row["oracle"] != truth[800:]
                    or row["outcomes"] != "".join(map(str, bits[800:]))):
                raise ValueError("trial mismatch")
            if not row["accepted"] and row["forecasts"]["combined"] != row["forecasts"]["validated"]:
                raise ValueError("fallback mismatch")
            rows.append(row)
        groups[task] = validation_report.summarize(rows)
    total = validation_report.aggregate(list(groups.values()))
    expedition.ensure(folder/"summary.record", dict(groups=groups, overall=total))
    with (folder/"comparison.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["family","cases","admissions","combined","validated","gain","se","wins","losses"])
        for task, row in groups.items():
            writer.writerow([task, row["cases"], row["accepted"],
                             row["methods"]["combined"]["brier"], row["methods"]["validated"]["brier"],
                             *[row["gain"][k] for k in ("mean","se","wins","losses")]])
    return total


def run(folder):
    with expedition.locked(folder):
        spec = dict(previous=expedition.plan(), seeds=list(SEEDS), tasks=list(blind_worlds.TASKS),
                    criterion="mean paired Brier gain against Combined",
                    code=school.fingerprint(validation, validation_report, blind_worlds,
                                            sys.modules[__name__]))
        expedition.ensure(folder/"plan.record", spec)
        practice = list(research.practice())
        expedition.ensure(folder/"practice.record", practice)
        jobs = [(task, seed, practice) for task in blind_worlds.TASKS for seed in SEEDS
                if not (folder/f"{task}-{seed}.trial").exists()]
        with ProcessPoolExecutor(2) as pool:
            for r in pool.map(trial, jobs):
                rounds.save(folder/f"{r['name']}-{r['seed']}.trial", r)
        print(summarize(folder))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
