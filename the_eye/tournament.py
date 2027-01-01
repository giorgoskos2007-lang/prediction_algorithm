"""Compare online policies on paired one-step forecasts. No simulator inputs here."""

from .adaptation import Challenger, retrieve
from .followup import Blend, CHOICE, Cycle
from .learner import Learner
from .patterns import MASKS, select
from .selector import Selector
from .transfer import Transfer


def stream(bits, bank):
    if len(bits) != 1000:
        raise ValueError("expected 1000 positions")
    base, challenger, cycle = Learner(), Challenger(), Cycle()
    gate, selector = Transfer(), Selector()
    protected = Blend([.95, .05])
    validation = []
    for t, y in enumerate(bits):
        if t == 400:
            prefix = [b for b in bits[:400] if b is not None]
            prior, sources = retrieve(prefix, bank, cutoff=1)
            borrowed = Learner(prior)
            for bit in prefix:
                borrowed.update(bit)
        p = base.predict()
        forecasts = challenger.predict(p)
        q = challenger.mix(forecasts, CHOICE)
        if 600 <= t < 800:
            validation.append(p)
        if t == 800:
            winner, scores, history = select(bits[:800], validation)
            audit = dict(sources=sources, validation=scores,
                         winner=winner[0] if winner else None,
                         memory_before=gate.explain())
        if y is not None:
            if t >= 400:
                raw = borrowed.predict()
                memory = gate.predict(p, raw)
            if t >= 800:
                pattern = p if winner is None else winner[1].get(history & MASKS[winner[0]], .5)
                dynamic = selector.predict(dict(base=p, challenger=q, cycle=cycle.predict(),
                                                transfer=memory))
                pair = [dynamic, pattern]
                row = dict(base=p, challenger=q, transfer=raw, selective=memory,
                           dynamic=dynamic, pattern=pattern, combined=protected.predict(pair))
                yield t, row, audit, selector.explain(), gate.explain()
                protected.update(pair, y)
                selector.update(y)
                history = ((history << 1) | y) & 1023
            if t >= 400:
                gate.update(y)
                borrowed.update(y)
            challenger.update(y, forecasts)
            base.update(y)
        cycle.update(y)
