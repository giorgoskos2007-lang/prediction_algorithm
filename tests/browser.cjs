// Optional Chromium integration test. Isolate both input modes from real history.
const {chromium} = require("playwright");
const {spawn,execFileSync} = require("node:child_process");
const {once} = require("node:events");
const {mkdtempSync, rmSync} = require("node:fs");
const {join} = require("node:path");
const assert = require("node:assert/strict");

async function scenario(browser, keyboard) {
  const folder = mkdtempSync(join(process.cwd(), "runs/ui-"));
  const db = join(folder,"temp.sqlite3");
  const errors = [];
  let server;
  async function launch() {
    server = spawn("python3",["-m","the_eye","--db",db,"serve","--port","0"]);
    const [line] = await once(server.stdout,"data");
    const page = await browser.newPage({viewport:{width:keyboard?1280:375,height:840}});
    page.on("pageerror", e=>errors.push(e.message));
    page.on("console", m=>{if(m.type()==="error") errors.push(m.text());});
    page.setDefaultTimeout(7000);
    await page.goto(line.toString().trim().split(" ").at(-1));
    await page.waitForSelector("#workspace");
    return page;
  }
  async function stop() {
    server.kill();
    await once(server,"exit");
    server=null;
  }
  try {
    let page=await launch();
    async function activate(selector) {
      if (!keyboard) return page.locator(selector).click();
      for (let i=0;i<45;i++) {
        if (await page.evaluate(s=>document.activeElement.matches(s),selector)) {
          assert(await page.evaluate(()=>getComputedStyle(document.activeElement).outlineStyle==="solid"));
          await page.keyboard.press("Enter");
          return;
        }
        await page.keyboard.press("Tab");
      }
      throw Error("Cannot reach "+selector);
    }
    const check = async (id,text) => page.waitForFunction(([s,t])=>document.querySelector(s).textContent.includes(t),[id,text]);
    assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
    await activate("#new");
    await activate("#form .primary");
    await check("#run","Run #1");
    await activate('[data-key="reversal"]');
    await check("#scenario","Reversal");
    await activate(".comparison summary");
    await page.waitForSelector("#exact tr");
    await activate("#models");
    await page.waitForSelector("#scores tr");
    await activate("#calibration");
    await activate("#cal summary");
    await page.waitForSelector("#ranges tr");
    const scores = await page.locator("#exact").textContent();
    const cli = execFileSync("python3",["-m","the_eye","--db",db,"show","1"],{encoding:"utf8"});
    const losses = [...cli.matchAll(/\| Brier ([0-9.]+) \| benchmark ([0-9.]+)/g)];
    assert.equal(losses.length,6);
    assert.deepEqual(await page.locator("#exact tr").evaluateAll(rows =>
      rows.map(row=>[row.cells[1].textContent,row.cells[2].textContent])),
      losses.map(m=>[m[1],m[2]]));
    await page.close();
    await stop();
    page=await launch();
    await activate("#history");
    await activate("#records button");
    await activate("#replay");
    await check("#run","Run #2");
    assert.equal(await page.locator("#exact").textContent(),scores);
    await activate("#history");
    await check("#records","replay of #1");
    if (keyboard) {
      await activate("#new");
      await page.keyboard.press("Tab");
      await page.keyboard.press("Home");
      await page.keyboard.press("ArrowDown");
      await page.waitForSelector("#searchNote");
      await activate("#form .primary");
      await check("#run","Run #3");
      await check("#method","Event search");
      await activate('[data-key="noise-c"]');
      await activate("#models");
      await check("#scores","Lag rule");
      await activate("#new");
      await page.keyboard.press("Tab");
      await page.keyboard.press("Home");
      await page.keyboard.press("ArrowDown");
      await page.keyboard.press("ArrowDown");
      await page.waitForSelector("#examNote");
      for (const value of ["100","2"]) {
        await page.keyboard.press("Tab");
        await page.keyboard.press("Control+a");
        await page.keyboard.type(value);
      }
      await activate("#form .primary");
      await check("#run","Run #4");
      await check("#method","Fundamentals");
      await page.waitForSelector("#examStats strong");
      await activate('[data-key="irregular"]');
      await check("#detail","excluded from practice");
      await activate("#models");
      await check("#scores","Prob. MSE");
      await activate("#calibration");
      await page.waitForSelector("#calwarning");
    }
    if (!keyboard) {
      await activate("#new");
      await activate("#form .primary");
      await activate("#cancel");
      await page.waitForSelector("#job",{state:"hidden"});
      await activate("#history");
      assert.equal(await page.locator("#records tr").count(),2);
    }
    assert.deepEqual(errors,[]);
    await page.close();
    console.log(keyboard?"Keyboard":"Mouse","start, inspect, restart, history and replay passed");
  } finally {
    if(server) await stop();
    rmSync(folder,{recursive:true,force:true});
  }
}
(async()=>{
  require("node:fs").mkdirSync("runs",{recursive:true});
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM || undefined});
  try { for(const mode of [true,false]) await scenario(browser,mode); }
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
