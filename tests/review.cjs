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
      assert.equal(await page.locator('#summary tbody tr').count(),28);
      assert(await page.evaluate(()=>document.body.scrollWidth <= innerWidth));
      await page.keyboard.press('Tab');
      await page.keyboard.press('Tab');
      await page.keyboard.press('Enter');
      const explore = page.frameLocator('#explore iframe');
      await explore.locator('#method').selectOption('formula');
      await explore.locator('#task').selectOption('1');
      assert.match(await explore.locator('#note').textContent(),/12 streams/);
      await page.getByRole('button',{name:'Seattle'}).click();
      const weather = page.frameLocator('#weather iframe');
      assert.equal(await weather.locator('details tbody tr').count(),600);
      await weather.locator('summary').first().click();
      assert(await weather.locator('details table').first().isVisible());
      await page.getByRole('button',{name:'Decision'}).click();
      assert(await page.locator('#summary').isVisible());
      assert.deepEqual(errors,[]);
      console.log(width,'passed');
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(err=>{console.error(err); process.exitCode=1;});
