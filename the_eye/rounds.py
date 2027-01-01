"""Finite paired evaluation with restartable, fingerprinted trial checkpoints."""

import argparse
import json
import os
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path

from . import (adaptation, challenges, diagnostics, followup, learner, patterns,
               research, school, selector, tournament, transfer, worlds)

TASKS = research.TASKS + challenges.TASKS
SEEDS = range(80100, 80116)


def plan():
    return dict(python=platform.python_version(), tasks=list(TASKS), seeds=list(SEEDS),
                lags=list(map(list, patterns.LAGS)), primary="combined vs base Brier",
                boundary=800, size=1000, code=school.fingerprint(
                    sys.modules[__name__], adaptation, challenges, diagnostics, followup,
                    learner, patterns, research, school, selector, tournament, transfer, worlds))


def trial(job):
    name, seed, bank = job
    simulate = challenges.simulate if name in challenges.TASKS else research.simulate
    bits, truth = simulate(name, seed)
    series, indices, trace = {}, [], []
    for t, row, audit, state, memory in tournament.stream(bits, bank):
        indices.append(t)
        for k, p in row.items():
            series.setdefault(k, []).append(p)
        if len(indices) == 1 or t % 25 == 0 or t == 999:
            trace.append(dict(t=t, selector=state, memory=memory))
    outcomes = "".join(str(bits[t]) for t in indices)
    oracle = [truth[t] for t in indices]
    scores = {k: diagnostics.score(ps, outcomes, oracle) for k, ps in series.items()}
    return dict(name=name, seed=seed, bits=bits, indices=indices, audit=audit, trace=trace,
                outcomes=outcomes, oracle=oracle, forecasts=series, scores=scores)


def encode(data):
    return json.dumps(data, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def save(path, data):
    payload = encode(data)
    tmp = path.with_suffix(".partial")
    with tmp.open("wb") as file:
        file.write(sha256(payload).hexdigest().encode()+b"\n"+payload)
        file.flush()
        os.fsync(file.fileno())
    os.replace(tmp, path)


def load(path):
    digest, payload = path.read_bytes().split(b"\n", 1)
    if sha256(payload).hexdigest().encode() != digest:
        raise ValueError(f"damaged checkpoint {path}")
    return json.loads(payload)


def run(folder, budget):
    if budget < 1:
        raise ValueError("budget must be positive")
    folder.mkdir(parents=True, exist_ok=True)
    spec = plan()
    manifest = folder/"plan.json"
    if not manifest.exists():
        if any(folder.iterdir()):
            raise ValueError("missing plan in nonempty directory")
        research.save(manifest, spec)
    if json.loads(manifest.read_text()) != spec:
        raise ValueError("different experiment or implementation")
    bank = list(research.practice())
    practice = folder/"practice.json"
    if not practice.exists():
        research.save(practice, bank)
    if json.loads(practice.read_text()) != bank:
        raise ValueError("practice mismatch")
    jobs = []
    for name in TASKS:
        for seed in SEEDS:
            path = folder/f"{name}-{seed}.trial"
            if path.exists():
                row = load(path)
                if (row["name"], row["seed"]) != (name, seed):
                    raise ValueError("wrong checkpoint")
            else:
                jobs.append((name, seed, bank))
    with ProcessPoolExecutor(2) as pool:
        for row in pool.map(trial, jobs[:budget]):
            save(folder/f"{row['name']}-{row['seed']}.trial", row)
    print("Remaining trials", max(0, len(jobs)-budget))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--budget", type=int, default=len(TASKS)*len(SEEDS))
    args = parser.parse_args()
    run(args.folder, args.budget)
