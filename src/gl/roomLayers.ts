import { LinearFilter, LinearMipmapLinearFilter, NoColorSpace, SRGBColorSpace, Texture } from 'three';
import { LOAD_TIMEOUT, ROOM } from '../core/timings';
import type { Stage } from './stage';

/** Files written by scripts/pack-hero.mjs and scripts/pack-about.mjs. The first row of each texture is the top of the picture. */
export type RoomLayers = { plate: Texture; layers: Texture; front: Texture | null };

/** How far the camera moves for a pointer at the screen edge, at `base` from the picture. */
export function cameraReach(base: number, parallax: number, amount: number): number {
  return (parallax + (ROOM.parallax - parallax) * amount) * .025 * base;
}

/** Picture-UV shift per unit of depth: something at depth z is looked up at uv + shift * z. */
export function roomShift(camera: { x: number; y: number }, distance: number, aspect: number, amount: number) {
  const k = amount / Math.max(distance, 1e-3);
  return { x: camera.x * k / aspect, y: -camera.y * k };
}

export async function loadRoomLayers(
  stage: Stage, base: string, revision: string, foreground: boolean, signal: AbortSignal,
): Promise<RoomLayers> {
  const timed = AbortSignal.any([signal, AbortSignal.timeout(LOAD_TIMEOUT * 1000)]);
  const bitmaps: ImageBitmap[] = [], textures: Texture[] = [];
  const load = async (name: string, colorSpaceConversion: ColorSpaceConversion) => {
    const response = await fetch(`${base}${name}.webp${revision}`, { signal: timed });
    if (!response.ok) throw new Error(`HTTP ${response.status}: ${name}`);
    const bitmap = await createImageBitmap(await response.blob(), { premultiplyAlpha: 'none', colorSpaceConversion });
    bitmaps.push(bitmap);
    return bitmap;
  };
  try {
    const [plate, layers, front] = await Promise.all([
      load('plate', 'default'), load('layers', 'none'), foreground ? load('front', 'default') : null,
    ]);
    const upload = async (bitmap: ImageBitmap, picture: boolean) => {
      const texture = new Texture(bitmap);
      texture.colorSpace = picture ? SRGBColorSpace : NoColorSpace;
      texture.flipY = false;
      texture.magFilter = LinearFilter;
      texture.minFilter = picture ? LinearMipmapLinearFilter : LinearFilter; // Mipmaps would blend the tiles of the sheet.
      texture.generateMipmaps = picture;
      texture.needsUpdate = true;
      textures.push(texture);
      await stage.preparation.run(() => { stage.renderer.initTexture(texture); return true; }, signal);
      return texture;
    };
    return { plate: await upload(plate, true), layers: await upload(layers, false), front: front && await upload(front, true) };
  } catch (error) {
    textures.forEach(texture => texture.dispose());
    bitmaps.forEach(bitmap => bitmap.close());
    throw error;
  }
}
