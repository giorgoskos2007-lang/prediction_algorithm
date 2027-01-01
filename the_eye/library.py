"""Chronological transfer of lag hypotheses between binary simulations."""

from collections import deque
from hashlib import sha256
from itertools import combinations
from math import sqrt

VERSION = "lag-library-v1"
RULES = tuple((k,) for k in range(1, 17)) + tuple(combinations(range(1, 9), 2))
WARMUP = 16
CUTOFF = 1


def _identity(bits):
    if len(bits) < 100 or any(type(y) is not int or y not in (0, 1) for y in bits):
        raise ValueError("expected at least 100 observed integer bits")
    return sha256(bytes(bits[:60])).hexdigest()


def _key(bits, t, lags):
    if not lags:
        return 0
    value = bits[t-lags[0]]
    return value if len(lags) == 1 else value ^ bits[t-lags[1]]


def _counts(bits, end, lags):
    cells = [[.5, .5], [.5, .5]]
    for t in range(WARMUP, end):
        cells[_key(bits, t, lags)][bits[t]] += 1
    return cells


def _rates(cells):
    return [ones/(zeros+ones) for zeros, ones in cells]


def _losses(bits, start, end, lags, rates):
    return [(bits[t]-rates[_key(bits, t, lags)])**2 for t in range(start, end)]


def _screen(bits, rules):
    """Choose one hypothesis on discovery data and check it on later cases."""
    split = 3*len(bits)//5
    results = []
    for lags in [(), *rules]:
        rates = _rates(_counts(bits, split, lags))
        losses = _losses(bits, WARMUP, split, lags, rates)
        results.append(dict(lags=list(lags), brier=sum(losses)/len(losses), rates=rates))
    audit = dict(candidates=results, split=split, accepted=False, selected=[], validation=None)
    if not rules:
        return audit
    best = min(results[1:], key=lambda row: row["brier"])
    baseline = _losses(bits, split, len(bits), (), results[0]["rates"])
    trial = _losses(bits, split, len(bits), best["lags"], best["rates"])
    n = len(trial)
    gains = [p-q for p, q in zip(baseline, trial)]
    gain = sum(gains)/n
    spread = sqrt(sum((d-gain)**2 for d in gains)/(n*(n-1)))
    threshold = max(.001, 2*spread)
    audit["validation"] = dict(lags=best["lags"], count=n, baseline=sum(baseline)/n,
                               candidate=sum(trial)/n, gain=gain, threshold=threshold)
    if gain > threshold and best["brier"] < results[0]["brier"]:
        audit.update(accepted=True, selected=best["lags"])
    return audit


def build(examples: dict[str, list[int]]) -> dict:
    """Return a JSON snapshot. Keep failed tests and duplicates for audit."""
    records = []
    for source, bits in sorted(examples.items()):
        if not isinstance(source, str) or not source:
            raise ValueError("expected a nonempty source identifier")
        records.append(dict(source=source, available=0, prefix=_identity(bits),
                            count=len(bits), **_screen(bits, RULES)))
    return dict(version=VERSION, records=records)


class _Model:
    def __init__(self, bits, lags):
        self.lags = tuple(lags)
        self.cells = _counts(bits, len(bits), self.lags)
        self.history = deque(bits[-WARMUP:], maxlen=WARMUP)

    def predict(self) -> float:
        zeros, ones = self.cells[_key(self.history, WARMUP, self.lags)]
        return ones/(zeros+ones)

    def update(self, bit):
        if type(bit) is not int or bit not in (0, 1):
            raise ValueError("expected an observed integer bit")
        self.cells[_key(self.history, WARMUP, self.lags)][bit] += 1
        self.history.append(bit)


def fit(bits: list[int], bank: dict):
    """Return a target-only online estimator plus a JSON selection record."""
    target = _identity(bits)
    if bank["version"] != VERSION:
        raise ValueError("unknown lag library version")
    prior = [row for row in bank["records"] if row["available"] < CUTOFF]
    seen, excluded, sources = set(), [], {}
    for row in sorted(prior, key=lambda r: (r["available"], r["source"])):
        prefix = row["prefix"]
        if prefix == target or prefix in seen:
            reason = "target" if prefix == target else "duplicate"
            excluded.append(dict(source=row["source"], reason=reason))
            continue
        seen.add(prefix)
        if row["accepted"]:
            lags = tuple(row["selected"])
            if lags not in RULES:
                raise ValueError("unapproved lag rule")
            sources.setdefault(lags, []).append(row["source"])
    rules = sorted(sources, key=lambda rule: (len(rule), rule))
    audit = _screen(bits, rules)
    audit.update(cutoff=CUTOFF, excluded=excluded,
                 sources=[dict(lags=list(rule), ids=sources[rule]) for rule in rules])
    return _Model(bits, audit["selected"]), audit
