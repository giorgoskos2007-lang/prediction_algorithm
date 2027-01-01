"""Generate an offline Seattle precipitation replay from the saved forecast log."""

import argparse
from datetime import date, timedelta
from html import escape
import json
from pathlib import Path
from statistics import fmean

METHODS = {"seasonal": "Seasonal", "month": "Month"}


def daily(data):
    rows = []
    for block in data["blocks"]:
        first = date.fromisoformat(block["first"])
        ps = block["forecasts"]
        for i, (y, a, b) in enumerate(zip(block["outcomes"], ps["seasonal"], ps["month"],
                                          strict=True)):
            day = first + timedelta(days=i)
            if rows and day != rows[-1][0] + timedelta(days=1):
                raise ValueError("nonconsecutive dates")
            if type(y) is not int or y not in (0, 1) or not (0 <= a <= 1 and 0 <= b <= 1):
                raise ValueError("invalid outcome or forecast")
            rows.append((day, y, a, b))
        if not block["outcomes"] or rows[-1][0].isoformat() != block["last"]:
            raise ValueError("date range mismatch")
    report = data["report"]
    if not rows or len(rows) != report["count"] or sum(r[1] for r in rows) != report["events"]:
        raise ValueError("invalid daily totals")
    for j, k in enumerate(METHODS, 2):
        score = fmean((r[j]-r[1])**2 for r in rows)
        if not abs(score-report["methods"][k]["brier"]) <= 1e-12:
            raise ValueError("Brier score mismatch")
    return rows


def table(title, columns, rows):
    heads = "".join(f'<th scope="col">{escape(c)}</th>' for c in columns)
    body = []
    for label, *values in rows:
        cells = "".join(f"<td>{escape(str(v))}</td>" for v in values)
        body.append(f'<tr><th scope="row">{escape(label)}</th>{cells}</tr>')
    return (f'<div class="scroll" tabindex="0" role="region" aria-label="{escape(title)}">'
            f'<table><caption>{escape(title)}</caption><thead><tr>{heads}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def render(data):
    days = daily(data)
    report = data["report"]
    scores, bins, months = [], [], {}
    for key, label in METHODS.items():
        record = report["methods"][key]
        scores.append((label, f'{record["brier"]:.6f}', f'{record["log_loss"]:.6f}'))
        ranges = []
        for b in record["calibration"]:
            low = round(100*b["lower"])
            ranges.append((f"{low}–{low+10}%", b["count"], f'{b["predicted"]:.2%}',
                           f'{b["observed"]:.2%}', "Sparse" if b["sparse"] else "100+"))
        bins.append(table(label, ["Range", "Days", "Forecast", "Observed", "Support"], ranges))
    for day, y, a, b in days:
        months.setdefault(day.strftime("%Y-%m"), []).append(
            (day.isoformat(), "≥ 1 mm" if y else "< 1 mm", f"{a:.2%}", f"{b:.2%}"))
    archive = []
    for month, rows in months.items():
        grid = table(month, ["Date", "Observed", *METHODS.values()], rows)
        archive.append(f"<details><summary>{month} · {len(rows)} days</summary>{grid}</details>")
    return HEADER + f"""
<p>{days[0][0]} to {days[-1][0]} &nbsp; / &nbsp; {report['count']} days &nbsp; / &nbsp;
{report['events']} days with at least 1 mm of precipitation</p></header>
<main>
<nav><a href="#scores">Scores</a><a href="#calibration">Calibration</a><a href="#days">Daily records</a></nav>
<section id="scores"><h2>One-day precipitation forecasts</h2>
<p>Each probability estimates whether Seattle receives at least 1 mm of precipitation
on the target day. Lower scores indicate smaller losses.</p>
{table("Historical scores", ["Method", "Brier score", "Log loss"], scores)}
<p><b>Month</b> estimates the event rate for the target calendar month from the previous
800 days. <b>Seasonal</b> uses the previous day's outcome and a calendar window of
45 days on either side of the target season, smoothing toward broader historical rates.</p>
<aside><b>Retrospective replay.</b> Both methods assume yesterday's total was available
before forecasting today. The archived extract does not establish original release
times or exclude later revisions. These are reconstructed forecasts for one historical
period. Future performance is unknown.</aside></section>
<section id="calibration"><h2>Calibration</h2>
<p>Within each occupied probability range, compare the average forecast with the
percentage of days that reached 1 mm. Ranges include their lower endpoint and exclude
the upper endpoint except at 100%. Groups below 100 days are sparse.</p>
{''.join(bins)}</section>
<section id="days"><h2>Daily records</h2>
<p>Open a month to compare both probabilities with each recorded outcome.</p>
{''.join(archive)}</section>
<footer>Source · NOAA-derived Seattle weather extract via Vega Datasets
<br>Version {escape(data['version'])}<br>SHA-256 {escape(data['sha256'])}</footer>
</main></html>"""


HEADER = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'">
<title>Seattle precipitation · The Eye</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eff4f5;color:#172e3b;font:16px/1.55 system-ui,sans-serif}
main,header{padding:24px max(16px,calc((100% - 840px)/2))}
header{background:linear-gradient(115deg,#10293e,#155460);color:white}
small{letter-spacing:.14em;color:#a8e8d9;font-weight:bold}
h1{font-size:clamp(28px,5vw,45px);letter-spacing:-.04em;margin:10px 0}
h2{font-size:23px;margin:0}nav{display:flex;flex-wrap:wrap;gap:14px}
a,summary{color:#075662;font-weight:650}summary{cursor:pointer;padding:12px}
section{margin:20px 0;background:white;border-radius:14px;padding:clamp(12px,4vw,28px)}
aside{background:#edf5f5;border-left:4px solid #22736a;padding:14px}
.scroll{overflow:auto;margin:14px 0}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{text-align:right;border-bottom:1px solid #dfe7ea;white-space:nowrap;padding:9px}
th:first-child,caption{text-align:left}caption{font-weight:bold;padding:10px 0}
thead,details[open] summary{background:#e8f2f4}details{border-bottom:1px solid #cbd9df}
:focus-visible{outline:3px solid #2e5ad4;outline-offset:3px}footer{overflow-wrap:anywhere;font-size:14px}
</style><header><small>THE EYE &nbsp; / &nbsp; HISTORICAL REPLAY</small><h1>Seattle precipitation</h1>"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    page = render(json.loads(args.source.read_text()))
    with args.output.open("x", encoding="utf-8") as file:
        file.write(page)
