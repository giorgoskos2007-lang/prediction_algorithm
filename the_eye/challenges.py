"""Simulated one-step challenges with conditional laws based on visible history."""

from math import sin, tau
from random import Random

VERSION = "challenges-v1"
SIZE = 1000
TASKS = ("late_flip", "sweep", "majority", "near_fair", "infrequent")
_CONTROLS = {"near_fair": .48, "infrequent": .06}


def flip_time(bits: list[int]) -> int:
    """The first seven fair draws choose an offset, least significant bit first."""
    if len(bits) < 7 or any(type(y) is not int or y not in (0, 1) for y in bits[:7]):
        raise ValueError("the first seven observations must be binary")
    return 832 + sum(y << i for i, y in enumerate(bits[:7]))


def simulate(name: str, seed: int) -> tuple[list[int], list[float]]:
    """Return observed bits and P(Y_t=1 | Y_0,...,Y_{t-1}) for each position."""
    if name not in TASKS:
        raise ValueError("unknown challenge")
    if type(seed) is not int or seed < 0:
        raise ValueError("expected a nonnegative integer seed")
    rng = Random(f"{VERSION}/{name}/{seed}")
    bits, truth = [], []
    for t in range(SIZE):
        if name in _CONTROLS:
            p = _CONTROLS[name]
        elif name == "sweep":
            p = .5 + .38 * sin(tau * (t / 367 + t*t / 240000))
        elif name == "majority":
            if t < 9:
                p = .5
            else:
                p = .83 if bits[-1] + bits[-4] + bits[-9] >= 2 else .17
        elif t < 7:
            p = .5
        else:
            if t == 7:
                switch = flip_time(bits)
            favored = bits[-1] ^ int(t >= switch)
            p = .84 if favored else .16
        truth.append(p)
        bits.append(int(rng.random() < p))
    return bits, truth
