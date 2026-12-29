import { test, expect, type Page } from '@playwright/test';

const html = (page: Page) => page.locator('html');
const ready = async (page: Page, path: string) => {
  await page.goto(path);
  await expect(html(page)).not.toHaveClass(/is-intro/, { timeout: 20_000 });
};

test('a menu link clicked during a page change follows straight after it, and the last one wins', async ({ page }) => {
  await ready(page, '/?speed=2');
  await page.locator('header [data-go=about]').click();
  await page.locator('header [data-go=portfolio]').click();
  await page.locator('header [data-go=contacts]').click();
  await expect(html(page)).toHaveAttribute('data-state', 'contacts');
  await expect(page).toHaveURL(/\/contacts$/);
  await expect(page.locator('.contacts__form')).toHaveCSS('opacity', '1');
  await page.goBack();
  await expect(html(page)).toHaveAttribute('data-state', 'about');
});

test('Back during a page change returns to the page before it', async ({ page }) => {
  await ready(page, '/?speed=2');
  await page.locator('header [data-go=contacts]').click();
  await page.goBack();
  await expect(html(page)).toHaveAttribute('data-state', 'hero');
  await expect(page.locator('.hero__role')).toHaveClass(/is-in/);
  await expect(html(page)).not.toHaveClass(/is-contact-overlay|is-title-landing/);
});

test('the menu stays readable from Contacts back into the dark room', async ({ page }) => {
  await ready(page, '/contacts?speed=.5');
  await page.locator('header .logo').click();
  await expect(html(page)).toHaveAttribute('data-nav', 'light');
  await expect(page.locator('header .logo')).toHaveCSS('color', 'rgb(255, 255, 255)');
  // The route has not changed yet: only the picture under the menu has.
  await expect(html(page)).toHaveAttribute('data-state', 'contacts');
  await expect(html(page)).toHaveAttribute('data-state', 'hero');
  await expect(html(page)).not.toHaveAttribute('data-nav', /./);
});

test('the face stands still while the Contacts sheet takes it over', async ({ page }) => {
  await ready(page, '/?speed=.5');
  await page.evaluate(() => {
    const photo = document.querySelector<HTMLElement>('.contacts__photo')!, seen: string[] = [];
    (window as unknown as { seen: string[] }).seen = seen;
    const look = () => {
      if (getComputedStyle(photo).visibility === 'visible' && photo.style.clipPath === 'inset(0px)') {
        const { x, width } = photo.querySelector('img')!.getBoundingClientRect();
        seen.push(`${Math.round(x + width / 2)}`);
      }
      requestAnimationFrame(look);
    };
    look();
  });
  await page.locator('header [data-go=contacts]').click();
  await expect(html(page)).toHaveAttribute('data-state', 'contacts', { timeout: 15_000 });
  const seen = await page.evaluate(() => (window as unknown as { seen: string[] }).seen);
  expect(seen.length).toBeGreaterThan(2);
  const middle = await page.evaluate(() => Math.round(document.querySelector('.contacts')!.clientWidth / 2));
  for (const x of seen) expect(Math.abs(Number(x) - middle)).toBeLessThanOrEqual(2);
});

test('a project stays covered until the Contacts sheet is opaque', async ({ page }) => {
  await ready(page, '/work/tribunpass/?speed=.5');
  await page.evaluate(() => {
    const work = document.querySelector<HTMLElement>('main > .case')!, sheet = document.querySelector<HTMLElement>('main > .contacts')!;
    const shown = { early: false };
    (window as unknown as { shown: typeof shown }).shown = shown;
    let left = false;
    const look = () => {
      const visible = getComputedStyle(work).visibility === 'visible';
      if (!visible) left = true;
      if (left && visible && Number(getComputedStyle(sheet).opacity) < .99) shown.early = true;
      requestAnimationFrame(look);
    };
    look();
  });
  await page.locator('header [data-go=contacts]').click();
  await expect(html(page)).toHaveAttribute('data-state', 'contacts', { timeout: 15_000 });
  expect(await page.evaluate(() => (window as unknown as { shown: { early: boolean } }).shown.early)).toBe(false);
});

test('a double click on a menu link neither repeats nor rushes the change', async ({ page }) => {
  await ready(page, '/');
  const started = Date.now();
  await page.locator('header [data-go=about]').dblclick();
  await expect(html(page)).toHaveAttribute('data-state', 'about');
  expect(Date.now() - started).toBeGreaterThan(2000);
  await page.goBack();
  await expect(html(page)).toHaveAttribute('data-state', 'hero');
});
