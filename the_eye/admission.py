"""One fixed follow-up rule for admitting a formula before any test observations."""


def admit(search):
    selected = search["selected"]
    if selected[0] not in ("majority", "parity", "if"):
        return False
    losses = {tuple(r["spec"]): r["validation"] for r in search["trials"]}
    simple = min(v for spec, v in losses.items() if spec[0] in ("lag", "rate"))
    return losses[tuple(selected)] + .01 < simple
