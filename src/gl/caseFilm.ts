import {
  LinearFilter, LinearMipmapLinearFilter, Mesh, MathUtils, PerspectiveCamera, PlaneGeometry, SRGBColorSpace, Scene, ShaderMaterial, Texture, Vector2,
} from 'three';
import { FILM } from '../core/timings';
import { isNarrow, motionMode } from '../core/motion';
import { bendFor, filmRoll } from './filmMath';
import type { Layer, Stage } from './stage';

const VERT = /* glsl */ `
varying vec2 vUv;
varying float vShade;
uniform vec2 uCenter;
uniform vec2 uSize;
uniform vec2 uColumn; // centre and half width of the gallery
uniform float uHalfHeight;
uniform float uBend;
uniform float uRoll;
void main() {
  vUv = uv;
  vec3 p = vec3(uCenter + position.xy * uSize, 0.);
  float across = (p.x - uColumn.x) / uColumn.y, down = p.y / uHalfHeight;
  // Scrolling: the middle of the picture leads, and the column turns over a drum towards the top and bottom.
  p.y += uBend * ${FILM.arc.toFixed(1)} * (.5 - across * across);
  p.z -= abs(uBend) * ${FILM.drum.toFixed(1)} * down * down;
  // Changing project: the strip runs around a wheel that is flat at both ends of the move.
  float radius = uColumn.y * 2. * ${FILM.radius.toFixed(2)}, turn = clamp((p.x - uColumn.x) / radius, -1.5, 1.5);
  p.x = mix(p.x, uColumn.x + sin(turn) * radius, uRoll);
  p.z -= uRoll * radius * (1. - cos(turn));
  vShade = 1. - clamp(-p.z / radius, 0., 1.) * .55;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
}`;
const FRAG = /* glsl */ `
varying vec2 vUv;
varying float vShade;
uniform sampler2D uMap;
uniform float uFringe;
void main() {
  vec4 color = texture2D(uMap, vUv);
  if (uFringe != 0.) {
    vec2 apart = vec2(0., uFringe * (vUv.y - .5) * (vUv.y - .5));
    color.r = texture2D(uMap, vUv + apart).r;
    color.b = texture2D(uMap, vUv - apart).b;
  }
  vec2 edge = min(vUv, 1. - vUv) / max(fwidth(vUv), vec2(.00001));
  gl_FragColor = vec4(color.rgb * vShade, smoothstep(0., .7, min(edge.x, edge.y)));
  #include <colorspace_fragment>
}`;

type Frame = { item: HTMLElement; image: HTMLImageElement; mesh: Mesh<PlaneGeometry, ShaderMaterial>; texture?: Texture<ImageBitmap>; ready?: Promise<boolean> };
type Placed = { frame: Frame; x: number; y: number; width: number; height: number };
type Column = { left: number; width: number; top: number };

