"""Fit an expert prior from independent practice streams, then freeze it."""

import json
from hashlib import sha256
from math import exp, fsum, log
from pathlib import Path
from statistics import fmean

from . import learner, worlds
from .diagnostics import paired

PRACTICE = ("noise", "biased", "rare", "repeat", "xor", "delay", "seasonal", "switch")
TRAIN = range(2000, 2012)
VALIDATE = range(2100, 2112)
SIZE = 1000
BLOCK = 100
STRIDE = 4
RULE = ("Prefer learned weights only when mean validation Brier gain exceeds one "
        "paired seed SE and mean validation log loss does not increase.")
PROFILE = Path(__file__).with_name("foundation.json")


def fingerprint(*modules):
    return {m.__name__: sha256(Path(m.__file__).read_bytes()).hexdigest() for m in modules}


def _log_prob(p, y):
    return log(max(1e-12, p if y else 1 - p))


def block_scores(bits):
    """Expert log likelihoods from evenly sampled pre-outcome predictions."""
    model = learner.Learner()
    for i, bit in enumerate(bits):
        if i % BLOCK == 0:
            totals = {}
        if i % STRIDE == 0:
            for expert in model.explain()["experts"]:
                name = expert["name"]
                value = _log_prob(expert["probability"], int(bit))
                totals[name] = totals.get(name, 0.) + value
        model.update(int(bit))
        if (i + 1) % BLOCK == 0:
            yield totals


def fit_prior(blocks, initial):
    """Regularized EM on block likelihoods. One latent expert per practice block."""
    weights = initial.copy()
    likelihoods = []
    for block in blocks:
        peak = max(block.values())
        likelihoods.append({k: exp(block[k] - peak) for k in initial})
    if not likelihoods:
        raise ValueError("no complete practice blocks")
    for _ in range(20):
        counts = {k: 0. for k in initial}
        for row in likelihoods:
            mass = {k: w * row[k] for k, w in weights.items()}
            total = fsum(mass.values())
            for k, value in mass.items():
                counts[k] += value / total
        weights = {k: 0.2 * initial[k] + 0.8 * counts[k] / len(likelihoods)
                   for k in initial}
    return weights


def validate(bits, prior):
    model = learner.Learner(prior=prior)
    brier, loss = [], []
    for i, bit in enumerate(bits):
        y = int(bit)
        if i >= len(bits) * 3 // 5:
            p = model.predict()
            brier.append((p - y) ** 2)
            loss.append(-_log_prob(p, y))
        model.update(y)
    return dict(brier=fmean(brier), log_loss=fmean(loss))


def choose(rows):
    # Repeated scenarios within a seed form one unit of comparison.
    by_seed = {}
    for row in rows:
        by_seed.setdefault(row["seed"], []).append(row)
    result = {}
    for metric in ("brier", "log_loss"):
        result[metric] = paired([
            fmean(r["default"][metric] - r["learned"][metric] for r in group)
            for group in by_seed.values()
        ])
    gain = result["brier"]
    use = gain["mean"] > gain["se"] and result["log_loss"]["mean"] >= 0
    return ("learned" if use else "default"), result


def train():
    initial = {e["name"]: e["weight"] for e in learner.Learner().explain()["experts"]}
    blocks = []
    for seed in TRAIN:
        for name in PRACTICE:
            bits, _ = worlds.simulate(name, SIZE, seed)
            blocks.extend(block_scores(bits))
    prior = fit_prior(blocks, initial)
    rows = []
    for seed in VALIDATE:
        for name in PRACTICE:
            bits, _ = worlds.simulate(name, SIZE, seed)
            rows.append(dict(scenario=name, seed=seed, default=validate(bits, None),
                             learned=validate(bits, prior)))
    selected, gains = choose(rows)
    return dict(source=worlds.VERSION, scenarios=list(PRACTICE), size=SIZE,
                train=list(TRAIN), validation=list(VALIDATE), block=BLOCK, stride=STRIDE,
                candidates={"default": initial, "learned": prior}, rule=RULE,
                selected=selected, gains=gains, scores=rows, engine=fingerprint(learner, worlds))


def load():
    data = json.loads(PROFILE.read_text(encoding="utf-8"))
    if data["engine"] != fingerprint(learner, worlds):
        raise ValueError("practice profile and engine differ, rerun practice before testing")
    if (data["selected"], data["gains"]) != choose(data["scores"]):
        raise ValueError("inconsistent validation selection")
    return data


def forecast(bits: str):
    """Return a single next-bit estimate from the locked learner."""
    if set(bits) - {"0", "1"}:
        raise ValueError("expected only zero and one")
    profile = load()
    selected = profile["selected"]
    prior = profile["candidates"][selected] if selected == "learned" else None
    model = learner.Learner(prior=prior)
    for bit in bits:
        model.update(int(bit))
    return model.explain()
