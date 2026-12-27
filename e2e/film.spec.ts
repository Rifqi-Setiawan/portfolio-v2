import { expect, test, type Page } from '@playwright/test';

test.use({ viewport: { width: 1568, height: 745 } });

type State = { bend: number; bending: boolean; moving: boolean; progress: number; direction: number; frames: number };
type Film = { state: State; landing?: { x: number; y: number; width: number; height: number } };
const film = (page: Page) => page.evaluate(() => (window as unknown as { __app: { film?: Film } }).__app.film?.state);
const media = (slug: string) => `[data-case="${slug}"] .case__media`;

async function open(page: Page, slug: string, speed = 1) {
  await page.goto(`/work/${slug}?speed=${speed}`);
  await expect(page.locator('html')).not.toHaveClass(/is-intro/);
  await expect.poll(async () => !!await film(page)).toBe(true);
  await expect.poll(() => page.locator(`${media(slug)} li:first-child > img`).evaluate((img: HTMLImageElement) => img.naturalWidth)).toBeGreaterThan(0);
  await page.waitForTimeout(900); // Uploads wait for a quiet pointer.
}
/** Records every frame of the film from inside the page while `act` runs. */
async function record(page: Page, act: () => Promise<unknown>, settled: () => Promise<unknown>) {
  await page.evaluate(() => {
    const w = window as unknown as { __app: { film: Film }; __log: unknown[]; __stop: boolean };
    w.__log = []; w.__stop = false;
    const step = () => {
      const { state, landing } = w.__app.film;
      if (state.bending || state.moving) w.__log.push({ ...state, landing, drawn: document.querySelectorAll('.is-drawn').length });
      if (!w.__stop) requestAnimationFrame(step);
    };
    step();
  });
  await act();
  await settled();
  return page.evaluate(() => {
    const w = window as unknown as { __log: (State & { drawn: number; landing?: DOMRect })[]; __stop: boolean };
    w.__stop = true;
    return w.__log;
  });
}

test('photographs curve while the gallery scrolls and are handed back flat', async ({ page }) => {
  await open(page, 'dapur-manis');
  await page.mouse.move(400, 400);
  await page.waitForTimeout(700);
  const frames = await record(page, async () => {
    await page.mouse.wheel(0, 700);
    await expect.poll(async () => (await film(page))!.bending, { intervals: [16] }).toBe(true);
  }, () => expect.poll(async () => (await film(page))!.bending, { timeout: 8000 }).toBe(false));
  expect(Math.max(...frames.map(f => f.bend))).toBeGreaterThan(.15);
  expect(frames.every(f => f.drawn === f.frames && Math.abs(f.bend) <= 1)).toBe(true);
  expect(frames.at(-1)!.bend).toBeLessThan(.02);
  await expect(page.locator('.is-drawn, .is-filmed')).toHaveCount(0);
  expect(await page.locator(`${media('dapur-manis')} li > img`).first().evaluate(el => getComputedStyle(el).opacity)).toBe('1');
});

test('a diagram never becomes a moving picture', async ({ page }) => {
  await open(page, 'smokeguard');
  await page.mouse.move(400, 400);
  await page.locator(media('smokeguard')).evaluate(el => { el.scrollTop = el.scrollHeight; });
  await page.waitForTimeout(1200);
  await page.mouse.wheel(0, -500);
  await expect.poll(async () => (await film(page))!.bending).toBe(true);
  await expect(page.locator(`${media('smokeguard')} li:has(.case__arch)`)).not.toHaveClass(/is-drawn/);
});

for (const [rel, slug, direction] of [['next', 'tig-recruitment', 1], ['prev', 'agentic-ai-kms', -1]] as const) {
  test(`${rel} runs the strip its own way and lands on the page`, async ({ page }) => {
    await open(page, 'dapur-manis');
    await page.waitForTimeout(1500); // The neighbours load after the case has settled.
    const frames = await record(page, () => page.locator(`[data-case="dapur-manis"] .case__count [rel="${rel}"]`).click(), async () => {
      await expect(page).toHaveURL(new RegExp(`/work/${slug}$`));
      await expect(page.locator(`[data-case="${slug}"] .case__panel`)).toBeFocused();
    });
    expect(frames.length).toBeGreaterThan(3);
    expect(frames.every(f => f.direction === direction)).toBe(true);
    for (let i = 1; i < frames.length; i++) expect(frames[i].progress).toBeGreaterThanOrEqual(frames[i - 1].progress);
    const box = (await page.locator(`${media(slug)} li`).first().boundingBox())!, last = frames.at(-1)!.landing!;
    for (const key of ['x', 'y', 'width', 'height'] as const) expect(Math.abs(last[key] - box[key])).toBeLessThanOrEqual(1);
    await expect(page.locator('.is-drawn, .is-filmed')).toHaveCount(0);
    await expect(page.locator('.case__entry:visible')).toHaveCount(1);
    await expect(page.locator(`.case__entry[data-case="${slug}"]`)).not.toHaveAttribute('inert');
  });
}

test('a scrolled gallery and browser back both end on the right project', async ({ page }) => {
  await open(page, 'tribunpass', 4);
  await page.locator(media('tribunpass')).evaluate(el => { el.scrollTop = 900; });
  await page.waitForTimeout(700);
  await page.locator('[data-case="tribunpass"] .case__count [rel="next"]').click();
  await expect(page.locator('[data-case="wellmom"] .case__panel')).toBeFocused();
  await page.goBack();
  await expect(page.locator('[data-case="tribunpass"] .case__panel')).toBeFocused();
  await expect(page.locator('.case__entry:visible')).toHaveCount(1);
  await expect(page.locator('html')).toHaveAttribute('data-palette', 'tribunpass');
});

test('a cover that never loads falls back to the fade', async ({ page }) => {
  await page.route('**/tig-recruitment/cover-2000*', route => route.abort());
  await open(page, 'dapur-manis', 4);
  await page.locator('[data-case="dapur-manis"] .case__count [rel="next"]').click();
  await expect(page.locator('[data-case="tig-recruitment"] .case__panel')).toBeFocused();
  await expect(page.locator('.is-drawn, .is-filmed')).toHaveCount(0);
});

test('reduced motion scrolls and changes project without the film', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/work/dapur-manis?speed=10');
  await expect(page.locator('[data-case="dapur-manis"] .case__title')).toBeVisible();
  await page.mouse.move(400, 400);
  await page.mouse.wheel(0, 600);
  await expect(page.locator('.is-drawn')).toHaveCount(0);
  await page.locator('[data-case="dapur-manis"] .case__count [rel="next"]').click();
  await expect(page.locator('[data-case="tig-recruitment"] .case__panel')).toBeFocused();
  expect(await film(page)).toBeUndefined();
});

test('switching to reduced motion mid-scroll hands the pictures back', async ({ page }) => {
  await open(page, 'dapur-manis');
  await page.mouse.move(400, 400);
  await page.waitForTimeout(700);
  await page.mouse.wheel(0, 900);
  await expect.poll(async () => (await film(page))!.bending, { intervals: [16] }).toBe(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await expect(page.locator('.is-drawn, .is-filmed')).toHaveCount(0);
});
