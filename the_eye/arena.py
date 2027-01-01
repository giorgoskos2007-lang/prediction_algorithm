"""Generate predictions and attributions independently from scoring and storage."""

from math import exp, fsum, log

from . import formulas, library, tournament
from .context_tree import Tree

PRIOR = {"combined": .80, "tree": .08, "formula": .08, "library": .04}


class Portfolio:
    """Static paths, aggregated with the binary squared-loss substitution."""

    def __init__(self, masses):
        if not masses or any(not 0 < w <= 1 for w in masses.values()):
            raise ValueError("invalid masses")
        total = fsum(masses.values())
        self.mass = {k: w/total for k, w in masses.items()}

    def predict(self, ps):
        terms = [(w, ps[k]) for k, w in self.mass.items()]
        a = fsum(w*exp(-2*p*p) for w, p in terms)
        b = fsum(w*exp(-2*(1-p)**2) for w, p in terms)
        return min(1., max(0., .5 + log(b/a)/4))

    def update(self, ps, y):
        post = {k: w*exp(-2*(ps[k]-y)**2) for k, w in self.mass.items()}
        scale = fsum(post.values())
        self.mass = {k: w/scale for k, w in post.items()}


def evaluate(bits, practice, bank):
    """Only observed integer bits enter fitting. Skip missing outcomes."""
    prefix = [y for y in bits[:800] if y is not None]
    tree = Tree()
    for y in prefix:
        tree.update(y)
    formula, search = formulas.fit(prefix)
    knowledge, retrieval = library.fit(prefix, bank)
    empty, _ = library.fit(prefix, library.build({}))
    agents = {"tree": tree, "formula": formula, "library": knowledge, "empty": empty}
    portfolios = {"portfolio": Portfolio(PRIOR)}
    for k in ("formula", "tree", "library"):
        portfolios["with_"+k] = Portfolio({"combined": .8, k: .2})
    forecasts, indices, trace = {}, [], []
    for t, previous, *_ in tournament.stream(bits, practice):
        ps = {k: previous[k] for k in ("base", "combined")}
        ps.update({k: agent.predict() for k, agent in agents.items()})
        for name, mix in portfolios.items():
            ps[name] = mix.predict(ps)
        trace.append(dict(mass=portfolios["portfolio"].mass,
                          spread=max(ps[k] for k in PRIOR)-min(ps[k] for k in PRIOR)))
        indices.append(t)
        for k, p in ps.items():
            forecasts.setdefault(k, []).append(p)
        y = bits[t]
        for mix in portfolios.values():
            mix.update(ps, y)
        for agent in agents.values():
            agent.update(y)
    return dict(search=search, retrieval=retrieval, indices=indices, forecasts=forecasts, trace=trace)
