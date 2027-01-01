"""Fresh replication with conservative online weighting and smooth cycles."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import fmean

from . import adaptation, diagnostics, research, school

SEEDS = range(74100, 74116)
CHOICE = ("regime", "context", "confidence")
KEY = "+".join(CHOICE)


class Cycle:
    """Track phase on a triangle wave. Unknown period, phase and direction."""

    def __init__(self):
        self.rates = [[.15 + .7*abs(i-20)/20 for i in range(40)] for _ in range(4)]
        self.weights = [[1/160]*40 for _ in self.rates]
        self.steps = [4, 6, 8, 12]
        self.t = 0

    def predict(self):
        return sum(w*p for ws, ps in zip(self.weights, self.rates) for w, p in zip(ws, ps))

    def update(self, bit):
        self.t += 1
        for ws, ps, step in zip(self.weights, self.rates, self.steps):
            if bit is not None:
                for i, p in enumerate(ps):
                    ws[i] *= p if bit else 1-p
            if self.t % step == 0:
                ws.insert(0, ws.pop())
        total = sum(map(sum, self.weights))
        for ws in self.weights:
            for i, w in enumerate(ws):
                ws[i] = .9999*w/total + .0001/160


class Blend:
    """Predictive likelihood weights. The default retains 90% initial mass."""

    def __init__(self, weights):
        self.weights = weights

    def predict(self, ps):
        return sum(w*p for w, p in zip(self.weights, ps, strict=True))

    def update(self, ps, y):
        post = [w*(p if y else 1-p) for w, p in zip(self.weights, ps, strict=True)]
        total = sum(post)
        self.weights = [w/total for w in post]


def trial(job):
    name, seed, bank = job
    bits, truth = research.simulate(name, seed)
    cycle = Cycle()
    for bit in bits[:800]:
        cycle.update(bit)
    mix = Blend([.90, .08, .02])
    memory = Blend([.90, .10])
    indices, forecasts = [], {}
    for t, row, sources, accepted in adaptation.forecast(bits, [CHOICE], bank):
        bit = bits[t]
        ps = [row["base"], row[KEY], cycle.predict()]
        pair = [row["base"], row["transfer"]]
        values = dict(base=ps[0], challenger=ps[1], conservative=mix.predict(ps),
                      transfer=pair[1], guarded=memory.predict(pair))
        if bit is not None:
            indices.append(t)
            for key, p in values.items():
                forecasts.setdefault(key, []).append(p)
            mix.update(ps, bit)
            memory.update(pair, bit)
        cycle.update(bit)
    outcomes = "".join(str(bits[t]) for t in indices)
    oracle = [truth[t] for t in indices]
    scores = {k: diagnostics.score(ps, outcomes, oracle) for k, ps in forecasts.items()}
    return dict(name=name, seed=seed, sources=sources, accepted=accepted,
                bits=bits, indices=indices, outcomes=outcomes, oracle=oracle,
                forecasts=forecasts, scores=scores)


def run(parent, folder):
    bank = json.loads((parent/"practice.json").read_text())
    if bank != list(research.practice()):
        raise ValueError("practice snapshot mismatch")
    folder.mkdir(parents=True)
    research.save(folder/"plan.json", dict(parent=str(parent), seeds=list(SEEDS),
                  code=school.fingerprint(sys.modules[__name__], adaptation, research),
                  tasks=research.TASKS, choice=CHOICE))
    jobs = ((name, seed, bank) for name in research.TASKS for seed in SEEDS)
    with ProcessPoolExecutor(2) as pool, (folder/"exam.jsonl").open("x") as f:
        rows = []
        for row in pool.map(trial, jobs):
            print(json.dumps(row, allow_nan=False), file=f)
            rows.append(row)
    report = research.summarize(rows, "conservative")
    research.save(folder/"report.json", report)
    for k in rows[0]["scores"]:
        print(k, fmean(r["scores"][k]["brier"] for r in rows))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
