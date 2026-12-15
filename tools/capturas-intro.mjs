import { createRequire } from 'module';
const require = createRequire('/usr/local/lib/node_modules/');
let pw; try { pw = require('playwright'); } catch { pw = require(process.env.PW); }
const { chromium } = pw;
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const page = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => m.type()==='error' && errs.push(m.text()));
await page.goto('file://' + process.argv[2]);
await page.waitForTimeout(800);
const H = await page.evaluate(() => document.getElementById('intro').offsetHeight - innerHeight);
for (const [i, p] of [0, 0.04, 0.18, 0.3, 0.54, 0.8, 0.88, 0.94, 1].entries()) {
  await page.evaluate(y => scrollTo(0, y), Math.round(H * p)); await page.waitForTimeout(450);
  await page.screenshot({ path: `${process.argv[3]}/intro-${i}.png` });
}
await page.evaluate(() => scrollTo(0, document.getElementById('tienda').offsetTop - 300)); await page.waitForTimeout(500);
await page.screenshot({ path: `${process.argv[3]}/elige.png` });
console.log('overflowX', await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), 'errors', errs);
await b.close();
