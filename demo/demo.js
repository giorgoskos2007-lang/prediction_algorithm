"use strict";
const $=id=>document.getElementById(id);
const data=JSON.parse($("data").textContent);
const names={
  noise:"Fair noise", biased:"Biased draws", rare:"Rare events", repeat:"Repetition",
  xor:"Two-bit XOR", delay:"Seven-bit lag", seasonal:"Seasonality", weak:"Weak signal",
  switch:"Switching", irregular:"Irregular shifts", drift:"Gradual drift", return:"Recurrence",
  hidden:"Hidden state", corrupted:"Noisy records", interaction:"Interacting lags", reversal:"Abrupt reversal"
};
const fmt=n=>n.toLocaleString("en-US");
const pct=p=>p==null?"—":(100*p).toFixed(1)+"%";
const fixed=p=>p.toFixed(5);
const gain=p=>(p>0?"+":"")+p.toFixed(5);
const labels={fair:"Fair coin",rate:"Overall rate",jump:"Changing rate","jump-match":"Changing repeats",
  reverse:"Rate reversal","reverse-match":"Repeat reversal"};
function human(k) {
  const [type,n,decay]=k.split("-");
  if (labels[k]) return labels[k];
  if (type==="phase") return n+"-step cycle";
  if (type==="context") return "Last "+n+" bit"+(n==="1"?"":"s");
  if (type==="match") return n.includes("^")?"XOR of lags "+n.replaceAll("^",", "):"Lag "+n;
  return (n==="0"?"Recent rate":"Recent transitions")+(decay==="0.9"?" · fast":" · slow");
}
function describe(name) {
  if(name==="fair") return "This model always predicts a 50% chance of a 1. It can carry the most weight when patterns are weak.";
  if(name==="rate") return "This model estimates how often a 1 has appeared so far. It gives each outcome half a count at the start.";
  if(name.startsWith("phase")) return "This model groups observations by their position in a cycle of "+name.split("-")[1]+" steps. It uses earlier observations at the same phase.";
  if(name.startsWith("match")) return "This model tracks how often the next bit agrees with "+(name.includes("^")?"the exclusive OR of several earlier bits.":"the bit "+name.split("-")[1]+" positions back.");
  if(name.startsWith("context")) return "This model finds earlier occurrences of the same ending and counts how often a 1 followed.";
  if(name.startsWith("recent")) return "This model gives recent outcomes more influence and discounts older evidence after each observation.";
  return "This model tracks a changing "+(name.endsWith("match")?"chance of repeating the previous bit.":"chance of seeing a 1.")+
    (name.startsWith("reverse")?" It allows that tendency to reverse direction.":" It allows the rate to jump to a new level.");
}
let view="watch", world=data.replay.seasonal?"seasonal":Object.keys(data.replay)[0];
let own="00110011001100110011", index=data.replay[world].start, timer, frame;
let chosen="drift" in data.replay?"drift":world;
const cache=new Map();
for (const k of Object.keys(data.replay)) $("scenario").add(new Option(names[k],k));
$("scenario").value=world;

