// Rasterise a KiCad SVG export (Playwright/Chromium). usage: node svg2png.mjs in.svg out.png [width]
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const [,, inp, out, w] = process.argv;
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: +(w || 1600), height: 1000 } });
const svg = fs.readFileSync(inp, 'utf8').replace('<svg', '<svg style="width:100%;height:auto;display:block"');
await p.setContent(`<html><body style="margin:0;background:#0f1418">${svg}</body></html>`);
await (await p.$('svg')).screenshot({ path: out, timeout: 300000 });
await b.close();
