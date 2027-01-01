"""Simulated-time replay of daily precipitation recorded before settlement."""

from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
from pathlib import Path
import sys

from . import external, ledger, observations, rain_model, school, weather_exam, weather_report


def evaluate(days, city, folder):
    if len(days) < 1400:
        raise ValueError("at least 1400 days required")
    days = days[-1400:]
    start = datetime.fromisoformat(days[0][0]).replace(tzinfo=timezone.utc)
    for i, (day, y) in enumerate(days):
        if (day != (start+timedelta(days=i)).date().isoformat()
                or type(y) is not int or y not in (0, 1)):
            raise ValueError("need consecutive dates and integer event labels")
    blocks = []
    for t in range(800, 1400, 200):
        blocks.append(dict(first=days[t][0], last=days[t+199][0],
                           outcomes=[y for _, y in days[t:t+200]], forecasts={}))
    summaries = {}
    for lag in (1, 2):
        suffix = "" if lag == 1 else "_delayed"
        name = "seasonal"+suffix
        benchmark = "month"+suffix
        path = folder/f"{city}-{lag}.sqlite3"
        if path.exists():
            raise FileExistsError(path)
        pending = {}
        with ledger.Ledger(path, mode="replay") as book:
            for t in range(800, 1400+lag):
                now = start+timedelta(days=t)
                if t-lag in pending:
                    book.settle(pending.pop(t-lag), days[t-lag][1], recorded_at=now)
                if t >= 1400:
                    continue
                history = days[t-800:t-lag+1]
                target = days[t][0]
                p = rain_model.predict(history, target)
                q = weather_exam.month_rate(history, target)
                pending[t] = book.issue(f"{city} >=1mm {target}", now-timedelta(days=lag-1),
                                        now+timedelta(days=1), p, q, issued_at=now)
                forecasts = blocks[(t-800)//200]["forecasts"]
                forecasts.setdefault(name, []).append(p)
                forecasts.setdefault(benchmark, []).append(q)
        with ledger.Ledger(path, mode="replay") as book:
            summaries[name] = book.summary(as_of=start+timedelta(days=1400+lag))
    report = weather_exam.summarize(blocks)
    for key, s in summaries.items():
        ref = key.replace("seasonal","month")
        if (s["count"] != 600 or s["pending"] or abs(s["brier"]-report["methods"][key]["brier"]) > 1e-12
                or abs(s["benchmark_brier"]-report["methods"][ref]["brier"]) > 1e-12):
            raise ValueError("saved forecast scores disagree")
    return dict(blocks=blocks, report=report, ledger=summaries)


def run(seattle, new_york, folder):
    folder.mkdir(parents=True)
    for city, source, loader in (("Seattle", seattle, observations), ("New York", new_york, external)):
        data = evaluate(loader.load(source), city, folder)
        data.update(sha256=sha256(source.read_bytes()).hexdigest(),
                    code=school.fingerprint(loader, ledger, rain_model, weather_exam,
                                            weather_report, sys.modules[__name__]))
        output = folder/f"{city}.json"
        with output.open("x") as f:
            json.dump(data, f, allow_nan=False)
        weather_report.write(output, folder/f"{city}.csv")
        print(city, data["report"]["events"], data["ledger"])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
