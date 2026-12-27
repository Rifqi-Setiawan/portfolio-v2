import { readdirSync, statSync } from 'node:fs';
import { expect, it } from 'vitest';
import { ROOM } from '../../src/core/timings';
import { cameraReach, roomShift } from '../../src/gl/roomLayers';

/** Pixels something at depth z travels while the pointer crosses the whole screen (1536 x 864). */
function sweep(z: number) {
  const reach = cameraReach(1, 1, 1);
  const at = (pointer: number) => roomShift({ x: pointer * reach, y: 0 }, 1, 16 / 9, 1).x * (z - ROOM.pivot) * 1536;
  return Math.abs(at(1) - at(-1));
}

it('moves the back wall 20-28 px and the face at most 3 px', () => {
  expect(sweep(ROOM.wall)).toBeGreaterThan(20);
  expect(sweep(ROOM.wall)).toBeLessThan(28);
  for (const face of [.06, .069, .078]) expect(sweep(face)).toBeLessThan(3);
  expect(sweep(ROOM.front)).toBeGreaterThan(sweep(ROOM.wall));
});

it('mirrors left and right, and is still without layers', () => {
  const left = roomShift({ x: -.1, y: .02 }, 5, 16 / 9, 1), right = roomShift({ x: .1, y: .02 }, 5, 16 / 9, 1);
  expect(left.x).toBeCloseTo(-right.x);
  expect(left.y).toBeCloseTo(right.y);
  const none = roomShift({ x: .1, y: .1 }, 5, 16 / 9, 0);
  expect(Math.abs(none.x) + Math.abs(none.y)).toBe(0);
  expect(cameraReach(5, .8, 0)).toBeCloseTo(.8 * .025 * 5); // the preset's own parallax
});

it('keeps every image of the hero within 550 KB', () => {
  const folder = 'public/scenes/hero/';
  const files = readdirSync(folder).filter(name => name.endsWith('.webp'));
  expect(files).toEqual(expect.arrayContaining(['photo.webp', 'plate.webp', 'layers.webp', 'front.webp']));
  expect(files.reduce((sum, name) => sum + statSync(folder + name).size, 0) / 1024).toBeLessThanOrEqual(550);
});
