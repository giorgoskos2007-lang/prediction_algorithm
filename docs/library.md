# Reusing lag patterns

The simulation library transfers a proposed feature between streams. Each target estimates its own probabilities. The caller must supply independent practice histories already available at logical time 0 and a target prefix available at time 1. Use only observed integer bits, with at least 100 per stream. Omitting gaps makes a lag refer to observed positions.

```python
import json
from pathlib import Path
from the_eye import library

snapshot = library.build(practice_streams)
path = Path("practice-bank.json")
with path.open("x") as f:
    json.dump(snapshot, f, allow_nan=False)
model, audit = library.fit(prefix, json.loads(path.read_text()))
for bit in subsequent_observations:
    probability = model.predict()
    # Record the prediction before revealing the bit.
    model.update(bit)
```

Practice tests lags 1–16 and every pairwise XOR of lags 1–8. Each source record retains the full ranking data and the validation result, including failed attempts. Retrieval filters by availability strictly before time 1, then excludes matching target prefixes and deduplicates practice prefixes by earliest availability and source ID. The fingerprint uses the first 60 bits. This conservative heuristic can exclude unrelated streams and miss shifted copies. The caller remains responsible for source independence.

For both practice and target, use the first 60% to choose the lowest in-sample Brier score among lag candidates, breaking ties by shorter then lexicographically earlier lags. Target candidates are restricted to successful practice rules. Skip the first 16 targets for every candidate and baseline. Fit one Bernoulli rate per feature value with a half-count per outcome. Compare the chosen rule with an unconditional smoothed rate over the remaining 40% using frozen rates and preceding observed bits. Require discovery improvement and validation Brier gain above both .001 and twice the sample standard deviation of paired gains divided by the square root of the validation count. This threshold is a heuristic because observations may be dependent.

Refit the chosen rule on the full prefix, or use the unconditional rate when rejected. Update counts after every observed outcome. Compare against an empty bank on identical future cases. The gate cannot guarantee protection after a shift. Persist the returned audit separately to preserve proposal provenance, exclusions and the validation decision.
