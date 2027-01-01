"""Simulate one-step binary tasks with known probabilities given the visible past."""

from random import Random

VERSION = "worlds-v1"

DESCRIPTIONS = {
    "noise": "Independent fair draws.",
    "biased": "Independent draws with a 73% chance of one.",
    "rare": "Independent draws with a 1% chance of one.",
    "repeat": "The last bit repeats with probability 80%.",
    "xor": "The next bit matches the XOR of the last two bits 80% of the time.",
    "delay": "The bit seven steps back recurs with probability 72%.",
    "seasonal": "The probability follows a seven-step cycle.",
    "weak": "The last bit repeats with probability 54%.",
    "switch": "Repeat and flip regimes alternate every 200 positions.",
    "irregular": "A hidden regime switches between favoring repeats and flips.",
    "drift": "The probability gradually rises and falls between 15% and 85%.",
    "return": "Repeat and flip regimes recur with intervening stretches of noise.",
    "hidden": "A hidden state switches between low and high event rates.",
    "corrupted": "A noisy XOR process is observed with additional recording errors.",
    "interaction": "The bit two steps back determines which lag predicts the next bit.",
    "reversal": "An 80% repeat process becomes an 80% flip process at the test boundary.",
}
SCENARIOS = tuple(DESCRIPTIONS)
_IID = {"noise": 0.5, "biased": 0.73, "rare": 0.01}
_WEEK = (0.12, 0.27, 0.52, 0.75, 0.84, 0.65, 0.35)


def _visible(name: str, bits: list[int], size: int) -> float:
    t = len(bits)
    if name in _IID:
        return _IID[name]
    if name == "seasonal":
        return _WEEK[t % 7]
    if name == "drift":
        return 0.15 + 0.70 * (1 - abs(t % 400 - 200) / 200)
    if name == "xor":
        return 0.5 if t < 2 else (0.8 if bits[-1] ^ bits[-2] else 0.2)
    if name == "delay":
        return 0.5 if t < 7 else (0.72 if bits[-7] else 0.28)
    if name == "interaction":
        if t < 5:
            return 0.5
        lag = 1 if bits[-2] else 5
        return 0.8 if bits[-lag] else 0.2
    if not bits:
        return 0.5
    repeat = 0.8
    if name == "weak":
        repeat = 0.54
    elif name == "switch" and (t // 200) % 2:
        repeat = 0.2
    elif name == "reversal" and t >= 4 * size // 5:
        repeat = 0.2
    elif name == "return":
        repeat = (0.8, 0.5, 0.2, 0.5)[(t // 96) % 4]
    return repeat if bits[-1] else 1 - repeat


def _corrupted_prior(weights: list[float]) -> list[float]:
    """Advance the posterior on clean bit pairs 00, 01, 10, 11 via noisy XOR."""
    a, b, c, d = weights
    return [0.9*a + 0.1*c, 0.1*a + 0.9*c, 0.1*b + 0.9*d, 0.9*b + 0.1*d]


def simulate(scenario: str, size: int, seed: int) -> tuple[str, list[float]]:
    """Return bits and P(bit[t]=1 | bits[:t]). Only bits may reach a learner."""
    if scenario not in DESCRIPTIONS:
        raise ValueError("unknown fundamentals scenario")
    if type(size) is not int or size < 1 or type(seed) is not int or seed < 0:
        raise ValueError("expected positive integer size and nonnegative integer seed")
    rng = Random(f"{VERSION}/{scenario}/{seed}")
    bits, probabilities = [], []
    high = 0.5
    pairs = [0.25] * 4
    for t in range(size):
        if scenario == "hidden":
            low_rate, high_rate, hazard = 0.1, 0.7, 0.04
            p = low_rate * (1 - high) + high_rate * high
        elif scenario == "irregular":
            # 'high' is the probability of the repeat regime before seeing bit t.
            hazard = 0.01
            if t == 0:
                low_rate = high_rate = 0.5
            else:
                low_rate, high_rate = (0.2, 0.8) if bits[-1] else (0.8, 0.2)
            p = low_rate * (1 - high) + high_rate * high
        elif scenario == "corrupted":
            if t:
                pairs = _corrupted_prior(pairs)
            p = 0.1 * (pairs[0] + pairs[2]) + 0.9 * (pairs[1] + pairs[3])
        else:
            p = _visible(scenario, bits, size)

        # Sample directly from the marginal conditional law, then filter the state.
        probabilities.append(p)
        outcome = int(rng.random() < p)
        bits.append(outcome)
        if scenario in ("hidden", "irregular"):
            posterior = high * (high_rate if outcome else 1 - high_rate) / (p if outcome else 1 - p)
            high = hazard + (1 - 2*hazard) * posterior
        elif scenario == "corrupted":
            weights = [w * (0.9 if i % 2 == outcome else 0.1) for i, w in enumerate(pairs)]
            total = sum(weights)
            pairs = [w / total for w in weights]
    return "".join(map(str, bits)), probabilities
