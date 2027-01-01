"""Append completed batches to a local experiment history."""

import json
import platform
import sqlite3
from contextlib import closing
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from . import stress, training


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
    return save(path, spec, trials, parent)


def save(path: Path, spec: dict, trials: list, parent: int | None) -> int:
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


def stress_protocol(plan: training.Plan, scenarios: tuple) -> dict:
    if not scenarios or len(set(scenarios)) != len(scenarios) or set(scenarios) - set(stress.SCENARIOS):
        raise ValueError("choose distinct stress scenarios")
    engine = sha256()
    for module in (training, stress):
        engine.update(Path(module.__file__).read_bytes())
    return dict(plan=asdict(plan), source="stress-v1", scenarios=list(scenarios),
                mode="directed", target="next bit equals one", horizon=1,
                cutoff="through target index minus one", missing=0, excluded=0,
                split="chronological 60/20/20", baseline="training rate",
                selection=stress.RULE, models=list(stress.MODELS),
                decay=stress.DECAY, share=stress.SHARE,
                python=platform.python_version(), engine=engine.hexdigest())


def run_stress(path: Path, plan: training.Plan, scenarios=stress.SCENARIOS,
               parent=None, progress=None) -> int:
    spec = stress_protocol(plan, scenarios)
    trials = stress.experiment(plan, scenarios, progress)
    return save(path, spec, trials, parent)


def replay(path: Path, run_id: int, progress=None) -> int:
    spec = load(path, run_id)["protocol"]
    plan = training.Plan(**spec["plan"])
    if spec["source"] == "stress-v1":
        return run_stress(path, plan, spec["scenarios"], run_id, progress)
    return run(path, plan, run_id)


def summary(record: dict) -> dict:
    spec = record["protocol"]
    summarize = stress.summarize if spec["source"] == "stress-v1" else training.summarize
    results = {}
    for scenario in spec.get("scenarios", training.SCENARIOS):
        trials = [t for t in record["trials"] if t["scenario"] == scenario]
        results[scenario] = summarize(trials)
    return {k: record[k] for k in ("id", "created", "parent", "protocol")} | {"results": results}
