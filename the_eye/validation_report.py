"""Paired validation results on a fixed, complete checkpoint matrix."""

import csv
from math import sqrt
from pathlib import Path
from statistics import fmean
import sys

from . import confirmation, diagnostics, holdout, rounds, validation


def summarize(rows):
    ys = "".join(r["outcomes"] for r in rows)
    oracle = [q for r in rows for q in r["oracle"]]
    methods = {}
    for key in ("combined", "validated"):
        metrics = [diagnostics.score(r["forecasts"][key], r["outcomes"], r["oracle"])
                   for r in rows]
        ps = [p for r in rows for p in r["forecasts"][key]]
        methods[key] = dict(brier=fmean(m["brier"] for m in metrics),
                            log_loss=fmean(m["log_loss"] for m in metrics),
                            oracle_mse=fmean(m["oracle_mse"] for m in metrics),
                            bins=diagnostics.calibration(ps, ys, oracle, alpha=.05/56))
    gains = [fmean((p-int(y))**2-(q-int(y))**2 for p, q, y in zip(
        r["forecasts"]["combined"], r["forecasts"]["validated"], r["outcomes"], strict=True))
        for r in rows]
    return dict(cases=len(ys), accepted=sum(r["accepted"] for r in rows),
                gain=diagnostics.paired(gains), methods=methods)


def aggregate(groups):
    n = len(groups)
    return dict(cases=sum(g["cases"] for g in groups), accepted=sum(g["accepted"] for g in groups),
                wins=sum(g["gain"]["wins"] for g in groups),
                losses=sum(g["gain"]["losses"] for g in groups),
                combined=fmean(g["methods"]["combined"]["brier"] for g in groups),
                validated=fmean(g["methods"]["validated"]["brier"] for g in groups),
                gain=fmean(g["gain"]["mean"] for g in groups),
                se=sqrt(sum(g["gain"]["se"]**2 for g in groups))/n)


def write(folder):
    spec = rounds.load(folder/"plan.record")
    if spec["tasks"] != list(confirmation.TASKS) or spec["seeds"] != list(validation.SEEDS):
        raise ValueError("unexpected plan")
    groups = {}
    for task in spec["tasks"]:
        rows = []
        for seed in spec["seeds"]:
            r = rounds.load(folder/f"{task}-{seed}.trial")
            if (r["name"], r["seed"]) != (task,seed):
                raise ValueError("unexpected checkpoint")
            if not r["accepted"] and r["forecasts"]["combined"] != r["forecasts"]["validated"]:
                raise ValueError("fallback changed forecasts")
            rows.append(r)
        groups[task] = summarize(rows)
    overall = aggregate(list(groups.values()))
    new = aggregate([groups[k] for k in holdout.TASKS])
    rounds.save(folder/"summary.record", dict(groups=groups, overall=overall, new=new))
    print(overall, new)
    with (folder/"comparison.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["task","cases","admissions","combined","validated","gain","se","wins","losses"])
        for task, row in groups.items():
            writer.writerow([task, row["cases"], row["accepted"],
                             row["methods"]["combined"]["brier"],row["methods"]["validated"]["brier"],
                             *[row["gain"][k] for k in ("mean","se","wins","losses")]])


if __name__ == "__main__":
    write(Path(sys.argv[1]))
