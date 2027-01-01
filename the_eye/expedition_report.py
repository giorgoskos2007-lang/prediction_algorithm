"""Audit each forecast, including stored candidate counts and portfolio loss bounds."""

import csv
from math import fsum, log, sqrt
from pathlib import Path
from statistics import fmean
import sys

from . import arena, challenges, diagnostics, expedition, research, rounds

METHODS = ("base", "combined", "formula", "tree", "library", "empty",
           "with_formula", "with_tree", "with_library", "portfolio")


def verify(row, name, seed):
    if (row["name"], row["seed"]) != (name, seed):
        raise ValueError("trial mismatch")
    simulate = challenges.simulate if name in challenges.TASKS else research.simulate
    bits, truth = simulate(name, seed)
    targets = [i for i in range(800, 1000) if bits[i] is not None]
    if (targets != row["indices"] or row["oracle"] != [truth[i] for i in targets]
            or row["outcomes"] != "".join(str(bits[i]) for i in targets)):
        raise ValueError("target mismatch")
    losses = {}
    for key in METHODS:
        ps = row["forecasts"][key]
        losses[key] = [(bits[i]-p)**2 for i, p in zip(targets, ps, strict=True)]
        if (any(not 0 <= p <= 1 for p in ps)
                or abs(fmean(losses[key])-row["scores"][key]["brier"]) > 1e-12):
            raise ValueError("invalid score")
    bound = -log(arena.PRIOR["combined"])/2
    excess = 0.
    for p, q in zip(losses["portfolio"], losses["combined"]):
        excess += p-q
        if excess > bound + 1e-10:
            raise ValueError("excess Brier loss above bound")


def analyze(folder):
    spec = rounds.load(folder/"plan.record")
    if spec != expedition.plan():
        raise ValueError("plan mismatch")
    if rounds.load(folder/"knowledge.record") != expedition.knowledge():
        raise ValueError("knowledge mismatch")
    groups = {}
    counts = dict(cases=0, formulas=0, accepted=0)
    spread = {"below": [], "above": []}
    for name in spec["tasks"]:
        rows = []
        for seed in spec["seeds"]:
            r = rounds.load(folder/f"{name}-{seed}.trial")
            verify(r, name, seed)
            rows.append(r)
            counts["cases"] += len(r["indices"])
            counts["formulas"] += len(r["search"]["trials"])
            counts["accepted"] += r["retrieval"]["accepted"]
            for t, trace in enumerate(r["trace"]):
                p = r["forecasts"]["portfolio"][t]
                spread["above" if trace["spread"] >= .2 else "below"].append(
                    (p-r["oracle"][t])**2)
        methods = {}
        outcomes = "".join(r["outcomes"] for r in rows)
        oracle = [q for r in rows for q in r["oracle"]]
        for key in METHODS:
            ps = [p for r in rows for p in r["forecasts"][key]]
            gains = [r["scores"]["combined"]["brier"]-r["scores"][key]["brier"] for r in rows]
            methods[key] = dict(
                brier=fmean(r["scores"][key]["brier"] for r in rows),
                log_loss=fmean(r["scores"][key]["log_loss"] for r in rows),
                oracle_mse=fmean(r["scores"][key]["oracle_mse"] for r in rows),
                gain=diagnostics.paired(gains),
                calibration=diagnostics.calibration(ps, outcomes, oracle,
                    alpha=.05/(len(spec["tasks"])*len(METHODS))))
        groups[name] = methods
    overall = {}
    for key in METHODS:
        stats = [g[key] for g in groups.values()]
        avg = {m: fmean(r[m] for r in stats) for m in ("brier","log_loss","oracle_mse")}
        overall[key] = dict(**avg, gain=fmean(r["gain"]["mean"] for r in stats),
                            se=sqrt(fsum(r["gain"]["se"]**2 for r in stats))/len(stats),
                            wins=sum(r["gain"]["mean"] > 0 for r in stats))
    return dict(counts=counts, overall=overall, groups=groups,
                disagreement={k: [len(v), fmean(v) if v else None] for k, v in spread.items()})


def write(folder):
    data = analyze(folder)
    rounds.save(folder/"summary.record", data)
    with (folder/"comparison.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["world","method","brier","log_loss","oracle_mse","gain","se","stream_wins"])
        for task, methods in data["groups"].items():
            for key, r in methods.items():
                out.writerow([task, key, r["brier"], r["log_loss"], r["oracle_mse"],
                              r["gain"]["mean"], r["gain"]["se"], r["gain"]["wins"]])
    print(data["counts"], data["disagreement"])
    for key, row in data["overall"].items():
        print(key, *(round(x, 7) for x in row.values()))


if __name__ == "__main__":
    write(Path(sys.argv[1]))
