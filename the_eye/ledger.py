"""Append-only forecast and outcome log with isolated live and replay clocks."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from statistics import fmean

_SCHEMA = """
CREATE TABLE IF NOT EXISTS ledger_mode(
    id INTEGER PRIMARY KEY CHECK(id=1), mode TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS forecasts(
    id INTEGER PRIMARY KEY, event TEXT NOT NULL, cutoff TEXT NOT NULL,
    issued_at TEXT NOT NULL, target TEXT NOT NULL,
    probability REAL NOT NULL CHECK(probability BETWEEN 0 AND 1),
    benchmark REAL NOT NULL CHECK(benchmark BETWEEN 0 AND 1),
    CHECK(cutoff<=issued_at AND issued_at<target), UNIQUE(event,target));
CREATE TABLE IF NOT EXISTS outcomes(
    forecast_id INTEGER NOT NULL REFERENCES forecasts(id),
    revision INTEGER NOT NULL, recorded_at TEXT NOT NULL,
    outcome INTEGER NOT NULL CHECK(outcome IN (0,1)),
    PRIMARY KEY(forecast_id,revision), UNIQUE(forecast_id,recorded_at));
"""


def _now():
    return datetime.now(timezone.utc)


def _utc(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("use an ISO timestamp with explicit UTC offset")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


class Ledger:
    def __init__(self, path, mode="live"):
        if mode not in ("live", "replay"):
            raise ValueError("choose live or replay")
        self._mode = mode
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.row_factory = sqlite3.Row
        try:
            self._db.execute("PRAGMA foreign_keys=ON")
            self._db.executescript(_SCHEMA)
            with self._db as db:
                db.execute("INSERT OR IGNORE INTO ledger_mode VALUES (1,?)", (mode,))
                if db.execute("SELECT mode FROM ledger_mode").fetchone()[0] != mode:
                    raise ValueError("use a separate database for each mode")
        except Exception:
            self._db.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self._db.close()

    def _time(self, supplied):
        if self._mode == "live":
            if supplied is not None:
                raise ValueError("live timestamps come from the system clock")
            return _utc(_now())
        return _utc(supplied)

    def issue(self, event, cutoff, target, probability, benchmark, *, issued_at=None):
        """Freeze one forecast per event and target. Return its local identifier."""
        if not isinstance(event, str) or not event.strip():
            raise ValueError("event name required")
        if any(type(p) not in (int, float) or not 0 <= p <= 1
               for p in (probability, benchmark)):
            raise ValueError("expected probabilities in [0,1]")
        cutoff, target = _utc(cutoff), _utc(target)
        with self._db as db:
            db.execute("BEGIN IMMEDIATE")
            issued = self._time(issued_at)
            if not cutoff <= issued < target:
                raise ValueError("expected cutoff <= issue < target")
            try:
                return db.execute(
                    "INSERT INTO forecasts(event,cutoff,issued_at,target,probability,benchmark)"
                    " VALUES(?,?,?,?,?,?)",
                    (event.strip(), cutoff, issued, target, probability, benchmark)).lastrowid
            except sqlite3.IntegrityError as exc:
                raise ValueError("forecast already issued for this event and target") from exc

    def settle(self, forecast_id, outcome, *, recorded_at=None):
        """Append an initial outcome or later correction. Return revision number."""
        if type(forecast_id) is not int or type(outcome) is not int or outcome not in (0, 1):
            raise ValueError("expected integer forecast ID and binary outcome")
        with self._db as db:
            db.execute("BEGIN IMMEDIATE")
            stamp = self._time(recorded_at)
            row = db.execute(
                "SELECT target,revision,recorded_at FROM forecasts f "
                "LEFT JOIN outcomes o ON f.id=o.forecast_id WHERE f.id=? "
                "ORDER BY revision DESC LIMIT 1", (forecast_id,)).fetchone()
            if row is None:
                raise ValueError("unknown forecast")
            if stamp < row["target"] or (row["revision"] and stamp <= row["recorded_at"]):
                raise ValueError("settle at or after target and strictly after previous revision")
            revision = (row["revision"] or 0) + 1
            db.execute("INSERT INTO outcomes VALUES(?,?,?,?)",
                       (forecast_id, revision, stamp, outcome))
            return revision

    def _as_of(self, value):
        if self._mode == "replay":
            return _utc(value) if value is not None else None
        now = _utc(_now())
        stamp = _utc(value) if value is not None else now
        if stamp > now:
            raise ValueError("live reports cannot look ahead")
        return stamp

    def _rows(self, stamp):
        return [dict(row) for row in self._db.execute("""
            SELECT f.*,o.outcome,o.recorded_at,o.revision FROM forecasts f
            LEFT JOIN outcomes o ON o.forecast_id=f.id AND o.revision=(
                SELECT MAX(revision) FROM outcomes WHERE forecast_id=f.id
                AND (? IS NULL OR recorded_at<=?))
            WHERE (? IS NULL OR issued_at<=?) ORDER BY f.issued_at,f.id
            """, (stamp,)*4)]

    def records(self, as_of=None):
        return self._rows(self._as_of(as_of))

    def summary(self, as_of=None):
        stamp = self._as_of(as_of)
        rows = self._rows(stamp)
        scored = [row for row in rows if row["outcome"] is not None]

        def loss(key):
            return fmean((r[key]-r["outcome"])**2 for r in scored) if scored else None

        brier, benchmark = loss("probability"), loss("benchmark")
        return dict(mode=self._mode, as_of=stamp, count=len(scored),
                    pending=len(rows)-len(scored), brier=brier, benchmark_brier=benchmark,
                    gain=benchmark-brier if scored else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--mode", choices=("live", "replay"), default="live")
    commands = parser.add_subparsers(dest="command", required=True)
    issue = commands.add_parser("issue")
    for field in ("event", "cutoff", "target"):
        issue.add_argument(field)
    for field in ("probability", "benchmark"):
        issue.add_argument(field, type=float)
    issue.add_argument("--issued-at")
    settle = commands.add_parser("settle")
    settle.add_argument("forecast_id", type=int)
    settle.add_argument("outcome", type=int)
    settle.add_argument("--recorded-at")
    for name in ("summary", "records"):
        commands.add_parser(name).add_argument("--as-of")
    args = vars(parser.parse_args())
    path, mode, action = (args.pop(k) for k in ("path", "mode", "command"))
    try:
        with Ledger(path, mode) as ledger:
            result = getattr(ledger, action)(**args)
            print(json.dumps(dict(mode=mode, action=action, result=result), allow_nan=False))
    except (ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
