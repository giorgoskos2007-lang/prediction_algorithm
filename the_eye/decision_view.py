"""One portable report linking the simulation and weather studies."""

from html import escape
from pathlib import Path
import sys

from . import rounds


def page(runs):
    follow = rounds.load(runs/"confirmation"/"summary.record")
    final = rounds.load(runs/"validation"/"summary.record")
    score = final["overall"]
    rows = []
    for name, result in sorted(final["groups"].items(), key=lambda p:p[1]["gain"]["mean"]):
        gain = result["gain"]["mean"]
        prior = follow["groups"][name]["methods"]["gated"]["paired"]["mean"]
        mark = "up" if gain > 0 else "down" if gain < 0 else ""
        rows.append(f"""<tr><th scope="row">{escape(name.replace('_',' ').title())}</th>
<td>{prior:+.6f}</td><td class="{mark}">{gain:+.6f}</td><td>{result['accepted']}/12</td>
<td>{result['gain']['wins']}</td><td>{result['gain']['losses']}</td></tr>""")
    def view(file, title):
        content = escape((runs/file).read_text())
        return f'<iframe sandbox="allow-scripts" title="{title}" srcdoc="{content}"></iframe>'
    return HEADER + f"""
<section id="summary"><p class="eyebrow">SIMULATIONS &nbsp; / &nbsp; FINAL COMPARISON</p>
<h1>When should a formula enter the forecast?</h1>
<p>We tested the rule on 28 simulated processes. Each forecast uses only earlier
observations. Lower Brier scores mean smaller probability errors.</p>
<div class="stats"><article>Previous model<strong>{score['combined']:.6f}</strong></article>
<article>Adaptive validation<strong>{score['validated']:.6f}</strong></article>
<article>Paired forecasts<strong>{score['cases']:,}</strong></article></div>
<p>The final rule admitted {score['accepted']} of 336 proposed formulas. Across all streams,
{score['wins']} improved, {score['losses']} worsened and {336-score['wins']-score['losses']} tied.
Mean Brier gain was {score['gain']:+.6f} with standard error {score['se']:.6f}.</p>
<aside>On the four additional families alone, mean gain was {final['new']['gain']:+.6f}
across {final['new']['cases']:,} cases, with {final['new']['accepted']} admissions.
These results describe a fixed set of simulations. The active learner remains unchanged.</aside>
<h2>Where the methods helped or hurt</h2>
<p>Each gain compares a method with Combined on the same observations. Positive is better.
The first rule compared formulas with simple lags. The final rule required evidence against
an adaptive challenger. Different rounds use separate seeds. Counts refer to the final round.</p>
<div class="scroll" tabindex="0" role="region" aria-label="All simulation results">
<table><thead><tr><th>Family</th><th>First gain</th><th>Final gain</th><th>Admitted</th>
<th>Wins</th><th>Losses</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p>See the exploration tab for the earlier 24-family experiment and Seattle for historical data.
These studies use different evaluation periods.</p></section>
<section hidden id="explore">{view('explorer.html','Earlier simulation experiment')}</section>
<section hidden id="weather">{view('weather.html','Seattle replay')}</section>
</main><script>
const links=document.querySelectorAll('button');
links.forEach(b=>b.onclick=()=>{{
 for(const link of links){{
 const on=link===b;
 link.setAttribute('aria-pressed',String(on));
 document.getElementById(link.value).hidden=!on;
 }}
}});
</script></html>"""


HEADER = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Eye · Research review</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#173c3d;background:#f6f7f2;font:16px/1.6 system-ui,sans-serif}
nav{display:flex;align-items:center;gap:8px;flex-wrap:wrap;background:#11383b;padding:12px max(16px,calc((100% - 1000px)/2))}
b{margin-right:auto;letter-spacing:3px;color:#c0f6dc}button{border:0;background:#235257;color:white;border-radius:6px;padding:9px 14px;cursor:pointer;font:inherit}
button[aria-pressed=true]{color:#14393b;background:#baf1d9}#summary{padding:24px;max-width:980px;margin:auto}
h1{font-size:clamp(28px,5vw,47px);line-height:1.08;max-width:720px;margin-top:8px;letter-spacing:-.04em}
.eyebrow{letter-spacing:2px;font-size:13px;font-weight:700;color:#026c5a}.stats{display:flex;gap:12px;flex-wrap:wrap}
article{background:white;border:1px solid #d5e0dc;padding:18px;border-radius:10px;flex:1;min-width:175px}
strong{font:600 26px/1.6 monospace;display:block}aside{background:#e2f0e9;padding:16px;border-left:4px solid #12745f}
.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;background:white}
td,th{text-align:right;white-space:nowrap;padding:9px;border-bottom:1px solid #dae4df}th:first-child{text-align:left}
thead{background:#deebe6}.up{color:#00634d;background:#e4f6ed}.down{color:#932f1e;background:#fcece6}
iframe{width:100%;height:calc(100dvh - 83px);display:block;border:0}
:focus-visible{outline:4px solid #4884ff;outline-offset:3px}
</style><nav aria-label="Research views"><b>THE EYE</b>
<button aria-pressed="true" value="summary">Decision</button>
<button aria-pressed="false" value="explore">Exploration</button>
<button aria-pressed="false" value="weather">Seattle</button></nav><main>"""


if __name__ == "__main__":
    with Path(sys.argv[2]).open("x") as f:
        f.write(page(Path(sys.argv[1])))
