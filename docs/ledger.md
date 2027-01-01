# Forecast ledger

Use a separate local SQLite file for each experiment. The default live mode records the system UTC clock at issue and settlement. A forecast must use an information cutoff at or before issue and a target strictly after issue. Choose the target time when the event window closes. The ledger cannot verify the provenance or release times of model inputs. Use only inputs already available at the cutoff.

In live mode omit both timestamp overrides. Record a forecast with `python3 -m the_eye.ledger runs/live.sqlite3 issue EVENT CUTOFF TARGET PROBABILITY BENCHMARK`. Use explicit timezone offsets for every timestamp. Record the observed outcome after the target with `python3 -m the_eye.ledger runs/live.sqlite3 settle ID OUTCOME`. Repeating settlement at a later time appends a correction. There is one immutable forecast per event name and target timestamp. Encode the location, threshold, model and horizon in the event label where needed.

## Retrospective example

Replay requires caller-supplied timestamps. It represents a reconstruction and provides no evidence the forecasts existed then. Start with a new file. The following invented forecasts illustrate a delayed report followed by a correction.

```sh
python3 -m the_eye.ledger runs/replay.sqlite3 --mode replay issue sample 2024-01-01T00:00Z 2024-01-03T00:00Z .75 .5 --issued-at 2024-01-02T00:00Z
python3 -m the_eye.ledger runs/replay.sqlite3 --mode replay settle 1 1 --recorded-at 2024-01-04T00:00Z
python3 -m the_eye.ledger runs/replay.sqlite3 --mode replay settle 1 0 --recorded-at 2024-01-05T00:00Z
python3 -m the_eye.ledger runs/replay.sqlite3 --mode replay summary --as-of 2024-01-04T00:00Z
python3 -m the_eye.ledger runs/replay.sqlite3 --mode replay records
```

Reports show forecasts issued by the inclusive cutoff and the latest outcome revision then available. Pending forecasts are counted separately. Brier gain equals mean benchmark squared error minus mean forecast squared error over the same settled records. The example gives +0.1875 before correction and −0.3125 afterwards. With no settled records scores are null. Omit the cutoff for the live present or the entire replay.

The Python context manager `Ledger(path, mode="replay")` exposes `issue`, `settle`, `records` and `summary` with the same argument order. Use keyword arguments `issued_at`, `recorded_at` and `as_of` for timestamp options. Live and replay files cannot be interchanged. The API is append-only. A user with direct access to SQLite or the operating system clock can still alter the historical record.
