"""Frozen synthetic generalization families, independent of all forecasters."""

from math import tanh
from random import Random

VERSION = "blind-worlds-v1"
SIZE = 1000
TASKS = ("signed_vote", "even_split", "random_rate", "phase_table",
         "smooth_step", "balance")


def parameters(name: str, seed: int) -> dict:
    """Draw the fixed environment separately from the outcome innovations."""
    if name not in TASKS or type(seed) is not int or seed < 0:
        raise ValueError("expected a blind family and a nonnegative integer seed")
    rng = Random(f"{VERSION}/{name}/{seed}/parameters")
    if name == "signed_vote":
        return dict(lags=rng.sample(range(1, 16), 5),
                    flips=[rng.randrange(2) for _ in range(5)],
                    error=rng.uniform(.09, .24))
    if name == "even_split":
        return dict(lags=rng.sample(range(1, 13), 4), invert=rng.randrange(2),
                    error=rng.uniform(.08, .22))
    if name == "random_rate":
        return dict(rate=rng.uniform(.035, .965))
    if name == "phase_table":
        return dict(table=[rng.uniform(.08, .92) for _ in range(rng.randint(9, 23))])
    if name == "smooth_step":
        return dict(center=rng.randint(490, 935), width=rng.randint(28, 140),
                    direction=rng.choice((-1, 1)), height=rng.uniform(.19, .40))
    return dict(window=rng.randint(5, 21), strength=rng.uniform(.3, 1.15))


def _probability(name, params, bits):
    t = len(bits)
    if name in ("signed_vote", "even_split"):
        if t < max(params["lags"]):
            return .5
        inputs = [bits[-i] for i in params["lags"]]
        if name == "signed_vote":
            favored = sum(y ^ f for y, f in zip(inputs, params["flips"])) >= 3
        else:
            favored = (sum(inputs) == 2) ^ params["invert"]
        return 1-params["error"] if favored else params["error"]
    if name == "random_rate":
        return params["rate"]
    if name == "phase_table":
        table = params["table"]
        return table[t % len(table)]
    if name == "smooth_step":
        x = (t-params["center"])/params["width"]
        return .5 + params["direction"]*params["height"]*tanh(x)
    window = bits[-params["window"]:]
    imbalance = 2*sum(window)-len(window)
    return .5 - .42*tanh(params["strength"]*imbalance)


def simulate(name: str, seed: int) -> tuple[list[int], list[float]]:
    """Return outcomes and P(Y_t=1 | fixed environment, observed past)."""
    params = parameters(name, seed)
    rng = Random(f"{VERSION}/{name}/{seed}/innovations")
    bits, truth = [], []
    for _ in range(SIZE):
        p = _probability(name, params, bits)
        truth.append(p)
        bits.append(int(rng.random() < p))
    return bits, truth
