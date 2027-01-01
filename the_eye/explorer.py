"""Generate an offline, read-only viewer for a completed expedition."""

import argparse
import json
from math import sqrt
from pathlib import Path
from statistics import fmean

from . import diagnostics, expedition, rounds


def summary(rows, alpha):
    outcomes = "".join(r["outcomes"] for r in rows)
    oracle = [q for r in rows for q in r["oracle"]]
    methods = {}
    for key in rows[0]["forecasts"]:
        scores = [r["scores"][key]["brier"] for r in rows]
        gains = [r["scores"]["combined"]["brier"]-s for r, s in zip(rows, scores)]
        ps = [p for r in rows for p in r["forecasts"][key]]
        methods[key] = dict(brier=fmean(scores), **diagnostics.paired(gains),
                            bins=diagnostics.calibration(ps, outcomes, oracle, alpha=alpha))
    return dict(methods=methods, cases=len(outcomes))


def collect(folder):
    plan = rounds.load(folder/"plan.record")
    if plan != expedition.plan():
        raise ValueError("unexpected expedition plan or implementation")
    groups, rows = [], []
    expected = {"base", "combined", "portfolio", "formula", "tree", "library", "empty",
                "with_tree", "with_formula", "with_library"}
    alpha = .05 / ((len(plan["tasks"])+1) * len(expected))
    for name in plan["tasks"]:
        group = []
        for seed in plan["seeds"]:
            row = rounds.load(folder/f"{name}-{seed}.trial")
            if (row["name"], row["seed"]) != (name, seed) or set(row["forecasts"]) != expected:
                raise ValueError("wrong checkpoint or methods")
            for key, ps in row["forecasts"].items():
                if diagnostics.score(ps, row["outcomes"], row["oracle"]) != row["scores"][key]:
                    raise ValueError("inconsistent scores")
            group.append(row)
        groups.append(dict(name=name, **summary(group, alpha)))
        rows.extend(group)
    overall = summary(rows, alpha)
    # The simulation families are fixed strata, each with the same seed count.
    for key, record in overall["methods"].items():
        record["se"] = sqrt(sum(g["methods"][key]["se"]**2 for g in groups))/len(groups)
    return [dict(name="All simulations", **overall), *groups]


PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>The Eye · Expedition results</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5ef;color:#172f34;font:16px/1.5 system-ui,sans-serif}
main,header>div{max-width:1080px;padding:24px;margin:auto}header{background:#12363b;color:white}
h1,h2,p{margin:0 0 12px}h1{font-size:clamp(28px,5vw,46px);letter-spacing:-.04em}
h2{font-size:20px}small{font-weight:bold;letter-spacing:.13em;color:#9be2ca}
nav,.cards{display:flex;flex-wrap:wrap;gap:14px}label,article{flex:1;min-width:190px}
select{font:inherit;width:100%;margin-top:5px;padding:10px;border:1px solid #667d7c;border-radius:6px;background:white;color:inherit}
:focus-visible{outline:4px solid #155de1;outline-offset:3px}
article,section{background:white;border:1px solid #d5dfd9;padding:18px;border-radius:12px;margin:18px 0}
article{margin-bottom:0}strong{display:block;font:600 25px/1.6 ui-monospace,monospace}
section>div{overflow:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px;white-space:nowrap;border-bottom:1px solid #dee5e1}
th:first-child{text-align:left}thead{background:#edf4f2}tr.bad{background:#fff1ed;color:#8a301e}
tr.good{color:#00604f}tr.current{box-shadow:inset 4px 0 #125bb5}
#note{margin-top:12px}footer{color:#42585b}meter{width:100px;vertical-align:middle}
@media(max-width:670px){main,header>div{padding:14px}.cards{gap:4px}article{padding:10px;margin-top:8px}}
</style>
<header><div><small>THE EYE &nbsp; / &nbsp; OFFLINE RESEARCH</small>
<h1>Expedition results</h1><p>One-step forecasts on simulated binary sequences. The primary comparison is Portfolio against Combined.</p></div></header>
<main><noscript>Enable JavaScript locally to view these results.</noscript>
<nav aria-label="Filter results"><label>Simulation<select id="task"></select></label>
<label>Method<select id="method"></select></label></nav>
<div class="cards" id="cards"></div><p id="note" role="status"></p>
<section><h2>Method comparison</h2><p>Lower Brier scores are better. Gain equals Combined minus the selected method. Negative values indicate worse performance. SE is the standard error of paired stream gains.</p>
<div tabindex="0" role="region" aria-label="Method scores"><table id="scores"></table></div></section>
<section><h2>Calibration</h2><p>Compare the mean forecast with the observed frequency and the simulator's conditional mean. Fewer than 100 cases are sparse. Only occupied ranges appear.</p>
<div tabindex="0" role="region" aria-label="Forecast ranges"><table id="bins"></table></div></section>
<section><h2>Where does the method struggle?</h2><p>All simulations for the selected method, ranked from lowest gain. The highlighted row marks the current simulation.</p>
<div tabindex="0" role="region" aria-label="Paired simulation results"><table id="worlds"></table></div></section>
<footer>Scores weight each stream equally. Calibration pools available outcomes. Wins and losses count streams, excluding ties. Results describe these simulations only. Exploring multiple comparisons can reveal chance differences.</footer>
</main>
<script type="application/json" id="data">DATA_HERE</script>
<script>
const el=id=>document.getElementById(id), groups=JSON.parse(el('data').textContent);
const task=el('task'), method=el('method');
const label=s=>s.replaceAll('_',' ').replace(/^./, c=>c.toUpperCase());
const n=v=>v.toFixed(6), signed=v=>(v>0?'+':'')+n(v), pct=v=>(100*v).toFixed(2)+'%';
const add=(parent,tag,value)=>{
 const child=document.createElement(tag); child.textContent=value; parent.append(child); return child;
};
groups.forEach((g,i)=>task.add(new Option(label(g.name),i)));
Object.keys(groups[0].methods).forEach(k=>method.add(new Option(label(k),k)));
method.value='portfolio';
function table(id,headers){
 const t=el(id); t.replaceChildren();
 const tr=t.createTHead().insertRow();
 headers.forEach(h=>add(tr,'th',h).scope='col');
 const body=t.createTBody();
 return (cells,gain=0,current=false)=>{
  const row=body.insertRow();
  row.className=(gain<0?'bad':gain>0?'good':'')+(current?' current':'');
  cells.forEach((v,i)=>{if(i)add(row,'td',v);else add(row,'th',v).scope='row'});
 };
}
function render(){
 const g=groups[task.value], k=method.value, m=g.methods[k];
 el('cards').replaceChildren();
 for(const [title,value] of [['Brier score',n(m.brier)],['Paired gain',signed(m.mean)],['Forecasts',g.cases.toLocaleString('en-US')]]){
  add(add(el('cards'),'article',title),'strong',value);
 }
 el('note').textContent=label(k)+' · '+label(g.name)+' · '+m.wins+' wins, '+m.losses+' losses and '+m.ties+' ties across '+m.count+' streams.';
 const scores=table('scores',['Method','Brier','Gain','SE','Wins','Losses']);
 Object.entries(g.methods).sort((a,b)=>a[1].brier-b[1].brier).forEach(([name,r])=>
  scores([label(name),n(r.brier),signed(r.mean),n(r.se),r.wins,r.losses],r.mean,name===k));
 const bins=table('bins',['Range','Cases','Forecast','Observed','Simulator','Support']);
 for(const b of m.bins){
  const lo=Math.round(b.lower*100);
  bins([lo+'–'+(lo+10)+'%',b.count,pct(b.predicted),pct(b.observed),pct(b.oracle),b.sparse?'Sparse':'100+']);
 }
 const worlds=table('worlds',['Simulation','Brier','Gain','SE','Wins','Losses']);
 groups.slice(1).sort((a,b)=>a.methods[k].mean-b.methods[k].mean).forEach(x=>{
  const r=x.methods[k];
  worlds([label(x.name),n(r.brier),signed(r.mean),n(r.se),r.wins,r.losses],r.mean,g===x);
 });
}
task.onchange=method.onchange=render;render();
</script></html>"""


def render(groups):
    data = json.dumps(groups, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return PAGE.replace("DATA_HERE", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    page = render(collect(args.folder))
    with args.output.open("x", encoding="utf-8") as file:
        file.write(page)
