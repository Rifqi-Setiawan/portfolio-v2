import { expect, test, type Page } from '@playwright/test';

test.use({ viewport: { width: 1568, height: 745 } });

type Card = { visible: boolean; material: { uniforms: Record<string, { value: any }> } };
const relief = (page: Page) => page.evaluate(() => {
  const { carousel } = (window as unknown as { __app: { carousel: { plane(i: number): Card } } }).__app;
  const card = carousel.plane(0), u = card.material.uniforms;
  return { visible: card.visible, relief: u.uRelief.value as number, x: u.uShift.value.x as number, y: u.uShift.value.y as number };
});
async function open(page: Page) {
  await page.goto('/portfolio?speed=10');
  await expect(page.locator('html')).not.toHaveClass(/is-intro/);
  await expect(page.locator('.works__caption')).toContainText('Dapur Manis');
}

test('the centre cover follows the pointer in depth and lands flat in its case', async ({ page }) => {
  await open(page);
  await expect.poll(async () => (await relief(page)).relief).toBe(1);
  await page.mouse.move(1300, 200);
  await expect.poll(async () => (await relief(page)).x).toBeGreaterThan(.005);
  expect((await relief(page)).y).toBeGreaterThan(0);
  await page.mouse.move(300, 600);
  await expect.poll(async () => (await relief(page)).x).toBeLessThan(-.005);
  await page.mouse.click(784, 372);
  await expect(page).toHaveURL(/\/work\/dapur-manis$/);
  await expect(page.locator('[data-case="dapur-manis"] .case__panel')).toBeFocused();
});

test('a missing layer leaves a flat, visible cover', async ({ page }) => {
  await page.route('**/cover-plate.webp*', route => route.abort());
  await open(page);
  await page.mouse.move(1300, 200);
  const card = await relief(page);
  expect(card).toMatchObject({ visible: true, relief: 0 });
});

test('reduced motion never requests the layers', async ({ page }) => {
  const requests: string[] = [];
  page.on('request', request => { if (/cover-(depth|plate)/.test(request.url())) requests.push(request.url()); });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await open(page);
  await page.waitForLoadState('networkidle');
  expect(requests).toEqual([]);
});

test('switching to reduced motion settles the cover flat', async ({ page }) => {
  await open(page);
  await page.mouse.move(1300, 200);
  await expect.poll(async () => (await relief(page)).relief).toBe(1);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.mouse.move(1200, 220);
  await expect.poll(async () => (await relief(page)).relief).toBe(0);
});
