// Usage: node scripts/pack-og.mjs
// Draws public/og.jpg, the picture shown when a link is shared, from the hero photo,
// and gives it a new address in prerender.ts so chat apps fetch it again.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { chromium } from '@playwright/test';
import sharp from 'sharp';

const SIZE = { width: 1200, height: 630 };
const CROP = { left: 150, top: 190, width: 1800, height: 945 }; // of the 2400 px hero photo
const url = (file, type) => `data:${type};base64,${readFileSync(file).toString('base64')}`;
const font = weight => `@font-face { font-family: Jakarta; font-weight: ${weight};
  src: url(${url(`public/fonts/plus-jakarta-sans-latin-${weight}-normal.woff2`, 'font/woff2')}); }`;
const photo = await sharp('public/scenes/hero/photo.webp').extract(CROP).resize(SIZE).modulate({ brightness: 1.12 }).png().toBuffer();

const browser = await chromium.launch({ channel: 'chrome' });
const page = await browser.newPage({ viewport: SIZE });
await page.setContent(`<style>${font(500)}${font(600)}
  body { margin: 0; height: 630px; font-family: Jakarta; color: #fff;
    background: linear-gradient(90deg, rgb(14 7 2 / .82), rgb(14 7 2 / .6) 28%, transparent 46%), url(data:image/png;base64,${photo.toString('base64')}); }
  div { position: absolute; left: 64px; bottom: 60px; }
  h1 { margin: 0; font-size: 84px; font-weight: 600; line-height: 1; letter-spacing: -.05em; }
  p { margin: 22px 0 0; font-size: 31px; font-weight: 500; letter-spacing: -.02em; color: #f1da75; }
</style><div><h1>Rifqi<br>Setiawan</h1><p>Software &amp; AI Engineer</p></div>`);
await page.evaluate(() => document.fonts.ready);
const file = await sharp(await page.screenshot()).jpeg({ quality: 84, mozjpeg: true }).toBuffer();
await browser.close();

writeFileSync('public/og.jpg', file);
const revision = createHash('sha256').update(file).digest('hex').slice(0, 12);
writeFileSync('scripts/prerender.ts', readFileSync('scripts/prerender.ts', 'utf8').replace(/\/og\.jpg(\?v=\w+)?/, `/og.jpg?v=${revision}`));
console.log(`og.jpg ${Math.round(file.length / 1024)} KB, ${revision}`);
