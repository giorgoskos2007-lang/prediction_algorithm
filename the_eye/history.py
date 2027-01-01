"""Append completed batches to a local experiment history."""

import json
import platform
import sqlite3
from contextlib import closing
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from . import aggregate, discovery, exam, stress, training, worlds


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


def run(path: Path, plan: training.Plan, parent: int | None = None, progress=None) -> int:
    spec = protocol(plan)
    trials = training.experiment(plan)
    if progress:
        progress(len(trials), len(trials))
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
               parent=None, progress=None, *, protected=False) -> int:
    spec = stress_protocol(plan, scenarios)
    if protected:
        spec["aggregation"] = "Brier AA, half uniform and half guarded"
        spec["aggregator"] = sha256(Path(aggregate.__file__).read_bytes()).hexdigest()
    runner = aggregate if protected else stress
    trials = runner.experiment(plan, scenarios, progress)
    return save(path, spec, trials, parent)


def run_exam(path: Path, plan: training.Plan, scenarios=worlds.SCENARIOS,
             parent=None, progress=None, workers=1) -> int:
    spec = exam.specification(plan, scenarios)
    spec.update(engine=sha256(Path(exam.__file__).read_bytes()).hexdigest(),
                python=platform.python_version())
    if parent is not None and load(path, parent)["protocol"] != spec:
        raise ValueError("exam protocol has changed")
    trials = exam.experiment(plan, spec, progress, workers)
    return save(path, spec, trials, parent)


def replay(path: Path, run_id: int, progress=None, *, workers=1) -> int:
    spec = load(path, run_id)["protocol"]
    plan = training.Plan(**spec["plan"])
    if spec["mode"] == "fundamentals":
        return run_exam(path, plan, spec["scenarios"], run_id, progress, workers)
    if spec["source"] == "discovery-v1":
        return discover(path, plan, run_id, progress)
    if spec["source"] == "stress-v1":
        return run_stress(path, plan, spec["scenarios"], run_id, progress,
                          protected="aggregation" in spec)
    return run(path, plan, run_id, progress)


def summary(record: dict) -> dict:
    spec = record["protocol"]
    summarize = stress.summarize if spec["source"] == "stress-v1" else training.summarize
    if spec["source"] == "discovery-v1":
        summarize = discovery.summarize
    if "aggregation" in spec:
        summarize = aggregate.summarize
    if spec["mode"] == "fundamentals":
        summarize = exam.summarize
        plan = spec["plan"]
        expected = [(s, seed) for s in spec["scenarios"]
                    for seed in range(plan["first_seed"], plan["first_seed"] + plan["seeds"])]
        if ([(t["scenario"], t["seed"]) for t in record["trials"]] != expected
                or any(t["selected"] != spec["profile"]["selected"]
                       or len(t["observations"]) != plan["size"] for t in record["trials"])):
            raise ValueError("trials do not match the stored exam plan")
    results = {}
    for scenario in spec.get("scenarios", training.SCENARIOS):
        trials = [t for t in record["trials"] if t["scenario"] == scenario]
        results[scenario] = summarize(trials)
    report = {k: record[k] for k in ("id", "created", "parent", "protocol")}
    if spec["mode"] == "fundamentals":
        report["overview"] = exam.overview(record["trials"], results)
    return report | {"results": results}


def catalog(path: Path) -> list:
    with closing(connect(path)) as db:
        return [dict(id=i, created=created, parent=parent, protocol=json.loads(spec))
                for i, created, parent, spec in db.execute(
                    "SELECT id, created, parent, protocol FROM batches ORDER BY id DESC")]


def discover(path: Path, plan: training.Plan, parent=None, progress=None) -> int:
    spec = protocol(plan)
    spec.update(source="discovery-v1", mode="undirected", scenarios=list(discovery.SCENARIOS),
                discovery=sha256(Path(discovery.__file__).read_bytes()).hexdigest(),
                selection="min validation Brier, ties in proposal order",
                split="chronological 60/20/20", cutoff="through target index minus one",
                missing=0, excluded=discovery.WARMUP, family_alpha=discovery.ALPHA,
                test="two-sided exact fair binomial, Bonferroni and positive test gain")
    return save(path, spec, discovery.experiment(plan, progress), parent)
