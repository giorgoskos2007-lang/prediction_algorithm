"""Generate bounded lag tables from a training prefix, rank on later cases."""

from itertools import combinations

LAGS = tuple(combinations(range(1, 11), 3))
MASKS = tuple(sum(1 << (i-1) for i in triple) for triple in LAGS)


def select(prefix, benchmark):
    """Fit on 600 positions, rank on 200 more. Test outcomes are inaccessible."""
    if len(prefix) != 800 or len(benchmark) != 200:
        raise ValueError("expected 800 observations and 200 validation predictions")
    cases = []
    history = n = 0
    for t, y in enumerate(prefix):
        if y is None:
            continue
        if n >= 10:
            cases.append((t, history, y))
        history = ((history << 1) | y) & 1023
        n += 1
    train = [(h, y) for t, h, y in cases if t < 600]
    valid = [(h, y, benchmark[t-600]) for t, h, y in cases if t >= 600]
    if not valid or not train:
        raise ValueError("insufficient observations")
    best = sum((p-y)**2 for _, y, p in valid) / len(valid)
    scores = {"base": best}
    winner = None
    for i, mask in enumerate(MASKS):
        counts = {}
        for h, y in train:
            key = h & mask
            pair = counts.get(key)
            if pair is None:
                pair = counts[key] = [1, 1]
            pair[y] += 1
        table = {k: b/(a+b) for k, (a, b) in counts.items()}
        score = sum((table.get(h & mask, .5)-y)**2 for h, y, _ in valid) / len(valid)
        scores[str(i)] = score
        if score < best:
            best, winner = score, (i, table)
    return winner, scores, history
