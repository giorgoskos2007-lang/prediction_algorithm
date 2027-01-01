"""Audit the fixed trial matrix and report paired results without retraining."""

import csv
import json
from math import sqrt
from pathlib import Path
from statistics import fmean
import sys

from . import challenges, diagnostics, research, rounds, selector

METHODS = ("base", "challenger", "transfer", "selective", "dynamic", "pattern", "combined")


def check(row, name, seed):
    simulate = challenges.simulate if name in challenges.TASKS else research.simulate
    bits, truth = simulate(name, seed)
    targets = [i for i in range(800, 1000) if bits[i] is not None]
    outcomes = "".join(str(bits[i]) for i in targets)
    oracle = [truth[i] for i in targets]
    if (row["name"], row["seed"], row["bits"], row["indices"], row["outcomes"],
            row["oracle"]) != (name, seed, bits, targets, outcomes, oracle):
        raise ValueError("trial identity or targets changed")
    for key in METHODS:
        ps = row["forecasts"][key]
        if diagnostics.score(ps, outcomes, oracle) != row["scores"][key]:
            raise ValueError("invalid score")
    excess = 0.
    for p, q, y in zip(row["forecasts"]["dynamic"], row["forecasts"]["base"], outcomes):
        excess += (p-int(y))**2 - (q-int(y))**2
        if excess > selector.BOUND + 1e-10:
            raise ValueError("selector bound exceeded")


def summary(rows):
    results = {}
    outcomes = "".join(r["outcomes"] for r in rows)
    oracle = [v for r in rows for v in r["oracle"]]
    for key in METHODS:
        ps = [p for r in rows for p in r["forecasts"][key]]
        gains = [r["scores"]["base"]["brier"]-r["scores"][key]["brier"] for r in rows]
        metrics = {m: fmean(r["scores"][key][m] for r in rows)
                   for m in ("brier", "log_loss", "oracle_mse")}
        results[key] = dict(**metrics, paired=diagnostics.paired(gains),
            calibration=diagnostics.calibration(ps, outcomes, oracle,
                                               alpha=.05/(len(rounds.TASKS)*len(METHODS))))
    return dict(count=len(outcomes), selections=sum(r["audit"]["winner"] is not None for r in rows),
                methods=results)


def report(folder):
    expected = rounds.plan()
    code = expected["code"]
    code["__main__"] = code.pop(rounds.__name__)
    if json.loads((folder/"plan.json").read_text()) != expected:
        raise ValueError("plan mismatch")
    groups, all_rows = {}, []
    for name in rounds.TASKS:
        rows = []
        for seed in rounds.SEEDS:
            row = rounds.load(folder/f"{name}-{seed}.trial")
            check(row, name, seed)
            rows.append(row)
        groups[name] = summary(rows)
        all_rows.extend(rows)
    overall = {}
    for key in METHODS:
        records = [group["methods"][key] for group in groups.values()]
        overall[key] = dict(brier=fmean(r["brier"] for r in records),
                            gain=fmean(r["paired"]["mean"] for r in records),
                            se=sqrt(sum(r["paired"]["se"]**2 for r in records))/len(records),
                            worlds_won=sum(r["paired"]["mean"] > 0 for r in records))
    windows = {}
    for key in METHODS:
        gains = []
        for row in all_rows:
            if row["name"] != "late_flip":
                continue
            start = challenges.flip_time(row["bits"])-800
            ps = row["forecasts"]
            gains.append(fmean((ps["base"][i]-int(row["outcomes"][i]))**2 -
                               (ps[key][i]-int(row["outcomes"][i]))**2
                               for i in range(start, start+10)))
        windows[key] = diagnostics.paired(gains)
    return dict(count=sum(g["count"] for g in groups.values()), overall=overall,
                first_ten_after_flip=windows, groups=groups)


def write(folder):
    data = report(folder)
    (folder/"scores.json").write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")
    with (folder/"scores.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["world","count","method","brier","log_loss","oracle_mse","gain","se","wins"])
        for name, group in data["groups"].items():
            for key, r in group["methods"].items():
                out.writerow([name, group["count"], key, r["brier"], r["log_loss"],
                              r["oracle_mse"], *[r["paired"][m] for m in ("mean","se","wins")]])
    print(data["count"], json.dumps(data["overall"], indent=2))


if __name__ == "__main__":
    write(Path(sys.argv[1]))
