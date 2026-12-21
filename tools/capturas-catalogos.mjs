// Capturas de los cuatro catálogos y de la ficha de un modelo, en móvil y escritorio.
// Uso: node tools/capturas-catalogos.mjs <ruta a index.html> <carpeta de salida>
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const [file, out] = process.argv.slice(2);
const b = await chromium.launch();
for (const [tag, viewport] of [['m', { width: 390, height: 844 }], ['d', { width: 1440, height: 900 }]]) {
  const page = await b.newPage({ viewport, deviceScaleFactor: 1 });
  const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => m.type() === 'error' && errs.push(m.text()));
  page.on('requestfailed', r => errs.push('FAILED ' + r.url()));
  for (const site of ['polaris', 'cfmoto', 'talaria', 'remolques']) {
    await page.goto('file://' + file + '#' + site);
    await page.waitForTimeout(700);
    // se baja poco a poco para que carguen las fotos, y se captura la página entera
    const H = await page.evaluate(() => document.documentElement.scrollHeight);
    for (let y = 0; y < H; y += 700) { await page.evaluate(v => scrollTo(0, v), y); await page.waitForTimeout(90); }
    await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(300);
    await page.screenshot({ path: `${out}/${tag}-${site}.png`, fullPage: true });
    const over = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    await page.locator(`#${site} [data-model]`).nth(site === 'cfmoto' ? 1 : 2).click();
    await page.waitForTimeout(600);
    await page.screenshot({ path: `${out}/${tag}-${site}-ficha.png` });
    await page.goBack(); await page.waitForTimeout(400);
    const closed = await page.evaluate(() => !document.querySelector('[data-sheet]').open && location.hash);
    console.log(tag, site, 'alto', H, 'overflowX', over, 'atrás cierra la ficha y sigue en', closed);
  }
  await page.goto('file://' + file + '#tienda'); await page.waitForTimeout(600);
  await page.screenshot({ path: `${out}/${tag}-tienda.png` });
  console.log(tag, 'errors', errs);
  await page.close();
}
await b.close();
