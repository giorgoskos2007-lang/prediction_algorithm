"use strict";
const $ = id => document.getElementById(id);
const simulations = {
  repeat: ["Repetition", "The next bit repeats the previous bit 80% of the time."],
  xor: ["Two-bit XOR", "The next bit matches the exclusive OR of the last two bits 80% of the time."],
  switch: ["Switching", "The pattern alternates between repeating and flipping every 200 positions."],
  reversal: ["Reversal", "The sequence switches from 80% repeats to 80% flips when testing starts."],
  biased: ["Biased draws", "Independent draws with a 73% chance of one. The learner estimates the rate."],
  noise: ["Fair noise", "Independent fair draws. Past outcomes carry no predictive signal."],
};
const searchLabels = {delay:["Seven-bit lag","The bit matches the bit seven positions back 70% of the time."]};
for (const suffix of ["a","b","c"]) searchLabels["noise-"+suffix]=["Control "+suffix.toUpperCase(), simulations.noise[1]];
const examLabels = {
  rare:"Rare events", weak:"Weak signal", seasonal:"Seasonality", irregular:"Irregular shifts",
  drift:"Drift", return:"Recurrence", hidden:"Hidden state", corrupted:"Noisy records",
  interaction:"Interaction",
};
const fmt = n => n.toLocaleString("en-US");
const plural = (n, term) => n+" "+term+(n===1?"":"s");
const pct = n => (100*n).toFixed(2) + "%";
const signed = (n, d) => (n > 0 ? "+" : "") + n.toFixed(d);
const method = spec => spec.mode==="fundamentals" ? "Fundamentals" : spec.mode==="undirected" ? "Event search" : spec.aggregation ? "Online aggregate" : spec.source === "binary-v1" ? "Original" : "Guarded selection";
const label = key => examLabels[key]??(simulations[key]??searchLabels[key])[0];
const active = s => ["running","cancelling","saving"].includes(s);
let current, lastJob, timer, request = 0;
for (const key of Object.keys(simulations)) $("source").add(new Option(label(key), key));

