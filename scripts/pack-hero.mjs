// Usage: node scripts/pack-hero.mjs <cut-out dir> <render dir> <original depth.webp>
// Joins the cut-out (tools/hero/cutout.py) and the room (tools/blender/hero_room.py) into public/scenes/hero.
import { readdir, stat, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import sharp from 'sharp';

const [person, room, original] = process.argv.slice(2);
if (!original) {
  console.error('Usage: node scripts/pack-hero.mjs <cut-out dir> <render dir> <original depth.webp>');
  process.exit(1);
}
const OUT = 'public/scenes/hero';
const LIMIT = 550; // KB, every image of the scene together
const SIZE = { width: 1600, height: 900 }, TILE = { width: 800, height: 450 };

// How far a surface stands before (+) or behind (-) the picture plane, in picture heights. The person's own
// depth map times the preset's depth.scale gives this directly; the room is measured in Blender (1/metre).
// Soles and chair feet, where both are known, lie on one line: that ties the two together.
const SCALE = .16, FACE = { inverse: .1683, z: .069 }, NEARER = 1.54, FARTHER = 5.2;
const RANGE = [-.44, .2]; // stored as 0..255; see ROOM in src/core/timings.ts
const inverse = grey => grey * (1 / 2.4 - 1 / 14) + 1 / 14;
const place = i => FACE.z + (i - FACE.inverse) * (i > FACE.inverse ? NEARER : FARTHER);
const store = z => Math.max(0, Math.min(255, Math.round(255 * (z - RANGE[0]) / (RANGE[1] - RANGE[0]))));

async function roomDepth({ width, height }) {
  const { data, info } = await sharp(join(room, 'depth-back.png')).resize(width, height, { fit: 'fill' })
    .toColourspace('grey16').raw({ depth: 'ushort' }).toBuffer({ resolveWithObject: true });
  const wide = new Uint16Array(data.buffer, data.byteOffset, data.length / 2);
  return Float32Array.from({ length: width * height }, (_, i) => inverse(wide[i * info.channels] / 65535));
}
function grow(source, { width, height }, r) {
  const pass = (from, step, along, limit) => Uint8Array.from(from, (_, i) => {
    const at = along(i);
    let most = 0;
    for (let k = Math.max(-r, -at); k <= Math.min(r, limit - 1 - at); k++) most = Math.max(most, from[i + k * step]);
    return most;
  });
  return pass(pass(source, 1, i => i % width, width), width, i => Math.floor(i / width), height);
}
const grey = (file, { width, height }) => sharp(file).resize(width, height, { fit: 'fill' }).extractChannel(0).raw().toBuffer();
const image = (data, size) => sharp(Buffer.from(data), { raw: { ...size, channels: 1 } });

// A touch darker than rendered: keeps the title at 3:1 over the window and the scroll hint at 4.5:1 over the floor.
const plate = await sharp(join(room, 'plate.png')).removeAlpha().linear(.96, 0).png().toBuffer();
const full = await sharp(join(person, 'person.png')).metadata();
const cut = await sharp(join(person, 'person.png')).png().toBuffer();
const width = Math.min(full.width, 2400), height = Math.round(width * full.height / full.width);
const finished = await sharp(plate).resize(width, height, { fit: 'fill' })
  .composite([{ input: await sharp(cut).resize(width, height, { fit: 'fill' }).png().toBuffer() }]).png().toBuffer();

const mask = await sharp(cut).extractChannel('alpha').resize(SIZE.width, SIZE.height, { fit: 'fill' }).raw().toBuffer();
const [own, whole, floor] = [await grey(original, SIZE), await grey(join(person, 'person-depth.png'), SIZE), await roomDepth(SIZE)];
// For the dots: the person as before, the room only as far as it stands out; the back wall stays almost black.
const dots = Uint8Array.from(own, (d, i) => mask[i] > 127 ? Math.max(d, whole[i] - 16)
  : Math.round(255 * Math.min(1, Math.max(place(floor[i]) / SCALE, .02 + .12 * Math.min(1, (floor[i] - 1 / 14) / .097)))));

const near = Uint8Array.from(await grey(join(person, 'person-depth.png'), TILE), d => store(d / 255 * SCALE));
// Thin things (stool legs, stems, lamp) carry their surroundings along; the soft slope between hides the seam.
const far = grow(Uint8Array.from(await roomDepth(TILE), i => store(place(i))), TILE, 6);
// One grey sheet: cut-out on top, depth of the person and of the empty room side by side below.
const sheet = await sharp({ create: { width: 1600, height: 1352, channels: 3, background: '#000' } }).composite([
  { input: await image(mask, SIZE).png().toBuffer(), left: 0, top: 0 },
  { input: await image(near, TILE).png().toBuffer(), left: 0, top: 902 },
  { input: await image(far, TILE).blur(5).png().toBuffer(), left: 800, top: 902 },
]).png().toBuffer();

const files = {
  photo: sharp(finished).webp({ quality: 86, effort: 6, smartSubsample: true }),
  color: sharp(finished).resize(1600, 900, { fit: 'fill' }).webp({ quality: 78, effort: 6 }),
  depth: image(dots, SIZE).toColourspace('srgb').webp({ quality: 88, effort: 6 }),
  'case-poster': sharp(finished).resize(800, 450, { fit: 'fill' }).blur(3.5).webp({ quality: 74, effort: 6 }),
  plate: sharp(plate).resize(1600, 900, { fit: 'fill' }).webp({ quality: 80, effort: 6 }),
  layers: sharp(sheet).webp({ quality: 86, effort: 6 }),
  front: sharp(join(room, 'front.png')).resize(960, 540, { fit: 'fill' }).webp({ quality: 72, alphaQuality: 80, effort: 6 }),
};
for (const [name, output] of Object.entries(files)) await writeFile(join(OUT, `${name}.webp`), await output.toBuffer());
let total = 0;
for (const name of (await readdir(OUT)).filter(name => name.endsWith('.webp'))) {
  const kb = (await stat(join(OUT, name))).size / 1024;
  total += kb;
  console.log(`${name.padEnd(18)}${kb.toFixed(1)} KB`);
}
console.log(`total ${total.toFixed(0)} KB of ${LIMIT}`);
if (total > LIMIT) process.exit(1);
