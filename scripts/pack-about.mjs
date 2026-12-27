// Usage: node scripts/pack-about.mjs <cut-out dir> <render dir> <portrait depth.webp> [scale dx dy]
// Joins the cut-out portrait (tools/hero/cutout.py --portrait) and the close view of the hero's room
// (tools/blender/hero_room.py --close) into public/scenes/about, so the zoom from the hero never changes picture.
// The portrait is cut from the seated person itself (person.png) unless the folder holds a separate portrait.png.
// scale dx dy move the depth, and a separate portrait with it, exactly over the hero's face; dx and dy are fractions
// of the width and height.
import { readFile, stat, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import sharp from 'sharp';

const [person, room, original, ...fit] = process.argv.slice(2);
if (!original) {
  console.error('Usage: node scripts/pack-about.mjs <cut-out dir> <render dir> <portrait depth.webp> [scale dx dy]');
  process.exit(1);
}
const [scale = 1, dx = 0, dy = 0] = fit.map(Number);
const OUT = 'public/scenes/about', LIMIT = 260; // KB, every image of the scene together
const SIZE = { width: 1920, height: 1080 };

/** The part of the picture that lies over the hero's landing frame, edges repeated where it falls short. */
async function lay(file, { width, height }) {
  const { width: w, height: h } = await sharp(file).metadata();
  const pad = Math.ceil(w * .02);
  const seen = { w: w * scale, h: h * scale };
  const left = Math.round(pad + w / 2 + dx * w - seen.w / 2), top = Math.round(pad + h / 2 + dy * h - seen.h / 2);
  const wide = await sharp(file).extend({ top: pad, bottom: pad, left: pad, right: pad, extendWith: 'copy' }).png().toBuffer();
  return sharp(wide).extract({ left, top, width: Math.round(seen.w), height: Math.round(seen.h) })
    .resize(width, height, { fit: 'fill', kernel: 'lanczos3' }).png().toBuffer();
}

// The same grade as the hero's room in pack-hero.mjs.
const wall = await sharp(join(room, 'close.png')).removeAlpha().linear(.96, 0)
  .resize(SIZE.width, SIZE.height, { fit: 'fill' }).png().toBuffer();
async function fromHero() {
  const { flyToX, flyToY, flyToZoom } = JSON.parse(await readFile('public/scenes/hero/preset.json', 'utf8')).camera;
  const { width: w, height: h } = await sharp(join(person, 'person.png')).metadata();
  const seen = { width: Math.round(w / flyToZoom), height: Math.round(h / flyToZoom) };
  console.log(`face cut from ${seen.width} px`);
  return sharp(join(person, 'person.png'))
    .extract({ left: Math.round(flyToX * w - seen.width / 2), top: Math.round(flyToY * h - seen.height / 2), ...seen })
    .resize(SIZE.width, SIZE.height, { fit: 'fill', kernel: 'lanczos3' }).sharpen({ sigma: 1.1, m1: .4, m2: 1.2 }).png().toBuffer();
}
const own = await stat(join(person, 'portrait.png')).then(() => true, () => false);
const portrait = own ? await lay(join(person, 'portrait.png'), SIZE) : await fromHero();
const finished = await sharp(wall).composite([{ input: portrait }]).png().toBuffer();
const files = {
  photo: sharp(finished).webp({ quality: 92, effort: 6, smartSubsample: true }),
  color: sharp(finished).resize(1600, 900, { fit: 'fill' }).webp({ quality: 84, effort: 6 }),
  depth: sharp(await lay(original, { width: 1600, height: 900 })).webp({ quality: 86, effort: 6 }),
};
let total = 0;
for (const [name, output] of Object.entries(files)) {
  const file = join(OUT, `${name}.webp`);
  await writeFile(file, await output.toBuffer());
  const kb = (await stat(file)).size / 1024;
  total += kb;
  console.log(`${name.padEnd(8)}${kb.toFixed(1)} KB`);
}
console.log(`total ${total.toFixed(0)} KB of ${LIMIT}`);
if (total > LIMIT) process.exit(1);
