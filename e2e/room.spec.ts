import { expect, test, type Page } from '@playwright/test';

test.use({ viewport: { width: 1536, height: 864 } });

type App = { scenes: { hero?: { shift: { x: number; y: number }; u: { uPhoto: { value: number } } } } };
const shift = (page: Page) => page.evaluate(() => (window as unknown as { __app: App }).__app.scenes.hero!.shift);
async function open(page: Page) {
  await page.goto('/?speed=10');
  await expect(page.locator('html')).not.toHaveClass(/is-intro/);
  await expect.poll(() => page.evaluate(() => (window as unknown as { __app: App }).__app.scenes.hero?.u.uPhoto.value)).toBe(1);
}

test('the room moves with the pointer, mirrored left to right', async ({ page }) => {
  await open(page);
  await page.mouse.move(1500, 100);
  await expect.poll(async () => (await shift(page)).x).toBeGreaterThan(.03);
  expect((await shift(page)).y).toBeLessThan(0);
  await page.mouse.move(36, 760);
  await expect.poll(async () => (await shift(page)).x).toBeLessThan(-.03);
  expect((await shift(page)).y).toBeGreaterThan(0);
});

test('the layers fold flat behind the portfolio', async ({ page }) => {
  await open(page);
  await page.mouse.move(1500, 100);
  await expect.poll(async () => (await shift(page)).x).toBeGreaterThan(.03);
  await page.getByRole('link', { name: /portfolio/i }).first().click();
  await expect(page).toHaveURL(/\/portfolio/);
  await expect.poll(async () => Math.abs((await shift(page)).x)).toBeLessThan(1e-6);
});

test('a missing layer leaves the finished picture and an on-time hero', async ({ page }) => {
  await page.route('**/scenes/hero/plate.webp*', route => route.abort());
  await open(page);
  await page.mouse.move(1500, 100);
  await page.waitForTimeout(400);
  expect(Math.abs((await shift(page)).x)).toBe(0);
  await expect(page.locator('.stage--still')).toHaveCount(0);
});

test('reduced motion never requests the layers', async ({ page }) => {
  const requests: string[] = [];
  page.on('request', request => { if (/hero\/(plate|layers|front)/.test(request.url())) requests.push(request.url()); });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await page.waitForLoadState('networkidle');
  expect(requests).toEqual([]);
});

test.describe('phone', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  test('loads the room without the foreground', async ({ page }) => {
    const requests: string[] = [];
    page.on('request', request => requests.push(request.url()));
    await open(page);
    await expect.poll(() => requests.some(url => url.includes('/scenes/hero/layers.webp'))).toBe(true);
    expect(requests.some(url => url.includes('/scenes/hero/front.webp'))).toBe(false);
  });
});

type AboutApp = { scenes: { about?: { shift: { x: number; y: number }; u: { uSplit: { value: number } } } } };
const aboutShift = (page: Page) => page.evaluate(() => (window as unknown as { __app: AboutApp }).__app.scenes.about!.shift);

test('the About portrait turns with the pointer and comes to rest for the way back', async ({ page }) => {
  await page.goto('/about?speed=10');
  await expect(page.locator('html')).not.toHaveClass(/is-intro/);
  await expect.poll(() => page.evaluate(() => (window as unknown as { __app: AboutApp }).__app.scenes.about?.u.uSplit.value)).toBe(1);
  await expect.poll(async () => { await page.mouse.move(1500, 200); return (await aboutShift(page)).x; }).toBeGreaterThan(.02);
  await page.mouse.move(20, 200);
  await expect.poll(async () => (await aboutShift(page)).x).toBeLessThan(-.02);
  await page.getByRole('link', { name: 'Contacts' }).first().click();
  await expect(page).toHaveURL(/\/contacts/);
  await expect.poll(async () => Math.abs((await aboutShift(page)).x)).toBeLessThan(1e-6);
});

test('a phone keeps the single About picture', async ({ page }) => {
  const requests: string[] = [];
  page.on('request', request => { if (/about\/(plate|layers|front)/.test(request.url())) requests.push(request.url()); });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/about?speed=10');
  await expect(page.locator('html')).not.toHaveClass(/is-intro/);
  await page.waitForTimeout(1500);
  expect(requests).toEqual([]);
});
