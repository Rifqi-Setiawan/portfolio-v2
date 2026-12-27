import { expect, test } from '@playwright/test';
import sharp from 'sharp';

type Scene = {
  u: Record<'uIntro' | 'uMorph' | 'uPhoto' | 'uSplit' | 'uFly', { value: number }>;
  setActive(value: boolean): void; focusFromHero(hero: Scene): { value: number };
};
type Scenes = { hero?: Scene; about?: Scene };

for (const viewport of [{ width: 1280, height: 720 }, { width: 390, height: 844 }]) {
  test(`the zoom into the hero ends on the same picture that About starts with, ${viewport.width} px wide`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await page.goto('/about');
    const scenes = () => (window as unknown as { __app?: { scenes: Scenes } }).__app?.scenes;
    await expect(page.locator('html')).not.toHaveClass(/is-intro/);
    await expect.poll(() => page.evaluate(`!!(${scenes})()?.hero && !!(${scenes})()?.about`), { timeout: 15000 }).toBe(true);
    await page.addStyleTag({ content: 'body > :not(.stage), main { visibility: hidden !important }' });
    const frame = async (shown: 'hero' | 'about') => {
      await page.evaluate(shown => {
        const { hero, about } = (window as unknown as { __app: { scenes: Required<Scenes> } }).__app.scenes;
        about.focusFromHero(hero).value = 1;
        for (const scene of [hero, about]) {
          scene.u.uIntro.value = scene.u.uMorph.value = scene.u.uPhoto.value = 1;
          scene.u.uSplit.value = 0;
        }
        hero.u.uFly.value = 1;
        hero.setActive(shown === 'hero');
        about.setActive(shown === 'about');
      }, shown);
      await page.waitForTimeout(600);
      // The middle of the frame, where the face is; small enough to ignore the film grain.
      const { width, height } = viewport;
      return sharp(await page.screenshot()).extract({
        left: Math.round(width * .2), top: Math.round(height * .1), width: Math.round(width * .6), height: Math.round(height * .8),
      }).blur(1.5).greyscale().raw().toBuffer();
    };
    const [end, start] = [await frame('hero'), await frame('about')];
    let sum = 0;
    for (let i = 0; i < end.length; i++) sum += Math.abs(end[i]! - start[i]!);
    expect(sum / end.length).toBeLessThan(3);
    expect(Math.max(...end.subarray(0, 60000)) - Math.min(...end.subarray(0, 60000))).toBeGreaterThan(40); // not a blank stage
  });
}
