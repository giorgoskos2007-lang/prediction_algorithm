"""Run and review The Eye simulation experiments."""

import argparse
import json
import sqlite3
from pathlib import Path

from . import history, school, stress, worlds
from .training import Plan


def report(record: dict):
    print(f"Run {record['id']} | {record['created']} UTC | {record['protocol']['plan']}")
    if record["protocol"]["mode"] == "undirected":
        false_positives = [t for t in record["trials"]
                           if t["confirmed"] and t["scenario"].startswith("noise")]
        print("False confirmations", len(false_positives), "across",
              len({t["seed"] for t in false_positives}), "families")
    summary = history.summary(record)
    if "overview" in summary:
        totals = summary["overview"]
        print("Prior selected in validation", record["protocol"]["profile"]["selected"])
        for group, scores in {"overall": totals["overall"], **totals["groups"]}.items():
            gains = scores["previous"]["brier"]["gain"]
            print(f"{group} Brier gain vs previous {gains['mean']:+.7f} ± {gains['se']:.7f} SE")
        print("Checks", totals["checks"], "regressions", totals["regressions"],
              "control failures", totals["excess_on_controls"], "bin warnings", totals["warnings"])
    for scenario, stats in summary["results"].items():
        print(f"\n{scenario} | Brier {stats['brier']:.7f} | benchmark {stats['baseline']:.7f}"
              f" | standard error {stats['standard_error']:.7f}")
        if "static" in stats:
            print(f"Gain {stats['gain']:+.7f} ± {stats['gain_se']:.7f} (paired SE)"
                  f" | static {stats['static']:.7f} | unguarded {stats['raw']:.7f}")
            if "guarded" in stats:
                print(f"Guarded alone {stats['guarded']:.7f}")
            print("Test Brier by model", stats["models"])
        if "confirmed" in stats:
            print("Confirmed", stats["confirmed"], "by lag rule", stats["confirmations"])
        if "comparison" in stats:
            print("Model      Brier      Log loss   Probability MSE")
            for name, metrics in stats["comparison"].items():
                print(f"{name:<10}", *(f"{v['loss']:.7f}" for v in metrics.values()))
        else:
            print("Selections", stats["winners"])
        print("Range       Count   Forecast   Observed")
        for group in stats["calibration"]:
            low = round(group["lower"] * 100)
            flag = " (sparse)" if group["count"] < 100 else ""
            if group.get("flagged"):
                flag += " (calibration warning)"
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
    suite = commands.add_parser("stress")
    suite.add_argument("--size", type=int, default=Plan.size)
    suite.add_argument("--seeds", type=int, default=Plan.seeds)
    suite.add_argument("--first-seed", type=int, default=100)
    suite.add_argument("--protect", action="store_true", help="aggregate experts online")
    suite.add_argument("--scenario", action="append", choices=stress.SCENARIOS)
    search = commands.add_parser("discover")
    search.add_argument("--size", type=int, default=1000)
    search.add_argument("--seeds", type=int, default=10)
    search.add_argument("--first-seed", type=int, default=100)
    commands.add_parser("practice", help="rebuild practice weights and verify validation")
    commands.add_parser("predict", help="estimate next bit from a binary string").add_argument("bits")
    exam = commands.add_parser("exam", help="run the fundamentals examination")
    exam.add_argument("--size", type=int, default=1000)
    exam.add_argument("--seeds", type=int, default=4)
    exam.add_argument("--first-seed", type=int, default=100)
    exam.add_argument("--scenario", action="append", choices=worlds.SCENARIOS)
    exam.add_argument("--workers", type=int, choices=(1, 2), default=1)
    commands.add_parser("serve").add_argument("--port", type=int, default=8765)
    audit = commands.add_parser("evidence")
    audit.add_argument("id", type=int, help="reserved run to exclude")
    audit.add_argument("--before", required=True, help="exclusive UTC cutoff, YYYY-MM-DDTHH:MM:SSZ")
    commands.add_parser("history")
    replay = commands.add_parser("replay")
    replay.add_argument("id", type=int)
    replay.add_argument("--workers", type=int, choices=(1, 2), default=1)
    for action in ("show", "export", "summary", "guard"):
        commands.add_parser(action).add_argument("id", type=int)
    args = parser.parse_args()
    try:
        if args.command == "practice":
            profile = school.train()
            if profile != school.load():
                raise ValueError("practice result differs from the frozen profile")
            print("Reproduced prior selection", profile["selected"], profile["gains"])
            return
        if args.command == "predict":
            print(json.dumps(school.forecast(args.bits), indent=2))
            return
        if args.command == "serve":
            from .server import serve
            if not 0 <= args.port <= 65535:
                raise ValueError("invalid port")
            serve(args.db, args.port)
            return
        if args.command == "evidence":
            from .evidence import evidence
            for finding in evidence(args.db, args.id, args.before):
                print(json.dumps(finding))
            return
        if args.command == "history":
            for run_id, created, parent in history.list_runs(args.db):
                print(run_id, created, "UTC", f"replay of {parent}" if parent else "")
            return
        if args.command in ("train", "stress", "discover", "exam"):
            plan = Plan(args.size, args.seeds, args.first_seed)
            if args.command == "train":
                run_id = history.run(args.db, plan)
            elif args.command == "exam":
                run_id = history.run_exam(args.db, plan, args.scenario or worlds.SCENARIOS,
                                          workers=args.workers)
            elif args.command == "discover":
                run_id = history.discover(args.db, plan)
            else:
                run_id = history.run_stress(args.db, plan, args.scenario or stress.SCENARIOS,
                                            protected=args.protect)
            record = history.load(args.db, run_id)
        else:
            record = history.load(args.db, args.id)
            if args.command == "guard":
                from .guard import analyze
                print(json.dumps(analyze(record), allow_nan=False))
                return
            if args.command == "summary":
                print(json.dumps(history.summary(record), indent=2))
                return
            if args.command == "export":
                print(json.dumps(record))
                return
            if args.command == "replay":
                record = history.load(args.db, history.replay(args.db, args.id, workers=args.workers))
        report(record)
    except (ValueError, sqlite3.Error, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