function error(e) {
  $("error").textContent = e.message;
}
async function api(url, data) {
  const response = await fetch(url, data === undefined ? {} : {
    method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}
function row(body, cells) {
  const tr = body.insertRow();
  for (const cell of cells) tr.insertCell().textContent = cell;
  return tr;
}
function page(archive, focus=true) {
  $("workspace").hidden = archive;
  $("archive").hidden = !archive;
  $("title").textContent = archive ? "History" : "Forecast lab";
  $(archive ? "lab" : "history").removeAttribute("aria-current");
  $(archive ? "history" : "lab").setAttribute("aria-current","page");
  if (focus) $("title").focus();
}
function examHeader(data) {
  $("exam").hidden=!data.overview;
  if (!data.overview) return;
  const {overall,groups,warnings,regressions,excess_on_controls}=data.overview;
  const {selected}=data.protocol.profile;
  const gain=overall.previous.brier.gain;
  $("examSummary").textContent="The 55-expert learner used the "+selected+" starting weights. "+
    "Brier gain vs previous engine "+signed(gain.mean,6)+" ± "+gain.se.toFixed(6)+" SE.";
  $("examStats").replaceChildren();
  for (const [title,value] of [
    ["Current Brier",overall[selected].brier.loss],
    ["Previous Brier",overall.previous.brier.loss],
    ["New worlds · gain",groups.transfer?.previous.brier.gain.mean]
  ]) {
    if (value===undefined) continue;
    const div=document.createElement("div");
    div.textContent=title;
    const number=document.createElement("strong");
    number.textContent=value.toFixed(6);
    div.append(number);
    $("examStats").append(div);
  }
  const comparisons=regressions.length ? "Brier increased by over 0.001 vs the previous engine on "+
    regressions.map(label).join(", ")+". " : "No Brier regression over 0.001 vs the previous engine. ";
  $("examCaution").textContent=plural(warnings,"calibration warning")+". "+comparisons+
    plural(excess_on_controls.length,"independent control")+" exceeded the rate benchmark’s loss by over 0.001.";
}
async function show(id, focus=true) {
  const ticket = ++request;
  const data = await api(id ? "/api/runs/"+id : "/reference.json");
  if (ticket !== request) return;
  current = data;
  const {protocol:spec, results} = data;
  const {size,seeds,first_seed} = spec.plan;
  $("run").textContent = data.id ? "Run #"+data.id : "Reference run";
  $("method").textContent = method(spec);
  $("seeds").textContent = seeds+" seeds · "+first_seed+"–"+(first_seed+seeds-1);
  $("count").textContent = fmt(size/5*seeds*Object.keys(results).length)+" test forecasts";
  $("replay").hidden = !data.id;
  examHeader(data);
  $("model").textContent = data.overview ? "Learner" : spec.aggregation ? "Aggregate" : "Selected model";
  $("base").textContent = data.overview || spec.source === "stress-v1" ? "Training rate" : "50% benchmark";
  $("chart").replaceChildren();
  $("exact").replaceChildren();
  const max = Math.max(...Object.values(results).flatMap(r => [r.brier,r.baseline]));
  const limit = Math.max(0.3, Math.ceil(max*10)/10);
  const x = value => (100*value/limit)+"%";
  const axis = document.createElement("div");
  axis.className = "chartrow axis";
  const ticks = [0,1,2,3];
  axis.innerHTML = '<div></div><div>'+ticks.map(i=>'<span>'+(limit*i/3).toFixed(2)+'</span>').join("")+'</div><b>Brier</b>';
  $("chart").append(axis);
  for (const [key,r] of Object.entries(results)) {
    const button = document.createElement("button");
    button.className = "chartrow";
    button.dataset.key = key;
    button.innerHTML = '<span>'+label(key)+'</span><svg height="44" aria-hidden="true" overflow="visible">'+
      ticks.map(i=>'<line x1="'+x(limit*i/3)+'" x2="'+x(limit*i/3)+'" y1="0" y2="44" stroke="#e6e5ef"/>').join("")+
      '<line x1="0" x2="100%" y1="22" y2="22" stroke="#e0e1eb" />'+
      '<line x1="'+x(r.baseline)+'" x2="'+x(r.brier)+'" y1="22" y2="22" stroke="#aa9bf4" stroke-width="4"/>'+
      '<circle cx="'+x(r.baseline)+'" cy="22" r="8" fill="white" stroke="#657089" stroke-width="2"/>'+
      '<circle cx="'+x(r.brier)+'" cy="22" r="5.5" fill="#5842ce"/></svg><b>'+r.brier.toFixed(4)+'</b>';
    button.onclick = () => inspect(key);
    $("chart").append(button);
    row($("exact"),[label(key), r.brier.toFixed(7),r.baseline.toFixed(7),
      signed(r.baseline-r.brier,7),(r.gain_se??r.standard_error).toFixed(7)]);
  }
  inspect(results.switch ? "switch" : Object.keys(results)[0]);
  page(false,focus);
}
function inspect(key) {
  for (const button of $("chart").querySelectorAll("button"))
    button.setAttribute("aria-pressed",button.dataset.key===key);
  const r = current.results[key];
  $("scenario").textContent = label(key);
  $("detail").textContent=r.comparison ? (r.familiar?"Practice world · separate seeds":"World excluded from practice") : "Simulation detail";
  const description = current.protocol.descriptions?.[key]??(simulations[key]??searchLabels[key])[1];
  $("description").textContent = r.confirmed===undefined ? description :
    description.replace("80%", "70%")+" Confirmed in "+r.confirmed+" of "+current.protocol.plan.seeds+" trials.";
  $("score").textContent = r.brier.toFixed(4);
  $("benchmark").textContent = r.baseline.toFixed(4);
  const gain = r.baseline-r.brier;
  $("gain").textContent = Math.abs(gain)<0.00005 ? "≈ 0" : signed(gain,4);
  $("gain").className = Math.abs(gain)<0.00005 ? "" : gain>0 ? "good" : "bad";
  $("ranges").replaceChildren();
  let svg = '<svg viewBox="0 0 360 218" role="img" aria-label="Observed frequency versus forecast. Exact values below.">';
  for (let i=0;i<=4;i++) {
    const x=48+72*i, y=176-40*i;
    svg += '<path d="M48 '+y+'H336 M'+x+' 16V176" fill="none" stroke="#e7e8ee"/>'+
      '<g fill="#61677c" font-size="11"><text text-anchor="end" x="41" y="'+(y+4)+'">'+25*i+'%</text>'+
      '<text text-anchor="middle" x="'+x+'" y="194">'+25*i+'%</text></g>';
  }
  svg += '<path d="M48 176L336 16" stroke="#83899c" stroke-dasharray="5 4"/>'+
    '<g fill="#51576b" font-size="11"><text x="169" y="215">Forecast</text>'+
    '<text transform="translate(10 127) rotate(-90)">Observed</text></g>';
  let count=0;
  for (const b of r.calibration) {
    count+=b.count;
    const low=Math.round(b.lower*100);
    const cells=[low+"–"+(low+10)+"%",fmt(b.count)+(b.count<100?" · sparse":""),pct(b.predicted),pct(b.observed)];
    if (r.comparison) cells.push(pct(b.oracle));
    const values=row($("ranges"),cells);
    if (r.comparison) {
      const limits=row($("ranges"),[(b.flagged?"Warning · ":"")+"Limits "+pct(b.low)+"–"+pct(b.high)]);
      limits.cells[0].colSpan=5;
      limits.className=b.flagged?"limits warning":"limits";
      values.className="bin";
    }
    svg += '<circle cx="'+(48+288*b.predicted)+'" cy="'+(176-160*b.observed)+
      '" r="5" stroke="#5842ce" stroke-width="2" fill="'+(b.count<100?"white":"#5842ce")+'"/>';
  }
  $("truth").hidden=$("calwarning").hidden=!r.comparison;
  if (r.comparison) {
    $("calwarning").textContent=plural(r.warnings,"calibration warning")+". Expand the table for simulated true means and simultaneous uncertainty limits.";
  }
  $("plot").innerHTML=svg+"</svg>";
  $("calnote").textContent=fmt(count)+" forecasts. The dashed line marks perfect calibration. Open circles have fewer than 100 cases.";
  $("scores").innerHTML='<table><thead><tr><th>Model</th><th>Picks</th><th>Test Brier</th></tr></thead><tbody></tbody></table>';
  const body=$("scores").querySelector("tbody");
  if (r.comparison) {
    const headers=$("scores").querySelectorAll("th");
    headers[1].textContent="Brier";
    headers[2].textContent="Log loss";
    const extra=document.createElement("th");
    extra.textContent="Prob. MSE";
    headers[0].parentNode.append(extra);
    for (const [k,v] of Object.entries(r.comparison)) {
      row(body,[k+(k===r.chosen?" ✓":""),...["brier","log_loss","oracle_mse"].map(m=>v[m].loss.toFixed(5))]);
    }
    const note=document.createElement("p");
    note.textContent="✓ marks the prior chosen on validation. Probability MSE measures squared error against the true simulated probability. Lower is better for all three scores.";
    $("scores").append(note);
    return;
  }
  if (r.confirmed!==undefined) {
    const headers=$("scores").querySelectorAll("th");
    headers[0].textContent="Lag rule";
    headers[2].textContent="Confirmed";
    for (const [k,v] of Object.entries(r.winners)) row(body,[k,v,r.confirmations[k]??0]);
    $("scores").insertAdjacentHTML("beforeend","<p>^ combines two lags by exclusive OR. Confirmation requires improvement and a corrected fair-noise test.</p>");
    return;
  }
  for (const k of Object.keys(r.models??{0:0,1:0,2:0})) {
    row(body,[r.models?k:["Fair","One bit","Two bits"][k],r.winners[k]??0,r.models?r.models[k].toFixed(7):"—"]);
  }
  if (r.guarded!==undefined) row(body,["Guarded alone","—",r.guarded.toFixed(7)]);
  if (r.static!==undefined) row(body,["Static selector","—",r.static.toFixed(7)]);
  $("scores").insertAdjacentHTML("beforeend","<p>Picks count validation choices after any fallback. Test scores are for comparison only.</p>");
}
function tab(cal) {
  $("cal").hidden=!cal;
  $("scores").hidden=cal;
  $("calibration").setAttribute("aria-pressed",cal);
  $("models").setAttribute("aria-pressed",!cal);
}
async function historyView() {
  const ticket=++request;
  const records=await api("/api/runs");
  if (ticket!==request) return;
  $("records").replaceChildren();
  $("historyNote").textContent=records.length ? "Open a run to review its scores or repeat it exactly." : "No saved runs yet. Start an experiment to save it here.";
  for (const r of records) {
    const {plan,scenarios} = r.protocol;
    const tr=row($("records"),["",r.created,method(r.protocol),scenarios?.length===1?label(scenarios[0]):scenarios?.length??2,plan.seeds,fmt(plan.size)]);
    const open=document.createElement("button");
    open.textContent="#"+r.id+(r.parent?" · replay of #"+r.parent:"");
    open.onclick=()=>show(r.id).catch(error);
    tr.cells[0].append(open);
  }
  page(true);
}
async function monitor(job) {
  clearTimeout(timer);
  lastJob=job;
  const busy=active(job.state);
  $("new").disabled=$("replay").disabled=busy;
  $("cancel").disabled=job.state!=="running";
  $("job").hidden=!busy;
  if (busy) {
    $("progress").max=job.total;
    $("progress").value=job.done;
    $("status").textContent=job.state==="running" ? "Running · "+job.done+" / "+job.total+" trials" : job.state+"…";
    timer=setTimeout(()=>api("/api/job").then(monitor).catch(error),300);
  } else if (job.state==="complete") await show(job.run);
  else if (job.state==="failed") $("error").textContent=job.error;
}
async function start(settings) {
  $("error").textContent="";
  await monitor(await api("/api/job",settings));
}
$("history").onclick=()=>historyView().catch(error);
$("lab").onclick=()=>show(current?.id).catch(error);
$("models").onclick=()=>tab(false);
$("calibration").onclick=()=>tab(true);
$("new").onclick=()=>$("settings").showModal();
$("close").onclick=()=>$("settings").close();
$("source").onchange=()=>{
  const search=$("source").value==="discover";
  const exam=$("source").value==="exam";
  $("combine").hidden=search||exam;
  $("examNote").hidden=!exam;
  $("searchNote").hidden=!search;
  $("form").elements.protect.disabled=search||exam;
};
$("form").onsubmit=e=>{
  e.preventDefault();
  const data=Object.fromEntries(new FormData(e.target));
  for (const k of ["size","seeds","first_seed"]) data[k]=Number(data[k]);
  data.protect=!!data.protect;
  $("settings").close();
  start(data).catch(error);
};
$("replay").onclick=()=>start({replay:current.id}).catch(error);
$("cancel").onclick=()=>api("/api/cancel",{job:lastJob.job}).then(monitor).catch(error);
async function init() {
  const [records,job]=await Promise.all([api("/api/runs"),api("/api/job")]);
  await show(records[0]?.id,false);
  if (active(job.state)) await monitor(await api("/api/job"));
}
init().catch(error);
