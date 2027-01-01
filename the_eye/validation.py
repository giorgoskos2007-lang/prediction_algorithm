"""Fresh adaptive admission comparison. Fit, validate, then evaluate once."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

from . import (adaptation, arena, challenges, confirmation, diagnostics, expedition,
               followup, formulas, holdout, learner, research, rounds, school, tournament)

SEEDS = range(97000, 97012)


def screen(prefix):
    if len(prefix) != 800:
        raise ValueError("use only the first 800 positions")
    model, audit = formulas.fit([y for y in prefix[:600] if y is not None])
    base = learner.Learner()
    challenger = adaptation.Challenger()
    gains = []
    for t, y in enumerate(prefix):
        if y is None:
            continue
        forecasts = challenger.predict(base.predict())
        q = challenger.mix(forecasts, followup.CHOICE)
        if t >= 600:
            gains.append((q-y)**2 - (model.predict()-y)**2)
            model.update(y)
        base.update(y)
        challenger.update(y, forecasts)
    evidence = diagnostics.paired(gains)
    accepted = (audit["selected"][0] in ("majority", "parity", "if")
                and evidence["mean"] > max(.003, 2*evidence["se"]))
    return model, dict(search=audit, validation=evidence, accepted=accepted)


def trial(job):
    name, seed, practice = job
    generator = (holdout if name in holdout.TASKS else
                 challenges if name in challenges.TASKS else research)
    bits, truth = generator.simulate(name, seed)
    model, audit = screen(bits[:800])
    mix = arena.Portfolio({"combined": .8, "formula": .2})
    forecasts = {k: [] for k in ("combined", "validated")}
    indices = []
    for t, previous, *_ in tournament.stream(bits, practice):
        ps = dict(combined=previous["combined"], formula=model.predict())
        indices.append(t)
        forecasts["combined"].append(ps["combined"])
        forecasts["validated"].append(mix.predict(ps) if audit["accepted"] else ps["combined"])
        mix.update(ps, bits[t])
        model.update(bits[t])
    return dict(name=name, seed=seed, indices=indices, forecasts=forecasts, **audit,
                outcomes="".join(str(bits[i]) for i in indices), oracle=[truth[i] for i in indices])


def run(folder):
    with expedition.locked(folder):
        plan = dict(previous=expedition.plan(), tasks=list(confirmation.TASKS), seeds=list(SEEDS),
                    code=school.fingerprint(confirmation, holdout, sys.modules[__name__]),
                    primary="validated vs combined, mean Brier, separately on four new families")
        expedition.ensure(folder/"plan.record", plan)
        practice = list(research.practice())
        expedition.ensure(folder/"practice.record", practice)
        jobs = [(name, seed, practice) for name in confirmation.TASKS for seed in SEEDS
                if not (folder/f"{name}-{seed}.trial").exists()]
        with ProcessPoolExecutor(2) as pool:
            for r in pool.map(trial, jobs):
                rounds.save(folder/f"{r['name']}-{r['seed']}.trial", r)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
