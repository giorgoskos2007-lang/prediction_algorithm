"""Read-only evidence audit for the simulated sources. Never feeds the models."""

import json
from contextlib import closing
from datetime import datetime
from pathlib import Path

from . import history


def evidence(path: Path, reserved: int, before: str):
    """Exclude the entire reserved family, including renamed copies of a stream."""
    cutoff = datetime.strptime(before, "%Y-%m-%dT%H:%M:%SZ")
    target = history.load(path, reserved)
    if cutoff > datetime.fromisoformat(target["created"]):
        raise ValueError("cutoff must not be later than the reserved run")
    # All simulations have >=60 training observations. Do not compare holdouts.
    prefixes = {t["observations"][:60] for t in target["trials"]}
    keys = {(target["protocol"]["source"], t["scenario"], t["seed"])
            for t in target["trials"]}
    seen = set()
    with closing(history.connect(path)) as db:
        rows = db.execute("""
            SELECT id, created, protocol, trials FROM batches
            WHERE parent IS NULL AND created < ? AND id < ? ORDER BY id
        """, (cutoff.isoformat(" "), reserved))
        for run_id, created, protocol, trials in rows:
            spec = json.loads(protocol)
            for t in json.loads(trials):
                key = (spec["source"], t["scenario"], t["seed"])
                prefix = t["observations"][:60]
                if key in keys or prefix in prefixes or prefix in seen:
                    continue
                seen.add(prefix)
                yield dict(run=run_id, available=created, source=key[0], scenario=key[1],
                           seed=key[2], choice=t["selected"], aggregate="aggregation" in spec,
                           count=len(t["forecasts"]), brier=t["brier"],
                           baseline=t.get("scores", {}).get("rate", 0.25))
