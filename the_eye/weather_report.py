"""Descriptive block resampling of paired historical losses."""

import csv
import json
from pathlib import Path
from random import Random
from statistics import fmean
import sys


def interval(gains, width=30, draws=4000):
    """Circular resampling preserves short stretches. This is a sensitivity check."""
    n = len(gains)
    if not 1 <= width <= n or n % width or draws < 100:
        raise ValueError("use complete blocks and at least 100 draws")
    rng = Random(93002)
    extended = gains + gains
    means = [fmean(extended[i:i+width]) for i in range(n)]
    samples = sorted(fmean(rng.choices(means, k=n//width)) for _ in range(draws))
    return samples[draws//40], samples[-1-draws//40]


def write(source, output):
    data = json.loads(source.read_text())
    blocks = data["blocks"]
    losses = {}
    for key, record in data["report"]["methods"].items():
        losses[key] = [(p-y)**2 for row in blocks for p, y in
                       zip(row["forecasts"][key], row["outcomes"], strict=True)]
        if abs(fmean(losses[key])-record["brier"]) > 1e-12:
            raise ValueError("score mismatch")
    with output.open("x") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["model","benchmark","brier","log_loss","gain","q025","q975",
                      "block1","block2","block3"])
        for key, record in data["report"]["methods"].items():
            ref = "month_delayed" if key.endswith("_delayed") else "month"
            gains = [p-q for p, q in zip(losses[ref], losses[key], strict=True)]
            out.writerow([key, ref, record["brier"], record["log_loss"], fmean(gains),
                          *interval(gains), *record["blocks"]])


if __name__ == "__main__":
    write(*map(Path, sys.argv[1:]))
