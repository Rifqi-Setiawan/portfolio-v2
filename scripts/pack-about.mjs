// Usage: node scripts/pack-about.mjs <cut-out dir> <render dir> <portrait depth.webp> [scale dx dy]
// Joins the cut-out portrait (tools/hero/cutout.py --portrait) and the close view of the hero's room
// (tools/blender/hero_room.py --close) into public/scenes/about, so the zoom from the hero never changes picture.
// plate.webp and layers.webp let the face turn a little before its wall, with the hero's own shader (src/gl/roomLayers.ts).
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
// Distance before the picture plane, in picture heights, as in pack-hero.mjs. The cheeks keep the hero's pivot, so the
// face turns about them: nose, glasses and collar come forward, ears and hair fall back, the wall stays well behind.
const RANGE = [-.44, .2], TILE = { width: 800, height: 450 }, PIVOT = .069, WALL = -.2, CHEEK = 137;
const store = z => Math.max(0, Math.min(255, Math.round(255 * (z - RANGE[0]) / (RANGE[1] - RANGE[0]))));
const alpha = await sharp(portrait).extractChannel('alpha').png().toBuffer();
const own8 = file => sharp(file).resize(TILE.width, TILE.height, { fit: 'fill' }).extractChannel(0).raw().toBuffer();
const [raw, solid] = [await own8(await lay(original, SIZE)), await own8(alpha)];
/** Gaussian blur in floats: the few grey steps of a face must become a smooth slope. */
function soften(source, sigma) {
  const { width, height } = TILE, r = Math.ceil(sigma * 3);
  const kernel = Array.from({ length: 2 * r + 1 }, (_, i) => Math.exp(-((i - r) ** 2) / (2 * sigma ** 2)));
  const pass = (from, step, along, limit) => Float32Array.from(from, (_, i) => {
    const at = along(i);
    let sum = 0, weight = 0;
    for (let k = Math.max(-r, -at); k <= Math.min(r, limit - 1 - at); k++) { sum += from[i + k * step] * kernel[k + r]; weight += kernel[k + r]; }
    return sum / weight;
  });
  return pass(pass(source, 1, i => i % width, width), width, i => Math.floor(i / width), height);
}
/** The person's depth alone, so the wall never leaks in; it carries on a little past the outline. */
// The two outlines differ by a few pixels: a grey this dark is still the wall, and so is the edge next to it.
const body = soften(Float32Array.from(solid, (v, i) => v > 200 && raw[i] > 80 ? 1 : 0), 2).map(v => v > .93 ? 1 : 0);
const smooth = sigma => {
  const sum = soften(Float32Array.from(raw, (d, i) => d * body[i]), sigma), weight = soften(body, sigma);
  return sum.map((v, i) => weight[i] > 1e-4 ? v / weight[i] : NaN);
};
const [fine, broad] = [smooth(1.6), smooth(17)];
const near = Uint8Array.from(broad, (wide, i) => {
  const d = Number.isNaN(fine[i]) ? wide : fine[i];
  if (Number.isNaN(d)) return store(PIVOT);
  const from = d - CHEEK, shape = from < 0 ? Math.max(from * .0012, -.06) : .06 * Math.tanh(from * .03);
  return store(PIVOT + shape + Math.max(-6, Math.min(12, d - wide)) * .0016);
});
const tile = data => sharp(Buffer.from(data), { raw: { ...TILE, channels: 1 } }).png().toBuffer();
const sheet = await sharp({ create: { width: 1600, height: 1352, channels: 3, background: '#000' } }).composite([
  { input: await sharp(alpha).resize(1600, 900, { fit: 'fill' }).png().toBuffer(), left: 0, top: 0 },
  { input: await tile(near), left: 0, top: 902 },
  { input: await tile(new Uint8Array(near.length).fill(store(WALL))), left: 800, top: 902 },
]).png().toBuffer();
const files = {
  plate: sharp(wall).resize(1600, 900, { fit: 'fill' }).webp({ quality: 80, effort: 6 }),
  layers: sharp(sheet).webp({ quality: 86, effort: 6 }),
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
