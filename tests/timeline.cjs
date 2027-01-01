const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM});
  try {
    for (const width of [390, 1280]) {
      const page = await browser.newPage({viewport:{width,height:820}});
      const errors = [];
      page.on('pageerror', err => errors.push(err.message));
      await page.setContent(fs.readFileSync(process.argv[2], 'utf8'));
      assert(await page.evaluate(()=>document.body.scrollWidth <= innerWidth));
      assert.match(await page.locator('#status').textContent(), /600 settled · 0 pending/);
      assert.match(await page.locator('#stats').textContent(), /0.167290/);
      await page.locator('#first').click();
      assert.equal(await page.locator('tbody tr').count(),1);
      assert.match(await page.locator('tbody').textContent(),/Pending/);
      assert.doesNotMatch(await page.locator('tbody').textContent(),/1 mm/);
      await page.locator('#city').selectOption({label:'New York'});
      await page.locator('#lag').selectOption('2');
      await page.locator('#range').focus();
      await page.keyboard.press('ArrowRight');
      assert.match(await page.locator('#status').textContent(), /0 settled · 2 pending/);
      await page.keyboard.press('ArrowRight');
      assert.match(await page.locator('#status').textContent(), /1 settled · 2 pending/);
      await page.keyboard.press('End');
      assert.equal(await page.locator('#date').inputValue(), '2016-01-02');
      assert.match(await page.locator('#stats').textContent(), /-0.001880/);
      await page.locator('#lag').selectOption('1');
      assert.match(await page.locator('#stats').textContent(), /0.005491/);
      assert.deepEqual(errors,[]);
      console.log(width,'passed');
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(err=>{console.error(err); process.exitCode=1;});