/** The photographs of a gallery, drawn exactly over their images while they move and handed back at rest. */
export class CaseFilm {
  readonly layer: Layer;
  private readonly scene = new Scene();
  private readonly page = new Scene();
  private readonly camera = new PerspectiveCamera();
  private readonly geometry = new PlaneGeometry(1, 1, 28, 20);
  private readonly backdrop = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({
    vertexShader: 'void main() { gl_Position = vec4(position.xy, 0., 1.); }',
    // --bg-dark, the colour of the case page behind its pictures
    fragmentShader: `void main() { gl_FragColor = vec4(vec3(${(0x25 / 255).toFixed(6)}), 1.); }`, depthWrite: false, depthTest: false,
  }));
  private readonly frames = new Map<HTMLElement, Frame>();
  private gallery?: { media: HTMLElement; stop: AbortController };
  private placed: Placed[] = [];
  private column: Column = { left: 0, width: 1, top: 0 };
  private bending = false;
  private bend = 0;
  private startTop = 0;
  private lastTop = 0;
  private move?: { progress: number; direction: 1 | -1; incoming: Placed[] };

  constructor(private readonly stage: Stage) {
    this.backdrop.frustumCulled = false;
    this.page.add(this.backdrop);
    this.layer = { update: dt => this.advance(dt), renderOverlay: renderer => this.draw(renderer) };
    stage.add(this.layer);
    stage.signal.addEventListener('abort', () => this.leave(), { once: true });
  }

  get state() { return { bend: this.bend, bending: this.bending, moving: !!this.move, progress: this.move?.progress ?? 0, direction: this.move?.direction ?? 0, frames: this.placed.length }; }
  private get allowed() { return motionMode() === 'full' && !isNarrow() && !this.stage.contextLost && this.stage.qualityTier < 2; }

  /** Follow one gallery. Its pictures become textures as they load, one at a time and out of the way of input. */
  watch(media: HTMLElement, keep: HTMLElement[] = []): void {
    if (this.gallery?.media === media) return;
    this.leave();
    const kept = new Set([media, ...keep]);
    for (const [item, frame] of this.frames) if (!kept.has(item.parentElement!)) this.discard(item, frame);
    const stop = new AbortController();
    this.gallery = { media, stop };
    const add = (image: HTMLImageElement) => { if (image.parentElement?.parentElement === media && image.naturalWidth) void this.prepare(image, false); };
    media.addEventListener('load', event => add(event.target as HTMLImageElement), { capture: true, signal: stop.signal });
    media.querySelectorAll<HTMLImageElement>('li > img').forEach(add);
    media.addEventListener('scroll', () => this.startBend(), { passive: true, signal: stop.signal });
    addEventListener('resize', () => this.settle(), { signal: stop.signal });
  }

  leave(): void {
    this.settle();
    this.gallery?.stop.abort();
    this.gallery = undefined;
  }

  private discard(item: HTMLElement, frame: Frame): void {
    this.frames.delete(item);
    this.scene.remove(frame.mesh);
    frame.mesh.material.dispose();
    frame.texture?.dispose();
    frame.texture?.image.close();
  }

  /** Resolves true once this picture can be drawn. `now` skips the wait for a quiet pointer. */
  prepare(image: HTMLImageElement, now: boolean): Promise<boolean> {
    const item = image.parentElement!;
    let frame = this.frames.get(item);
    if (!frame) {
      const mesh = new Mesh(this.geometry, new ShaderMaterial({
        vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthTest: false, depthWrite: false,
        uniforms: {
          uMap: { value: null }, uCenter: { value: new Vector2() }, uSize: { value: new Vector2() }, uColumn: { value: new Vector2(0, 1) },
          uHalfHeight: { value: 1 }, uBend: { value: 0 }, uRoll: { value: 0 }, uFringe: { value: 0 },
        },
      }));
      mesh.frustumCulled = mesh.visible = false;
      this.scene.add(mesh);
      frame = { item, image, mesh };
      this.frames.set(item, frame);
    }
    const target = frame;
    return target.ready ??= (async () => {
      let bitmap: ImageBitmap | undefined;
      try {
        await image.decode();
        // Exactly as many pixels as the page shows, so the hand-over is as sharp as the image itself.
        const column = item.clientWidth || this.gallery?.media.querySelector('li:nth-child(2)')?.clientWidth || innerWidth * .65;
        const width = Math.min(image.naturalWidth, Math.round(column * this.stage.renderer.getPixelRatio()));
        bitmap = await createImageBitmap(image, {
          imageOrientation: 'flipY', premultiplyAlpha: 'none', resizeQuality: 'medium',
          resizeWidth: width, resizeHeight: Math.round(width * image.naturalHeight / image.naturalWidth),
        });
        const upload = () => {
          if (this.frames.get(item) !== target || !bitmap) return true;
          const texture = new Texture(bitmap);
          texture.colorSpace = SRGBColorSpace;
          texture.minFilter = LinearMipmapLinearFilter;
          texture.magFilter = LinearFilter;
          texture.anisotropy = 4;
          texture.needsUpdate = true;
          this.stage.renderer.initTexture(texture);
          target.texture = texture;
          target.mesh.material.uniforms.uMap.value = texture;
          bitmap = undefined;
          return true;
        };
        if (now) upload();
        else await this.stage.preparation.run(upload);
        return !!target.texture;
      } catch (error) {
        target.ready = undefined; // A later visit may try again.
        if (!this.stage.signal.aborted) console.warn('[film] picture unavailable', image.src, error);
        return false;
      } finally { bitmap?.close(); }
    })();
  }

  private measure(media: HTMLElement): void {
    const box = media.getBoundingClientRect();
    this.column = { left: box.left, width: media.clientWidth, top: box.top + media.clientTop };
  }
  private place(frame: Frame, box: DOMRect): Placed {
    // object-fit: contain
    const { naturalWidth, naturalHeight } = frame.image, fit = Math.min(box.width / naturalWidth, box.height / naturalHeight);
    const width = naturalWidth * fit, height = naturalHeight * fit;
    // The page draws its images on whole device pixels.
    const dpr = window.devicePixelRatio || 1, snap = (v: number) => Math.round(v * dpr) / dpr;
    const left = snap(box.left + (box.width - width) / 2), right = snap(box.left + (box.width + width) / 2);
    const top = snap(box.top + (box.height - height) / 2), bottom = snap(box.top + (box.height + height) / 2);
    return { frame, x: (left + right) / 2, y: (top + bottom) / 2, width: right - left, height: bottom - top };
  }
  /** Everything of a gallery that can be drawn, where it is now. */
  private collect(media: HTMLElement, onlyVisible: boolean): Placed[] {
    const found: Placed[] = [];
    for (const item of media.children) {
      const frame = this.frames.get(item as HTMLElement);
      if (!frame?.texture) continue;
      const box = item.getBoundingClientRect();
      if (!onlyVisible || (box.bottom > 0 && box.top < innerHeight)) found.push(this.place(frame, box));
    }
    return found;
  }

  private startBend(): void {
    const media = this.gallery?.media;
    if (!media || this.bending || this.move || !this.allowed || media.closest('[inert]')) return;
    this.measure(media);
    this.placed = this.collect(media, false);
    if (!this.placed.length) return;
    this.bending = true;
    this.bend = 0;
    this.startTop = this.lastTop = media.scrollTop;
    media.parentElement!.classList.add('is-filmed');
    for (const { frame } of this.placed) frame.item.classList.add('is-drawn');
    this.stage.requestOverlay();
  }

  /** Give every picture back to the page, flat. */
  private settle(): void {
    if (!this.bending) return;
    this.bending = false;
    this.bend = 0;
    this.gallery?.media.parentElement?.classList.remove('is-filmed');
    for (const { frame } of this.placed) frame.item.classList.remove('is-drawn');
    this.placed = [];
    this.stage.requestOverlay();
  }

  private advance(dt: number): boolean {
    const media = this.gallery?.media;
    if (!this.bending || !media) return false;
    if (!this.allowed) { this.settle(); return false; }
    if (!dt) return true;
    const top = media.scrollTop, target = bendFor((top - this.lastTop) / dt);
    this.lastTop = top;
    this.bend += (target - this.bend) * (1 - Math.exp(-dt * FILM.follow));
    if (!target && Math.abs(this.bend) < .004) { this.settle(); return false; }
    return true;
  }

  /** Put the outgoing and the arriving pictures on one strip. False when the strip cannot be drawn. */
  beginMove(from: HTMLElement, to: HTMLElement, direction: 1 | -1): boolean {
    this.settle();
    const item = to.querySelector<HTMLElement>('li')!, frame = this.frames.get(item);
    if (!frame?.texture || !this.allowed) return false;
    this.measure(from);
    this.placed = this.collect(from, true);
    this.move = { progress: 0, direction, incoming: [] };
    this.stage.requestOverlay();
    return true;
  }
  /** Whether the strip shows this item, so its own image must step aside. */
  draws(item: HTMLElement): boolean { return [...this.placed, ...this.move?.incoming ?? []].some(({ frame }) => frame.item === item); }

  /** The arriving entry can only be measured once it is laid out. */
  aim(to: HTMLElement): void {
    if (this.move) this.move.incoming = this.collect(to, true);
  }
  setMove(progress: number): void {
    if (!this.move) return;
    this.move.progress = progress;
    this.stage.requestOverlay();
  }
  endMove(): void {
    if (!this.move) return;
    this.move = undefined;
    this.placed = [];
    this.stage.requestOverlay();
  }
  /** Where the arriving cover is drawn, for tests. */
  get landing() {
    const incoming = this.move?.incoming[0];
    return incoming && { x: incoming.x - incoming.width / 2, y: incoming.y - incoming.height / 2, width: incoming.width, height: incoming.height };
  }

  private draw(renderer: Stage['renderer']): void {
    if (!this.bending && !this.move) return;
    const W = innerWidth, H = innerHeight, focal = 1.8 * H, { left, width, top } = this.column;
    this.camera.aspect = W / H;
    this.camera.fov = MathUtils.radToDeg(2 * Math.atan(H / (2 * focal)));
    this.camera.near = 1; this.camera.far = 20 * (W + H);
    this.camera.position.z = focal;
    this.camera.updateProjectionMatrix();
    for (const { mesh } of this.frames.values()) mesh.visible = false;
    const move = this.move, roll = move ? filmRoll(move.progress) : 0;
    const lift = move ? 0 : this.lastTop - this.startTop;
    const show = (p: Placed, dx: number, dy: number, order: number) => {
      const { mesh } = p.frame, u = mesh.material.uniforms;
      u.uCenter.value.set(p.x + dx - W / 2, H / 2 - p.y + dy);
      u.uSize.value.set(p.width, p.height);
      u.uColumn.value.set(left + width / 2 - W / 2, width / 2);
      u.uHalfHeight.value = H / 2;
      u.uBend.value = move ? 0 : this.bend;
      u.uRoll.value = roll;
      u.uFringe.value = move ? 0 : this.bend * .012;
      mesh.renderOrder = order;
      mesh.visible = true;
    };
    const travel = move ? move.direction * width : 0;
    this.placed.forEach((p, i) => show(p, move ? -travel * move.progress : 0, lift, i));
    move?.incoming.forEach((p, i) => show(p, travel * (1 - move.progress), 0, this.placed.length + i));

    const autoClear = renderer.autoClear;
    renderer.autoClear = false;
    try {
      // The dark page fills the screen; the pictures stop below the navigation, as they do in the page.
      renderer.render(this.page, this.camera);
      renderer.setScissor(0, 0, W, H - top);
      renderer.setScissorTest(true);
      renderer.render(this.scene, this.camera);
    } finally {
      renderer.setScissorTest(false);
      renderer.autoClear = autoClear;
    }
  }
}
