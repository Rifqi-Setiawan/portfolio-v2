// Usage: node scripts/pack-cover.mjs <render dir> <slug>
// Turns the Blender passes (see tools/blender/kit.py) into the four files a layered cover needs.
import { createHash } from 'node:crypto';
import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import sharp from 'sharp';

const [dir, slug] = process.argv.slice(2);
if (!dir || !/^[a-z0-9-]+$/.test(slug ?? '')) {
  console.error('Usage: node scripts/pack-cover.mjs <render dir> <slug>');
  process.exit(1);
}
const BUDGET = { 'cover-1200': 90, 'cover-2000': 220, 'cover-plate': 35, 'cover-depth': 20 }; // KB
const TILE = { width: 600, height: 338 };

/** Blender writes 16-bit grey; WebP holds 8. */
async function grey(file) {
  const { data, info } = await sharp(join(dir, file)).resize(TILE.width, TILE.height, { kernel: 'nearest', fit: 'fill' })
    .toColourspace('grey16').raw({ depth: 'ushort' }).toBuffer({ resolveWithObject: true });
  const wide = new Uint16Array(data.buffer, data.byteOffset, data.length / 2);
  return Uint8Array.from({ length: TILE.width * TILE.height }, (_, i) => Math.round(wide[i * info.channels] / 257));
}

/** Grow every device's depth outwards, so its outline moves as one piece with it. */
function spread(depth) {
  const { width, height } = TILE;
  // Pixels on an outline mix the device with nothing, so their value is meaningless: trust only the inside.
  const inside = (i, r = 2) => {
    const x = i % width, y = (i - x) / width;
    for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
      const nx = x + dx, ny = y + dy;
      if (nx >= 0 && nx < width && ny >= 0 && ny < height && !source[ny * width + nx]) return false;
    }
    return true;
  };
  const source = Uint8Array.from(depth);
  const distance = Float32Array.from(depth, (_, i) => inside(i) ? 0 : Infinity);
  const visit = (i, j, step) => {
    if (distance[j] + step < distance[i]) { distance[i] = distance[j] + step; depth[i] = depth[j]; }
  };
  for (let pass = 0; pass < 2; pass++) {
    for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
      const i = y * width + x;
      if (x) visit(i, i - 1, 1);
      if (y) { visit(i, i - width, 1); if (x) visit(i, i - width - 1, 1.41); if (x < width - 1) visit(i, i - width + 1, 1.41); }
    }
    for (let y = height - 1; y >= 0; y--) for (let x = width - 1; x >= 0; x--) {
      const i = y * width + x;
      if (x < width - 1) visit(i, i + 1, 1);
      if (y < height - 1) { visit(i, i + width, 1); if (x) visit(i, i + width - 1, 1.41); if (x < width - 1) visit(i, i + width + 1, 1.41); }
    }
  }
  return depth;
}
const tile = (data, blur) => sharp(data, { raw: { ...TILE, channels: 1 } }).blur(blur).png().toBuffer();

const scene = await sharp(join(dir, 'scene.png')).composite([{ input: join(dir, 'screens.png') }]).removeAlpha().png().toBuffer();
// One grey sheet: the 1200x675 cut-out on top, front and back depth side by side below (see carousel.ts).
const sheet = await sharp({ create: { width: 1200, height: 1014, channels: 3, background: '#000' } }).composite([
  { input: await sharp(join(dir, 'mask.png')).extractChannel('alpha').resize(1200, 675).png().toBuffer(), left: 0, top: 0 },
  { input: await tile(spread(await grey('depth-front.png')), 1.2), left: 0, top: 676 },
  { input: await tile(await grey('depth-back.png'), 2), left: TILE.width, top: 676 },
]).png().toBuffer();
const files = {
  'cover-2000': await sharp(scene).webp({ quality: 84, effort: 6, smartSubsample: true }).toBuffer(),
  'cover-1200': await sharp(scene).resize(1200).sharpen({ sigma: .5 }).webp({ quality: 82, effort: 6, smartSubsample: true }).toBuffer(),
  'cover-plate': await sharp(join(dir, 'plate.png')).removeAlpha().resize(1200).webp({ quality: 74, effort: 6 }).toBuffer(),
  'cover-depth': await sharp(sheet).webp({ quality: 82, effort: 6 }).toBuffer(),
};
const out = join('public/media', slug);
await mkdir(out, { recursive: true });
let over = false;
for (const [name, data] of Object.entries(files)) {
  const kb = data.length / 1024;
  over ||= kb > BUDGET[name];
  await writeFile(join(out, `${name}.webp`), data);
  console.log(`${name}.webp  ${kb.toFixed(1)} KB${kb > BUDGET[name] ? `  over ${BUDGET[name]} KB` : ''}`);
}
// The revisions the content tests expect: one for both cover sizes, one for the pair of layers.
const revision = (...names) => {
  const hash = createHash('sha256');
  for (const name of names) hash.update(files[name]);
  return hash.digest('hex').slice(0, 12);
};
const layers = revision('cover-plate', 'cover-depth');
console.log(`cover: '/media/${slug}/cover-1200.webp?v=${revision('cover-1200', 'cover-2000')}',`);
console.log(`layers: { plate: '/media/${slug}/cover-plate.webp?v=${layers}', depth: '/media/${slug}/cover-depth.webp?v=${layers}' },`);
if (over) process.exit(1);
