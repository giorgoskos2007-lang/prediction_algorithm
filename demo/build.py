"""Bundle a saved fundamentals exam and the portable learner into an offline demo."""

import argparse
import json
from pathlib import Path

from the_eye import history, learner, school, worlds

HERE = Path(__file__).parent


def payload(record):
    spec = record["protocol"]
    if spec["mode"] != "fundamentals" or spec["source"] != worlds.VERSION:
        raise ValueError("use a fundamentals exam from this version")
    if (spec["experts"] != learner.SPECS or spec["profile"]["selected"] != "default"
            or spec["profile"]["engine"] != school.fingerprint(learner, worlds)):
        raise ValueError("the demo requires the original fundamentals model")
    summary = history.summary(record)
    replays = {}
    for trial in record["trials"]:
        if trial["seed"] != spec["plan"]["first_seed"]:
            continue
        name = trial["scenario"]
        bits, truth = worlds.simulate(name, spec["plan"]["size"], trial["seed"])
        start = trial["test_start"]
        if bits != trial["observations"] or truth[start:] != trial["oracle"]:
            raise ValueError("the recorded stream could not be reproduced")
        # Include the 40 positions before the test so the first frame shows history.
        first = max(start-40, 0)
        replays[name] = dict(bits=bits, first=first, start=start, truth=truth[first:],
                             description=spec["descriptions"][name])
    return dict(model=spec["experts"], plan=spec["plan"], replay=replays,
                results=summary["results"], overview=summary["overview"])


def build(record):
    data = json.dumps(payload(record), allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    html = (HERE / "template.html").read_text(encoding="utf-8")
    for marker, file in (("STYLE", "demo.css"), ("ENGINE", "learner.js"), ("APP", "demo.js")):
        html = html.replace("%%" + marker + "%%", (HERE / file).read_text(encoding="utf-8"))
    return html.replace("%%DATA%%", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--db", type=Path, default=Path("runs/history.sqlite3"))
    args = parser.parse_args()
    args.output.write_text(build(history.load(args.db, args.id)), encoding="utf-8")
