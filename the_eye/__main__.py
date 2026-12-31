"""Terminal entry point for the first training experiment."""

import argparse
import json
import sqlite3
from pathlib import Path

from . import history
from .training import Plan, SCENARIOS, summarize


def report(record: dict):
    print(f"Run {record['id']} | {record['created']} UTC | {record['protocol']['plan']}")
    for scenario in SCENARIOS:
        trials = [t for t in record["trials"] if t["scenario"] == scenario]
        stats = summarize(trials)
        print(f"\n{scenario} | Brier {stats['brier']:.7f} | benchmark {stats['baseline']:.2f}"
              f" | standard error {stats['standard_error']:.7f}")
        print("Selections by depth", stats["winners"])
        print("Range       Count   Forecast   Observed")
        for group in stats["calibration"]:
            low = round(group["lower"] * 100)
            flag = " (sparse)" if group["count"] < 100 else ""
            print(f"{low:2}–{low+10:3}%  {group['count']:8}   {group['predicted']:8.2%}"
                  f"   {group['observed']:8.2%}{flag}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("runs/history.sqlite3"))
    commands = parser.add_subparsers(dest="command", required=True)
    train = commands.add_parser("train")
    train.add_argument("--size", type=int, default=Plan.size)
    train.add_argument("--seeds", type=int, default=Plan.seeds)
    train.add_argument("--first-seed", type=int, default=Plan.first_seed)
    commands.add_parser("history")
    for action in ("show", "replay", "export"):
        commands.add_parser(action).add_argument("id", type=int)
    args = parser.parse_args()
    try:
        if args.command == "history":
            for run_id, created, parent in history.list_runs(args.db):
                print(run_id, created, "UTC", f"replay of {parent}" if parent else "")
            return
        if args.command == "train":
            plan = Plan(args.size, args.seeds, args.first_seed)
            record = history.load(args.db, history.run(args.db, plan))
        else:
            record = history.load(args.db, args.id)
            if args.command == "export":
                print(json.dumps(record))
                return
            if args.command == "replay":
                plan = Plan(**record["protocol"]["plan"])
                record = history.load(args.db, history.run(args.db, plan, args.id))
        report(record)
    except (ValueError, sqlite3.Error, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
