"""Generate an offline, date-filtered view of the four historical logs."""

import json
from pathlib import Path
import sys
from .ledger import Ledger


def render(folder):
    data = {}
    for city in ("Seattle", "New York"):
        data[city] = {}
        for lag in (1, 2):
            path = folder/f"{city}-{lag}.sqlite3"
            if not path.is_file():
                raise FileNotFoundError(path)
            with Ledger(path, "replay") as book:
                rows = book.records()
            if len(rows) != 600 or any(r["revision"] != 1 for r in rows):
                raise ValueError("the timeline requires 600 singly settled records")
            data[city][lag] = [[r["issued_at"][:10], r["recorded_at"][:10], r["probability"],
                                r["benchmark"], r["outcome"]] for r in rows]
    return PAGE.replace("DATA_HERE", json.dumps(data, allow_nan=False).replace("<",r"\u003c"))


PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Eye · Forecast timeline</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#113e43;background:#f4f6f3;font:16px/1.5 system-ui,sans-serif}
header{background:#113a42;color:white}header>div,main{max-width:980px;margin:auto;padding:25px}
h1{font-size:clamp(30px,5vw,47px);letter-spacing:-.04em;margin:8px 0}
small{color:#92e7cc;letter-spacing:.13em;font-weight:650}p{margin:8px 0}
.controls,.stats{display:flex;gap:14px;flex-wrap:wrap;margin:15px 0}
label,article{flex:1;min-width:190px}label{font-weight:bold}select,input{font:inherit;width:100%;margin:5px 0;padding:9px;color:inherit;background:white;border-radius:6px;border:1px solid #678787}
article,section{background:white;border:1px solid #d5dfdc;border-radius:12px;padding:17px}
output{font-weight:600}strong{font:600 25px/1.6 ui-monospace,monospace;display:block}
input[type=range]{accent-color:#086a5f;padding:0;cursor:pointer}
.scroll{overflow:auto}table{border-collapse:collapse;font-variant-numeric:tabular-nums;width:100%}
th,td{text-align:right;border-bottom:1px solid #dee5e4;padding:9px;white-space:nowrap}th:first-child{text-align:left}
thead{background:#e8f3f0}.pending{background:#fff5da;color:#633f00}
:focus-visible{outline:3px solid #3676ee;outline-offset:3px}h2{font-size:20px;margin-top:0}
footer{margin-top:20px;color:#425962;font-size:14px}button{padding:9px 14px;border:0;border-radius:6px;font:inherit;background:#14595f;color:white;cursor:pointer}
</style><header><div><small>THE EYE &nbsp; / &nbsp; HISTORICAL REPLAY</small>
<h1>What was known that day?</h1>
<p>Explore 600 daily forecasts per city for at least 1 mm of precipitation.</p></div></header>
<main><noscript>Enable local JavaScript to move through the replay.</noscript>
<div class="controls"><label>City<select id="city"><option>Seattle</option><option>New York</option></select></label>
<label>Last observation<select id="lag"><option value="1">Yesterday</option><option value="2">Two days ago</option></select></label>
<label>As of midnight UTC<input id="date" type="date" min="2014-05-11" max="2016-01-02" value="2016-01-02"></label></div>
<label>Move through time<input id="range" type="range" min="0" max="601" value="601"></label>
<div class="controls"><button id="first">First day</button><button id="last">All outcomes</button></div>
<div role="status"><output id="status"></output><div class="stats" id="stats"></div></div>
<section><h2>Latest 14 forecasts by issue date</h2>
<p>Only settled forecasts enter the scores. Positive gain means lower Brier loss than the calendar month benchmark.</p>
<div class="scroll" tabindex="0" role="region" aria-label="Recent forecasts">
<table><thead><tr><th>Issue date</th><th>Seasonal</th><th>Month</th><th>Outcome</th><th>Reported</th></tr></thead><tbody></tbody></table>
</div></section>
<footer>These are reconstructions from NOAA-derived Vega Datasets for 2012–2015. The release times are illustrative. The archive lacks station identifiers, original release timestamps and revision history. The seasonal method uses the most recent known wet or dry state and observations near the target season. The month benchmark uses previous observations from that calendar month. Both use the same available dates. The two locations share the archive and years.</footer></main>
<script type="application/json" id="data">DATA_HERE</script>
<script>
const data=JSON.parse(document.querySelector('#data').textContent);
const byId=id=>document.getElementById(id),date=byId('date'),range=byId('range'),origin=Date.parse(date.min);
function item(parent,tag,text){const node=document.createElement(tag);node.textContent=text;parent.append(node);return node}
function update(){
 const day=date.value;
 if(!day||!date.validity.valid)return;
 range.value=(Date.parse(day)-origin)/86400000;
 range.setAttribute('aria-valuetext',day);
 const shown=data[byId('city').value][byId('lag').value].filter(r=>r[0]<=day);
 const settled=shown.filter(r=>r[1]<=day),n=settled.length;
 const loss=i=>settled.reduce((a,r)=>a+(r[i]-r[4])**2,0)/n;
 byId('status').textContent=day+' · '+n+' settled · '+(shown.length-n)+' pending';
 const stats=byId('stats');stats.replaceChildren();
 for(const [name,v] of [['Seasonal Brier',loss(2)],['Month Brier',loss(3)],['Gain',loss(3)-loss(2)]]){
   item(item(stats,'article',name),'strong',n?v.toFixed(6):'—')
 }
 const tbody=document.querySelector('tbody');tbody.replaceChildren();
 for(const [issued,stamp,p,q,y] of shown.slice(-14).reverse()){
   const row=tbody.insertRow(),known=stamp<=day;
   if(!known)row.className='pending';
   item(row,'th',issued).scope='row';
   for(const v of [(100*p).toFixed(2)+'%',(100*q).toFixed(2)+'%',known?(y?'≥ 1 mm':'< 1 mm'):'Pending',known?stamp:'—'])item(row,'td',v)
 }
}
function go(i){date.value=new Date(origin+i*86400000).toISOString().slice(0,10);update()}
range.oninput=()=>go(+range.value);
byId('first').onclick=()=>go(0);byId('last').onclick=()=>go(601);
date.oninput=byId('city').onchange=byId('lag').onchange=update;update()
</script></html>"""


if __name__ == "__main__":
    page = render(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf-8") as file:
        file.write(page)
