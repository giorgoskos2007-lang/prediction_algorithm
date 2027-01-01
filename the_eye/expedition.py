"""Finite two-worker experiments. Resume, pause or permanently cancel one run."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
import fcntl
from hashlib import sha256
import json
from pathlib import Path
import platform
import time

from . import arena, challenges, diagnostics, library, research, rounds, school

SEEDS = range(91000, 91012)


def knowledge():
    examples = {}
    for name in school.PRACTICE:
        for seed in range(90100, 90103):
            bits, _ = research.simulate(name, seed)
            examples[f"{name}/{seed}"] = bits
    return dict(practice=list(research.practice()), bank=library.build(examples))


def trial(job):
    name, seed, snapshot = job
    simulate = challenges.simulate if name in challenges.TASKS else research.simulate
    bits, truth = simulate(name, seed)
    result = arena.evaluate(bits, **snapshot)
    outcomes = "".join(str(bits[t]) for t in result["indices"])
    oracle = [truth[t] for t in result["indices"]]
    scores = {k: diagnostics.score(ps, outcomes, oracle) for k, ps in result["forecasts"].items()}
    return dict(name=name, seed=seed, outcomes=outcomes, oracle=oracle, scores=scores, **result)


def plan():
    root = Path(__file__).parent
    dependencies = set(rounds.plan()["code"]) | {
        "the_eye.arena", "the_eye.formulas", "the_eye.library", "the_eye.context_tree",
        "the_eye.expedition"}
    paths = [root/(name.split(".")[-1]+".py") for name in dependencies]
    code = {p.name: sha256(p.read_bytes()).hexdigest() for p in paths}
    return dict(tasks=list(rounds.TASKS), seeds=list(SEEDS), python=platform.python_version(),
                primary="portfolio vs combined, equal-weight stream mean Brier",
                control="noise, biased, rare, near_fair, infrequent", code=code,
                test=[800, 1000], prior=arena.PRIOR)


@contextmanager
def locked(folder):
    folder.mkdir(exist_ok=True, parents=True)
    with (folder/"writer.lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def ensure(path, data):
    if path.exists():
        if rounds.load(path) != data:
            raise ValueError(f"snapshot mismatch {path}")
    else:
        rounds.save(path, data)


def run(folder, budget, seconds):
    if budget <= 0 or not 0 < seconds <= 86400:
        raise ValueError("positive budget and a deadline of at most 24 hours required")
    with locked(folder):
        start = time.monotonic()
        def stop():
            if (folder/"CANCEL").exists() or (folder/"cancelled.record").exists():
                ensure(folder/"cancelled.record", {"cancelled": True})
                return "cancelled"
            if (folder/"PAUSE").exists():
                return "paused"
            if time.monotonic()-start >= seconds:
                return "deadline"
        if reason := stop():
            return reason
        if any(folder.glob("*.trial")):
            if not (folder/"plan.record").exists():
                raise ValueError("missing plan")
            if not (folder/"knowledge.record").exists():
                raise ValueError("missing knowledge snapshot")
        ensure(folder/"plan.record", plan())
        snapshot = knowledge()
        ensure(folder/"knowledge.record", snapshot)
        jobs = []
        for name in rounds.TASKS:
            for seed in SEEDS:
                path = folder/f"{name}-{seed}.trial"
                if path.exists():
                    row = rounds.load(path)
                    if (row["name"], row["seed"]) != (name, seed):
                        raise ValueError("wrong checkpoint")
                else:
                    jobs.append((name, seed, snapshot))
        limit = min(budget, len(jobs))
        with ProcessPoolExecutor(2) as pool:
            for i in range(0, limit, 2):
                if reason := stop():
                    return reason
                batch = jobs[i:min(i+2, limit)]
                errors = []
                for job, future in [(j, pool.submit(trial, j)) for j in batch]:
                    name, seed, _ = job
                    try:
                        result = future.result()
                    except Exception as exc:
                        with (folder/"failures.jsonl").open("a") as f:
                            print(json.dumps(dict(name=name, seed=seed, error=repr(exc))), file=f)
                        errors.append(exc)
                    else:
                        rounds.save(folder/f"{name}-{seed}.trial", result)
                reason = stop()
                if errors:
                    raise errors[0]
                if reason:
                    return reason
        return "complete" if limit == len(jobs) else "budget"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--budget", type=int, default=len(SEEDS)*len(rounds.TASKS))
    parser.add_argument("--seconds", type=float, default=900)
    args = parser.parse_args()
    print(run(args.folder, args.budget, args.seconds))
