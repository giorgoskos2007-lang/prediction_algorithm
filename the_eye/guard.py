"""Optional prequential comparison of two complete engines with equal initial mass."""

from collections import defaultdict
from hashlib import sha256
from itertools import chain
from math import exp, log
from pathlib import Path
from statistics import fmean

from . import diagnostics, exam, history, school


class Guard:
    """Combine two forecasts, then reveal one outcome. No access to either model."""

    def __init__(self):
        self.log_weights = (0., 0.)
        self.pending = None

    def predict(self, current, previous):
        if self.pending is not None:
            raise ValueError("update with the pending outcome first")
        ps = (current, previous)
        if any(type(p) not in (int, float) or not 0 <= p <= 1 for p in ps):
            raise ValueError("expected probabilities in [0,1]")
        self.pending = [
            [w - 2*(p-y)**2 for w, p in zip(self.log_weights, ps)]
            for y in (0, 1)
        ]
        # Only the ratio matters. The largest log weight is always zero.
        g0, g1 = (sum(map(exp, updated)) for updated in self.pending)
        return min(1., max(0., 0.5 + log(g1/g0)/4))

    def update(self, y):
        if self.pending is None or type(y) is not int or y not in (0, 1):
            raise ValueError("predict first, then provide one binary outcome")
        updated = self.pending[y]
        peak = max(updated)
        self.log_weights = tuple(w - peak for w in updated)
        self.pending = None


def combine(current, previous, outcomes):
    guard = Guard()
    forecasts = []
    for p, q, y in zip(current, previous, outcomes, strict=True):
        forecasts.append(guard.predict(p, q))
        guard.update(int(y))
    return forecasts


def _comparison(rows):
    by_seed = defaultdict(list)
    for row in rows:
        by_seed[row["seed"]].append(row["scores"])
    result = {}
    for method in ("guard", "current", "previous"):
        result[method] = {}
        for metric in exam.METRICS:
            loss = fmean(r["scores"][method][metric] for r in rows)
            gains = [fmean(s[method][metric] - s["guard"][metric] for s in group)
                     for group in by_seed.values()]
            result[method][metric] = dict(loss=loss, gain=diagnostics.paired(gains))
    return result


def analyze(record):
    spec = record["protocol"]
    if spec["mode"] != "fundamentals":
        raise ValueError("guard requires a fundamentals exam batch")
    history.summary(record)  # Check the locked scores and sample membership first.
    n = spec["plan"]["size"] // 5
    bound = log(2)/(2*n)
    per_world = defaultdict(list)
    trials = []
    for t in record["trials"]:
        targets = t["observations"][t["test_start"]:]
        if len(targets) != n:
            raise ValueError("unexpected test length")
        predictions = combine(t["forecasts"], t["alternatives"]["previous"], targets)
        scores = dict(guard=diagnostics.score(predictions, targets, t["oracle"]),
                      current=t["metrics"][t["selected"]], previous=t["metrics"]["previous"])
        excess = scores["guard"]["brier"] - min(scores[k]["brier"] for k in ("current", "previous"))
        if excess > bound + 1e-12:
            raise ValueError("two-engine guard violated its cumulative loss bound")
        row = dict(scenario=t["scenario"], seed=t["seed"], scores=scores,
                   forecasts=predictions, excess=excess)
        trials.append(row)
        per_world[t["scenario"]].append((row, targets, t["oracle"]))

    results = {}
    for name, group in per_world.items():
        rows, targets, truth = zip(*group)
        probabilities = list(chain.from_iterable(r["forecasts"] for r in rows))
        bins = diagnostics.calibration(probabilities, "".join(targets),
                                       list(chain.from_iterable(truth)), alpha=0.05/len(per_world))
        results[name] = dict(comparison=_comparison(rows), calibration=bins,
                             warnings=sum(b["flagged"] for b in bins))
    return dict(batch=record["id"], protocol=spec, rule="equal-initial-mass binary Brier AA",
                guard_engine=sha256(Path(__file__).read_bytes()).hexdigest(),
                dependencies=school.fingerprint(diagnostics, exam), bound=bound,
                largest_excess=max(r["excess"] for r in trials), overall=_comparison(trials),
                results=results, trials=trials)
