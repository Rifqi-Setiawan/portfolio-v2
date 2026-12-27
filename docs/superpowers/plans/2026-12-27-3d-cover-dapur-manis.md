# Depth covers and the Dapur Manis scene: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the first Blender-rendered cover (Dapur Manis) with real depth in the carousel and in the card-to-case move, published on v3 for Rifqi to judge the style.

**Architecture:** A headless Blender script builds the scene and writes six passes, including the room without its devices. A sharp script composites and packs them into WebP. The carousel fragment shader shifts the devices over the room by their depths; projects without a depth map render exactly as before.

**Tech Stack:** Blender 5.2.6 LTS (Cycles/OptiX), sharp, Three.js r187, GSAP, Vitest, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-27-3d-portfolio-design.md` (step 1 of its order). The hero, About, the six other covers, the film-strip move and the gallery bend each get their own plan after this review gate.

## Global Constraints

- Cover at 1200 px: at most 90 KB. Depth map: at most 20 KB.
- Extra JavaScript for the whole project: at most 15 KB compressed.
- Screens show the real screenshots, unaltered and readable. No brands, no real locations.
- Reduced motion: no parallax. No WebGL or JavaScript: the finished image still shows.
- On sustained slow frames parallax is the last effect to turn off (quality tier 3).
- Existing transition durations do not change. The mesh must be flat and unshifted at handoff to the DOM image.
- The previous v3 release stays on disk. The main domain is not touched.
- The current live cover is the quality bar. If the render does not reach it, say so at the gate.

## Changed while building

A single depth map tore the device outlines once the shift was strong enough to notice. The cover became two layers: `Project.layers = { plate, depth }` replaces `Project.depth`, `kit.py` also writes `plate.png`, `mask.png`, `depth-front.png` and `depth-back.png`, and the pack step adds `cover-plate.webp` (at most 35 KB). Where the tasks below say `depth`, read `layers`.

## Review Focus

1. Pointer at a screen edge: no smeared or empty strip at the card border (overscan covers the largest shift).
2. Depth file missing or slow: the cover shows flat; the carousel is not delayed or blank.
3. Opening a case with the pointer off-centre: no jump when the DOM image replaces the mesh.
4. Reduced motion switched on while the portfolio is open: the shift returns to zero.
5. Projects without depth: pixel-identical shader path.

## Files

| File | Responsibility |
|---|---|
| `tools/blender/kit.py` | Shared pieces: renderer setup, materials, laptop, phone, lights, camera, the three passes |
| `tools/blender/dapur_manis.py` | The kitchen scene |
| `scripts/pack-cover.mjs` | Composite, resize, compress, enforce budgets, print the `?v=` hash |
| `src/gl/carouselMath.ts` | `coverRelief`, `coverPush` |
| `src/gl/carousel.ts` | Depth texture loading and shader |
| `src/content/types.ts`, `projects.ts` | Optional `depth` path |
| `scripts/prerender.ts` | `noindex` on the staging origin |

### Task 1: Scene and render passes

**Produces:** `blender -b --factory-startup -P tools/blender/dapur_manis.py -- <outDir> [--draft]` writes `scene.png` (sRGB), `screens.png` (RGBA, screens only, exact colours) and `depth.png` (16-bit, near = white, linear in 1/z) at 2000x1125.

- [ ] Build `kit.py` and the scene: wooden counter, laptop, phone on a stand, jars of nastar and kastengel, a cake under a dome, a shelf with a plant, a sunny window, all behind shallow depth of field.
- [ ] Draft-render, compare next to the live cover, fix what looks fake. Repeat.
- [ ] Final render. Check: screen text legible at 2000 px, no white edge on the phone, laptop and phone nearer than jars behind them in `depth.png`.
- [ ] Commit.

### Task 2: Pack

**Produces:** `node scripts/pack-cover.mjs <renderDir> <slug>` writes `public/media/<slug>/cover-2000.webp`, `cover-1200.webp`, `cover-depth.webp` (600x338, grey) and prints both `?v=` hashes. Exits 1 over budget.

- [ ] Add to `tests/unit/content.test.ts`: for every project with `depth`, the file exists, is at most 20 KB, and its 1200 px cover is at most 90 KB. Run: fails, no project has `depth` (assert at least one).
- [ ] Write the script, run it, set `cover` and `depth` for `dapur-manis`. Tests pass. Commit.

### Task 3: Relief maths

**Produces:**
`coverRelief(distance: number, progress: number, enabled: boolean): number` and `coverPush(progress: number): number`.

- [ ] Tests in `tests/unit/carousel.test.ts`:

```ts
expect(coverRelief(0, 0, true)).toBe(1);
expect(coverRelief(1, 0, true)).toBeLessThan(.5);
expect(coverRelief(-1, 0, true)).toBe(coverRelief(1, 0, true));
expect(coverRelief(2, 0, true)).toBe(0);
expect(coverRelief(0, 1, true)).toBe(0);
expect(coverRelief(0, 0, false)).toBe(0);
expect(coverPush(0)).toBe(0); expect(coverPush(1)).toBeCloseTo(0);
expect(coverPush(.5)).toBe(1);
```

- [ ] Run (fails), implement, run (passes), commit.

### Task 4: Depth in the carousel

**Consumes:** Task 3 functions, `Project.depth?: string`.
**Produces:** uniforms `uDepth`, `uRelief`, `uShift`, `uPush` on each card material.

- [ ] `e2e/relief.spec.ts`: moving the pointer right gives the active card a positive `uShift.x` and `uRelief` 1; after opening the case `uRelief` is 0 and the handoff rect test in `t3.spec.ts` still passes; with the depth request blocked the cover is visible and `uRelief` is 0; with reduced motion no depth file is requested. Run: fails.
- [ ] Shader: march the depth from near to far to find the source pixel, with the laptop screen as the pivot. Skip it entirely when `uRelief` is 0.
- [ ] Load depth after the cover without making `prepareCovers` wait for it. Pass `enabled = depth loaded && motionMode() === 'full' && qualityTier < 3`.
- [ ] Look at it in a real browser with the pointer left, centre and right, and midway through opening. Tune the strength. Unit and browser tests pass. Commit.

### Task 5: Preview

- [ ] Test in `render.test.ts`: `prerender` with the default origin writes `<meta name="robots" content="noindex">` on every page, and with the live origin on none but `404.html`. Run (fails), implement, run (passes), commit.
- [ ] Build in the default mode, zip, deploy with the v3 `ops/deploy.py`. Confirm the old release folder is still there and the main domain still serves the same homepage bytes.
- [ ] Push the branch to the VPS repo. **Gate: Rifqi judges the style.**
