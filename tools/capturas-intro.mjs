// Capturas de la portada a distintas alturas del scroll, en móvil y escritorio.
// Uso: node tools/capturas-intro.mjs <ruta a index.html> <carpeta de salida>
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const [file, out] = process.argv.slice(2);
const b = await chromium.launch();
for (const [tag, viewport] of [['m', { width: 390, height: 844 }], ['d', { width: 1440, height: 900 }]]) {
  const page = await b.newPage({ viewport, deviceScaleFactor: 1 });
  const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => m.type() === 'error' && errs.push(m.text()));
  page.on('requestfailed', r => errs.push('FAILED ' + r.url()));
  await page.goto('file://' + file);
  await page.waitForTimeout(1900);
  const H = await page.evaluate(() => document.getElementById('intro').offsetHeight - innerHeight);
  for (const [i, p] of [0, 0.06, 0.2, 0.34, 0.5, 0.62, 0.67, 0.7, 0.74, 0.79, 0.83, 0.88, 0.92, 0.945, 0.965, 1].entries()) {
    await page.evaluate(y => scrollTo(0, y), Math.round(H * p)); await page.waitForTimeout(750);
    await page.screenshot({ path: `${out}/${tag}-intro-${String(i).padStart(2, '0')}.png` });
  }
  // en marcha: se desliza a ritmo de dedo mientras se hace la captura, para ver la estela y el polvo
  for (const [i, p] of [0.1, 0.36].entries()) {
    await page.evaluate(y => scrollTo(0, y), Math.round(H * p)); await page.waitForTimeout(300);
    await page.evaluate(() => { let n = 0; (function step() { scrollBy(0, 30); if (++n < 40) requestAnimationFrame(step); })(); });
    await page.waitForTimeout(160);
    await page.screenshot({ path: `${out}/${tag}-marcha-${i}.png` });
    await page.waitForTimeout(900);
  }
  console.log(tag, 'overflowX', await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), 'errors', errs);
  await page.close();
}
await b.close();
