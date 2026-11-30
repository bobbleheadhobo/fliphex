// Render an explainer page to PNG at 2x: node render.js page.html out.png
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [page, out] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 420, height: 800 }, deviceScaleFactor: 2 });
  await p.goto('file://' + path.resolve(page));
  await p.screenshot({ path: out, fullPage: true });
  await b.close();
})();
