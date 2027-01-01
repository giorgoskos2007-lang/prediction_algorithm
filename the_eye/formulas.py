"""Finite evolution of Boolean lag expressions. No evaluator or model imports."""

from itertools import combinations

LAG = 16
PARENTS = 4
# Rate, all single lags and pair parity, then at most three mutations per
# new lag per parent. Symmetries can reduce the actual count.
LIMIT = 1 + LAG + LAG*(LAG-1)//2 + PARENTS*(LAG-2)*3
ARITY = {"rate": 0, "lag": 1, "xor": 2, "majority": 3, "parity": 3, "if": 3}


def validate(spec):
    """The entire language is a name followed by distinct positive lag indices."""
    if (type(spec) is not tuple or not spec or type(spec[0]) is not str
            or ARITY.get(spec[0]) != len(spec)-1
            or any(type(i) is not int or not 1 <= i <= LAG for i in spec[1:])
            or len(set(spec[1:])) != len(spec)-1):
        raise ValueError("invalid formula")


def _expression(spec, columns):
    # Same Boolean operations on one observed bit or on packed training rows.
    op, *lags = spec
    if op == "rate":
        return 0
    values = [columns[i] for i in lags]
    if op == "lag":
        return values[0]
    if op == "xor":
        return values[0] ^ values[1]
    a, b, c = values
    if op == "majority":
        return (a & b) | (a & c) | (b & c)
    if op == "parity":
        return a ^ b ^ c
    return (a & b) | (~a & c)


def _counts(key, target, mask):
    """Counts of [zeros, ones] for false and true rows respectively."""
    rows = key & mask
    n = rows.bit_count()
    yes = (rows & target).bit_count()
    others = (mask & target).bit_count() - yes
    return [[mask.bit_count()-n-others, others], [n-yes, yes]]


def _prob(pair):
    return (pair[1]+1) / (sum(pair)+2)


def _loss(train, cases):
    error = 0.
    for pair, (zeros, ones) in zip(train, cases):
        p = _prob(pair)
        error += zeros*p*p + ones*(1-p)**2
    return error / sum(map(sum, cases))


class Model:
    def __init__(self, spec, counts, bits):
        validate(spec)
        self.spec = spec
        self.counts = counts
        self.history = [0] + bits[:-LAG-1:-1]

    def predict(self) -> float:
        return _prob(self.counts[_expression(self.spec, self.history)])

    def update(self, bit: int):
        if type(bit) is not int or bit not in (0, 1):
            raise ValueError("expected one observed bit")
        self.counts[_expression(self.spec, self.history)][bit] += 1
        self.history[1:] = [bit] + self.history[1:-1]


def _children(parents):
    for a, b in parents:
        for c in range(1, LAG+1):
            if c in (a, b):
                continue
            triple = sorted((a, b, c))
            yield ("majority", *triple)
            yield ("parity", *triple)
            yield ("if", c, a, b)


def fit(bits: list[int]) -> tuple[Model, dict]:
    """Accept an observed prefix only. Never pass reserved targets here."""
    if (type(bits) is not list or not 64 <= len(bits) <= 4096
            or any(type(y) is not int or y not in (0, 1) for y in bits)):
        raise ValueError("expected 64 to 4096 observed integer bits")
    split = 3*len(bits)//4
    # Bit t stores observation t, so left shift i exposes observation t-i.
    target = int("".join(map(str, reversed(bits))), 2)
    cols = [target << i for i in range(LAG+1)]
    train = (1 << split) - (1 << LAG)
    valid = (1 << len(bits)) - (1 << split)
    records = {}

    def evaluate(spec):
        validate(spec)
        if spec in records:
            return
        if len(records) >= LIMIT:
            raise RuntimeError("formula search exhausted its budget")
        key = _expression(spec, cols)
        counts = _counts(key, target, train)
        records[spec] = dict(spec=list(spec), training=_loss(counts, counts),
                             validation=_loss(counts, _counts(key, target, valid)))

    evaluate(("rate",))
    for i in range(1, LAG+1):
        evaluate(("lag", i))
    pairs = list(combinations(range(1, LAG+1), 2))
    for a, b in pairs:
        evaluate(("xor", a, b))

    def risk(spec):
        return records[spec]["training"]

    # Two parents capture joint effects, the others strong marginal effects.
    ranked = sorted(pairs, key=lambda ab: risk(("xor", *ab)))
    marginal = sorted(pairs, key=lambda ab: sum(risk(("lag", i)) for i in ab))
    parents = list(dict.fromkeys(ranked[:2] + marginal))[:PARENTS]
    for child in _children(parents):
        evaluate(child)

    # Validation breaks the tie between discovery finalists, not the entire
    # population. Keep the constant rate as a compulsory comparator.
    finalists = [("rate",)] + sorted(list(records)[1:], key=risk)[:8]
    winner = min(finalists, key=lambda s: (records[s]["validation"], len(s), s))
    counts = _counts(_expression(winner, cols), target, train | valid)
    audit = dict(version="formulas-v1", split=split, size=len(bits), limit=LIMIT,
                 parents=[list(pair) for pair in parents], trials=list(records.values()),
                 finalists=[list(s) for s in finalists], selected=list(winner),
                 rule="lowest validation Brier, ties by arity then lexical order",
                 stop="two generations complete")
    return Model(winner, counts, bits), audit
