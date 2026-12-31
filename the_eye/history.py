"""Append completed batches to a local experiment history."""

import json
import platform
import sqlite3
from contextlib import closing
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from . import training


def connect(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("""
        CREATE TABLE IF NOT EXISTS batches (
            id INTEGER PRIMARY KEY,
            created TEXT DEFAULT CURRENT_TIMESTAMP,
            parent INTEGER REFERENCES batches(id),
            protocol TEXT NOT NULL,
            trials TEXT NOT NULL
        )
    """)
    return db


def protocol(plan: training.Plan) -> dict:
    return dict(plan=asdict(plan), source="binary-v1", mode="directed",
                target="next bit equals one", horizon=1, baseline=training.BASELINE,
                selection="min validation Brier, ties favor lower depth",
                python=platform.python_version(),
                engine=sha256(Path(training.__file__).read_bytes()).hexdigest())


def load(path: Path, run_id: int) -> dict:
    with closing(connect(path)) as db:
        row = db.execute(
            "SELECT created, parent, protocol, trials FROM batches WHERE id = ?", (run_id,)
        ).fetchone()
    if row is None:
        raise ValueError(f"unknown run {run_id}")
    return dict(id=run_id, created=row[0], parent=row[1],
                protocol=json.loads(row[2]), trials=json.loads(row[3]))


def run(path: Path, plan: training.Plan, parent: int | None = None) -> int:
    spec = protocol(plan)
    trials = training.experiment(plan)
    if parent is not None:
        earlier = load(path, parent)
        if earlier["protocol"] != spec or earlier["trials"] != trials:
            raise ValueError("replay differs from original protocol or results")
    with closing(connect(path)) as db, db:
        cursor = db.execute(
            "INSERT INTO batches(parent, protocol, trials) VALUES (?, ?, ?)",
            (parent, json.dumps(spec), json.dumps(trials)),
        )
        return cursor.lastrowid


def list_runs(path: Path) -> list:
    with closing(connect(path)) as db:
        return db.execute("SELECT id, created, parent FROM batches ORDER BY id DESC").fetchall()