// Store pre-outcome predictions. The model receives only the prefix through t-1.
function calculate(bits, first, last) {
  const model=eyeLearner(data.model), frames=[];
  for(let t=0;t<=last;t++) {
    if(t>=first) frames.push({p:model.predict(),experts:model.explain()});
    if(t<last) model.update(Number(bits[t]));
  }
  return frames;
}
function replayFrames() {
  if (!cache.has(world)) {
    const s=data.replay[world];
    if(cache.size>=3) cache.delete(cache.keys().next().value);
    cache.set(world,calculate(s.bits,s.first,s.bits.length));
  }
  return cache.get(world);
}
function row(body, cells) {
  const r=body.insertRow();
  for (const cell of cells) r.insertCell().textContent=cell;
  return r;
}
function renderChart() {
  if(!frame || view==="exam") return;
  const g=$("graph"), w=g.clientWidth, h=g.clientHeight;
  const x=i=>43+(w-58)*i/Math.max(1,frame.series.length-1);
  const y=p=>12+(1-p)*(h-43);
  const n=frame.series.length;
  let svg='<svg aria-hidden="true" fill="none" font-size="11">';
  for (let i=0;i<=4;i++) {
    const at=y(i/4);
    svg+='<path d="M43 '+at+'H'+(w-15)+'" stroke="var(--line)"/>'+
      '<text x="35" y="'+(at+4)+'" text-anchor="end" fill="var(--dim)">'+25*i+'%</text>';
  }
  const ticks=Math.min(w<450?2:4,n-1);
  for (let i=0;i<=ticks;i++) {
    const j=Math.round(i*(n-1)/Math.max(1,ticks));
    svg+='<text x="'+x(j)+'" y="'+(h-8)+'" text-anchor="middle" fill="var(--dim)">'+(frame.first+j)+'</text>';
  }
  const boundary=data.replay[world].start-frame.first;
  if (view==="watch" && boundary>0 && boundary<n) {
    svg+='<path d="M'+x(boundary)+' 12V'+y(0)+'" stroke="var(--dim)" stroke-dasharray="2 4"/>';
  }
  function line(key,color,dash) {
    const items=frame.series.filter(a=>a[key]!=null);
    if (!items.length) return;
    const points=items.map((a,i)=>x(i)+","+y(a[key])).join(" ");
    svg+='<polyline stroke="'+color+'" stroke-width="'+(dash?2:2.7)+'" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="'+dash+'" points="'+points+'"/>';
    const last=items.length-1;
    svg+='<circle cx="'+x(last)+'" cy="'+y(items[last][key])+'" r="'+(dash?3:4.5)+'" fill="'+color+'"/>';
  }
  line("truth","var(--teal)","5 5");
  line("p","var(--violet)","none");
  g.innerHTML=svg+"</svg>";
}
function expertList(host, experts) {
  host.replaceChildren();
  for (const e of experts) {
    const div=document.createElement("div");
    div.className="expert";
    for(const text of [human(e.name), e.weight<0.0005?"<0.05%":pct(e.weight),pct(e.p)]) {
      const col=document.createElement("span");
      col.textContent=text;
      div.append(col);
    }
    const bar=document.createElement("div");
    bar.className="meter";
    const fill=document.createElement("div");
    fill.style.width=(100*e.weight)+"%";
    bar.append(fill);
    host.append(div,bar);
  }
}
function table() {
  $("values").replaceChildren();
  frame.series.forEach((v,i)=>{
    const cells=[frame.first+i,pct(v.p)];
    if(view==="watch") cells.push(pct(v.truth));
    cells.push(v.actual??"Pending");
    row($("values"),cells);
  });
}
function display() {
  const isReplay=view==="watch", s=data.replay[world];
  const bits=isReplay?s.bits:own, t=isReplay?index:own.length;
  const first=Math.max(0,t-40);
  const frames=isReplay?replayFrames():calculate(bits,first,t);
  const origin=isReplay?s.first:first;
  const current=frames[t-origin];
  const series=frames.slice(first-origin,t-origin+1).map((v,i)=>({
    p:v.p,truth:isReplay?s.truth[first+i-origin]:null,actual:first+i<t?bits[first+i]:null
  }));
  frame={first,series,experts:current.experts};
  $("position").textContent="Position "+fmt(t);
  $("chance").textContent=pct(current.p);
  $("oracle").textContent=pct(series.at(-1).truth);
  $("truth").hidden=$("trueHead").hidden=!isReplay;
  $("errorLabel").textContent=isReplay?"Test Brier":"Bits seen";
  let loss=0;
  if(isReplay) for(let j=s.start;j<t;j++) loss+=(frames[j-s.first].p-Number(bits[j]))**2;
  $("loss").textContent=isReplay?(t===s.start?"—":(loss/(t-s.start)).toFixed(4)):fmt(t);
  $("recent").replaceChildren();
  for (const bit of bits.slice(Math.max(0,t-18),t)+"?") {
    const b=document.createElement("span");
    b.className=bit==="1"?"on":bit==="?"?"next":"";
    b.textContent=bit;
    $("recent").append(b);
  }
  $("last").textContent=t?"Last bit · "+bits[t-1]:"No history";
  if (isReplay) {
    $("scrub").max=s.bits.length-s.start;
    $("scrub").value=t-s.start;
    $("at").textContent=t===bits.length?"Replay complete":"Outcomes revealed";
    $("length").textContent=(t-s.start)+" / "+(bits.length-s.start);
    $("step").disabled=t===bits.length;
    $("back").disabled=t===s.start;
    $("reset").disabled=t===s.start&&!timer;
  } else {
    $("bits").value=own;
    updateButtons();
  }
  renderChart();
  if($("numbers").open) table();
  expertList($("leaders"),current.experts.slice(0,5));
  if($("full").open) expertList($("all"),current.experts.slice(5));
  const lead=current.experts[0].name;
  $("focusTitle").textContent="Leading expert · "+human(lead);
  $("explanation").textContent=describe(lead);
  if(!timer) $("status").textContent="After "+t+" bits, chance of a one is "+pct(current.p)+".";
}
function stop() {
  clearInterval(timer);
  timer=null;
  $("play").textContent="▶ Play";
}
function seek(t) {
  stop();
  index=t;
  display();
}
function selectWorld(name) {
  stop();
  world=name;
  $("scenario").value=world;
  const s=data.replay[world], r=data.results[world];
  index=s.start;
  $("subtitle").textContent=s.description+" Seed "+data.plan.first_seed+".";
  $("scoreTitle").textContent=names[name]+" · "+data.plan.seeds+" seeds";
  $("scoreNote").textContent="Average test Brier "+fixed(r.brier)+" vs "+fixed(r.comparison.previous.brier.loss)+
    " for the previous engine. Lower is better.";
  display();
}
function change(next) {
  stop();
  view=next;
  for(const key of ["watch","try","exam"]) {
    if(key===next) $(key).setAttribute("aria-current","page");
    else $(key).removeAttribute("aria-current");
  }
  $("title").textContent={watch:"Forecast replay",try:"Try your own sequence",exam:"Exam results"}[view];
  $("lab").hidden=next==="exam";
  $("results").hidden=next!=="exam";
  $("scenarioLabel").hidden=$("scorecard").hidden=$("transport").hidden=next!=="watch";
  $("custom").hidden=$("append").hidden=next!=="try";
  if(next==="exam") {
    $("subtitle").textContent=Object.keys(data.results).length+" simulations · "+data.plan.seeds+" seeds each · "+data.plan.size+" bits per sequence";
    showScores();
  } else {
    $("subtitle").textContent=next==="watch"?data.replay[world].description+" Seed "+data.plan.first_seed+".":
      "What happens to the forecast when you change the pattern?";
    display();
  }
}
function showScores() {
  $("totals").replaceChildren();
  $("cases").textContent=fmt(Object.values(data.results).reduce((s,r)=>s+r.count,0))+" test forecasts";
  const values=data.overview.overall;
  for (const [title,value] of [["The Eye",values.default.brier.loss],["Previous",values.previous.brier.loss],["Training rate",values.rate.brier.loss]]) {
    const el=document.createElement("div");
    el.textContent=title;
    const score=document.createElement("strong");
    score.textContent=fixed(value);
    el.append(score);
    $("totals").append(el);
  }
  $("rows").replaceChildren();
  for (const [key,r] of Object.entries(data.results)) {
    const baseline=r.comparison.previous.brier.loss, diff=baseline-r.brier;
    const tr=row($("rows"),["",fixed(r.brier),fixed(baseline),gain(diff),r.warnings]);
    tr.dataset.key=key;
    tr.cells[3].className=diff>0?"positive":"negative";
    const pick=document.createElement("button");
    pick.textContent=names[key];
    pick.onclick=()=>calibration(key,true);
    tr.cells[0].append(pick);
  }
  calibration(chosen);
}
function calibration(k,scroll=false) {
  chosen=k;
  for(const r of $("rows").rows) {
    r.classList.toggle("active",r.dataset.key===k);
    r.querySelector("button").setAttribute("aria-pressed",r.dataset.key===k);
  }
  $("binTitle").textContent=names[k]+" · Calibration";
  const r=data.results[k];
  $("binNote").textContent=fmt(r.count)+" test observations. "+data.replay[k].description;
  $("cal").replaceChildren();
  for (const b of r.calibration) {
    const low=Math.round(100*b.lower);
    const tr=row($("cal"),[low+"–"+(low+10)+"%",fmt(b.count)+(b.sparse?" · sparse":""),pct(b.predicted),
      pct(b.observed),pct(b.oracle),pct(b.low)+"–"+pct(b.high)+(b.flagged?" · warning":"")]);
    if (b.flagged) tr.className="negative";
  }
  if(scroll) {
    $("bins").scrollIntoView({block:"start"});
    $("inspect").focus({preventScroll:true});
  }
}
for(const k of ["watch","try","exam"]) $(k).onclick=()=>change(k);
$("see").onclick=()=>{chosen=world;change("exam");$("exam").focus();};
$("inspect").onclick=()=>{change("watch");selectWorld(chosen);$("watch").focus();};
$("scenario").onchange=e=>selectWorld(e.target.value);
$("numbers").ontoggle=()=>{if($("numbers").open)table();};
$("full").ontoggle=()=>{if($("full").open)expertList($("all"),frame.experts.slice(5));};
$("scrub").oninput=e=>seek(data.replay[world].start+e.target.valueAsNumber);
$("step").onclick=()=>seek(index+1);
$("back").onclick=()=>seek(index-1);
$("reset").onclick=()=>seek(data.replay[world].start);
function play() {
  if(index===data.replay[world].bits.length) index=data.replay[world].start;
  $("play").textContent="Ⅱ Pause";
  timer=setInterval(()=>{
    index++;
    if (index===data.replay[world].bits.length) stop();
    display();
  },Number($("speed").value));
  display();
}
$("play").onclick=()=>{if(timer){stop();display();}else play();};
$("speed").onchange=()=>{if(timer){stop();play();}};
document.addEventListener("visibilitychange",()=>{if(document.hidden)stop();});
function setOwn(bits) {
  own=bits;
  display();
}
$("form").onsubmit=e=>{e.preventDefault();setOwn($("bits").value);};
function updateButtons() {
  const bits=$("bits").value;
  const invalid=/[^01]/.test(bits);
  $("zero").disabled=$("one").disabled=invalid||bits.length>=$("bits").maxLength;
  $("undo").disabled=invalid||!bits.length;
}
$("bits").oninput=updateButtons;
$("one").onclick=()=>setOwn($("bits").value+"1");
$("zero").onclick=()=>setOwn($("bits").value+"0");
$("undo").onclick=()=>setOwn($("bits").value.slice(0,-1));
$("alt").onclick=()=>setOwn("01".repeat(12));
$("blocks").onclick=()=>setOwn("0011".repeat(7));
$("ones").onclick=()=>setOwn("1110111111110111011111110111");
selectWorld(world);
