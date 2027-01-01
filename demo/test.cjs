// From the repository root, run node demo/test.cjs DEMO.html EXAM_ID.
const assert=require("node:assert/strict");
const {chromium}=require("playwright");
const {execFileSync}=require("node:child_process");
const [path,run]=process.argv.slice(2);
const {readFileSync}=require("node:fs");
const learner=require("node:vm").runInThisContext(readFileSync("demo/learner.js","utf8")+";eyeLearner");
const saved=JSON.parse(execFileSync("python3",["-m","the_eye","export",run],{maxBuffer:256*1024*1024}));
assert.equal(saved.protocol.mode,"fundamentals");
let n=0,error=0;
for(const t of saved.trials){
  const m=learner(saved.protocol.experts);
  for(let i=0;i<t.observations.length;i++) {
    if(i===t.test_start) {
      const expected=Object.fromEntries(t.first_forecast.experts.map(e=>[e.name,e]));
      for(const e of m.explain()){
        assert(Math.abs(e.weight-expected[e.name].weight)<1e-10);
        assert(Math.abs(e.p-expected[e.name].probability)<1e-10);
      }
    }
    if(i>=t.test_start) {
      error=Math.max(error,Math.abs(m.predict()-t.forecasts[i-t.test_start]));
      n++;
    }
    m.update(+t.observations[i]);
  }
}
assert(error<1e-10);
console.log("Test forecasts compared",n,"max error",error);
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM || undefined});
 try {
  const page=await browser.newPage({viewport:{width:1366,height:940}});
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("console",m=>{if(m.type()==="error") errors.push(m.text());});
  page.on("request",r=>{if(!r.url().startsWith("file:")) errors.push(r.url());});
  page.setDefaultTimeout(5000);
  await page.setContent(readFileSync(path,"utf8"));
  await page.waitForSelector("#graph svg");
  if(process.env.CAPTURE) await page.screenshot({path:"runs/demo.png",fullPage:true});
  for (const name of saved.protocol.scenarios){
    await page.selectOption("#scenario",name);
    const trial=saved.trials.find(t=>t.scenario===name);
    assert.equal(await page.textContent("#chance"),(100*trial.forecasts[0]).toFixed(1)+"%");
    await page.click("#step");
    assert.equal(await page.textContent("#chance"),(100*trial.forecasts[1]).toFixed(1)+"%");
    await page.locator("#scrub").press("End");
    assert.equal(await page.textContent("#loss"),trial.brier.toFixed(4));
    await page.click("#reset");
  }
  await page.selectOption("#speed","80");
  await page.click("#play");
  await page.waitForFunction(()=>document.querySelector("#scrub").valueAsNumber>=2);
  await page.click("#play");
  await page.click("#back");
  await page.click("#full summary");
  await page.waitForSelector("#all .expert");
  assert.equal(await page.locator(".expert").count(),55);
  await page.click("#numbers summary");
  await page.click("#try");
  await page.fill("#bits","001x");
  assert(await page.isDisabled("#one"));
  await page.fill("#bits","0".repeat(2500));
  assert(await page.isDisabled("#zero"));
  await page.fill("#bits","110");
  await page.click("#one");
  assert.equal(await page.inputValue("#bits"),"1101");
  const bits="001001100101011001010111";
  await page.fill("#bits",bits);
  await page.locator("#bits").press("Enter");
  const expected=JSON.parse(execFileSync("python3",["-m","the_eye","predict",bits]));
  const text=(expected.probability*100).toFixed(1)+"%";
  assert.equal(await page.textContent("#chance"),text);
  await page.click("#one");
  assert.equal(await page.inputValue("#bits"),bits+"1");
  await page.click("#undo");
  assert.equal(await page.textContent("#chance"),text);
  await page.click("#alt");
  await page.click("#zero");
  assert.equal(await page.inputValue("#bits"),"01".repeat(12)+"0");
  await page.click("#exam");
  assert.equal(await page.locator("#rows tr").count(),saved.protocol.scenarios.length);
  await page.locator("#rows button").first().click();
  await page.click("#inspect");
  assert.equal(await page.inputValue("#scenario"),saved.protocol.scenarios[0]);
  for(const width of [320,375,768,1024]){
    await page.setViewportSize({width,height:800});
    for(const id of ["watch","try","exam"]){
      await page.click("#"+id);
      assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth),width+" "+id);
      if (process.env.CAPTURE && width===375 && id==="watch") {
        await page.selectOption("#scenario","seasonal");
        await page.click("#full summary");
        await page.click("#numbers summary");
        await page.screenshot({path:"runs/demo-mobile.png",fullPage:true});
      }
    }
  }
  assert.deepEqual(errors,[]);
  console.log("Offline replay, manual prediction, expert weights, results, narrow layouts passed.");
 } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
