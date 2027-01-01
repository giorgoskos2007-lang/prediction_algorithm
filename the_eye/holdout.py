"""Fresh binary stress tests. Only observed prefixes reach predictors."""
from random import Random

VERSION = "holdout-v1"
SIZE = 1000
TASKS = ("renewal", "feedback", "remote_gate", "rare_burst")


def simulate(name: str, seed: int) -> tuple[list[int], list[float]]:
    """Return draws and their exact probabilities given the visible past."""
    if name not in TASKS or type(seed) is not int or seed < 0:
        raise ValueError("expected a holdout name and a nonnegative integer seed")
    rng = Random(f"{VERSION}/{name}/{seed}")
    bits, truth = [], []
    run = 0
    rate = .5
    for t in range(SIZE):
        if name == "renewal":
            p = .5
            if run:
                change = .05 if run <= 2 else (.32 if run <= 5 else .91)
                p = 1 - change if bits[-1] else change
        elif name == "feedback":
            p = rate
        elif name == "remote_gate":
            p = .5
            if t >= 23:
                favored = bits[-23] ^ (bits[-3] & bits[-12])
                p = .86 if favored else .14
        else:
            baseline = (.008, .035, .012)[(t // 127) % 3]
            p = baseline + (.18 if any(bits[-4:]) else 0)
        truth.append(p)
        y = int(rng.random() < p)
        if name == "renewal":
            run = run + 1 if run and bits[-1] == y else 1
        elif name == "feedback":
            rate = .80*rate + .16*y + .02
        bits.append(y)
    return bits, truth
