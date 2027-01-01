"""One-day retrospective precipitation replay. No simulator oracle is available."""

import json
from math import log
from pathlib import Path
from statistics import fmean
import sys

from . import arena, expedition, observations, rain_model

STARTS = (861, 1061, 1261)


def month_rate(history, target):
    cases = [y for day, y in history if day[5:7] == target[5:7]]
    return (sum(cases)+.5)/(len(cases)+1)


def rate(history):
    return (sum(y for _, y in history)+.5)/(len(history)+1)


def replay(days, snapshot):
    blocks = []
    for start in STARTS:
        frame = days[start-800:start+200]
        result = arena.evaluate([bit for _, bit in frame], **snapshot)
        ps = result["forecasts"]
        for t in range(start, start+200):
            target = days[t][0]
            history = days[t-800:t]
            baselines = dict(month=month_rate(history, target), rate=rate(history),
                             seasonal=rain_model.predict(history, target),
                             seasonal_delayed=rain_model.predict(history[:-1], target),
                             month_delayed=month_rate(history[:-1], target))
            for k, p in baselines.items():
                ps.setdefault(k, []).append(p)
        blocks.append(dict(start=start, first=days[start][0], last=days[start+199][0],
                           outcomes=[y for _, y in frame[800:]], **result))
    return blocks


def summarize(blocks):
    outcomes = [y for row in blocks for y in row["outcomes"]]
    report = {}
    for key in blocks[0]["forecasts"]:
        ps = [p for row in blocks for p in row["forecasts"][key]]
        if len(ps) != len(outcomes) or any(not 0 <= p <= 1 for p in ps):
            raise ValueError("invalid predictions")
        losses = [(p-y)**2 for p, y in zip(ps, outcomes)]
        bins = []
        for i in range(10):
            cases = [(p, y) for p, y in zip(ps, outcomes) if min(int(p*10), 9) == i]
            if cases:
                p, y = zip(*cases)
                bins.append(dict(lower=i/10, count=len(y), predicted=fmean(p),
                                 observed=fmean(y), sparse=len(y)<100))
        report[key] = dict(brier=fmean(losses), calibration=bins,
                           log_loss=-fmean(log(max(1e-12, p if y else 1-p))
                                           for p, y in zip(ps, outcomes)),
                           blocks=[fmean(losses[i:i+200]) for i in range(0,len(ps),200)])
    return dict(count=len(outcomes), events=sum(outcomes), methods=report)


def run(source, output):
    days = observations.load(source)
    blocks = replay(days, expedition.knowledge())
    report = summarize(blocks)
    result = dict(version=observations.VERSION, sha256=observations.SHA256,
                  plan=expedition.plan(), blocks=blocks, report=report)
    with output.open("x") as f:
        json.dump(result, f, allow_nan=False)
    print(report["count"], report["events"], blocks[0]["first"], blocks[-1]["last"])
    for k, r in report["methods"].items():
        print(k, round(r["brier"],6), [round(x,5) for x in r["blocks"]])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
