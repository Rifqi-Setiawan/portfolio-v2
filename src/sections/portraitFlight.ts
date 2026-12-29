import { motionMode } from '../core/motion';
import { LM, PM, PORTRAIT, SD, T1, WIPE } from '../core/timings';
import type { Carousel } from '../gl/carousel';
import type { PointScene } from '../gl/pointScene';
import { addPortfolioArrival, portfolioDim, portfolioVeil } from '../transitions';
import { collapseHeroTitle, scrollHints } from './hero';

export type SceneKind = 'hero' | 'about';
export type LoadScene = (kind: SceneKind) => Promise<PointScene | null>;
export type SelectScene = (kind: SceneKind) => void;

export function fullPortraitMotion(): boolean {
  return motionMode() === 'full' && !document.querySelector('.stage--still, .stage--lost');
}

export function portrait(scene: PointScene, split: number): void {
  scene.u.uIntro.value = scene.u.uMorph.value = scene.u.uPhoto.value = 1;
  scene.u.uRecede.value = scene.u.uDim.value = scene.u.uFly.value = 0;
  scene.u.uSplit.value = split;
}

const wide = LM.pullBack / (LM.pullBack + LM.flyThrough);

/** Returns when the camera has landed on the face and the About portrait has taken over. */
export function flyToPortrait(
  tl: gsap.core.Timeline, hero: PointScene, about: PointScene, select: SelectScene,
  from: 'hero' | 'work' = 'hero',
): number {
  portrait(about, 0);
  let start: number, landing: number;
  if (from === 'hero') {
    tl.add(collapseHeroTitle(false), PORTRAIT.collapseAt);
    tl.to([...scrollHints(), '.hero__arrow'], { opacity: 0, duration: SD.out }, PORTRAIT.collapseAt);
    start = PORTRAIT.pullAt;
    landing = start + PORTRAIT.flight;
    tl.to(hero.u.uFly, { value: 1, duration: PORTRAIT.flight, ease: 'none' }, start);
  } else {
    // The work pages join at the wide room shot; clear the defocus and dim behind them first.
    start = WIPE.leave - PORTRAIT.workOverlap;
    landing = start + PORTRAIT.workFlight;
    tl.to([hero.u.uRecede, hero.u.uDim], { value: 0, duration: WIPE.leave, ease: 'sine.out' }, 0);
    tl.to(hero.u.uFly, { value: wide, duration: start, ease: 'none' }, 0);
    tl.fromTo(hero.u.uFly, { value: wide }, { value: 1, duration: PORTRAIT.workFlight, ease: 'none', immediateRender: false }, start);
  }
  const heroWeight = about.focusFromHero(hero);
  tl.call(() => select('about'), [], landing);
  tl.fromTo(heroWeight, { value: 1 }, {
    value: 0, duration: PORTRAIT.focusDuration, ease: 'sine.inOut', immediateRender: false,
  }, landing);
  return landing;
}

/** Runs the same flight backwards from the face; returns when the camera is home. */
function pullAway(tl: gsap.core.Timeline, hero: PointScene, about: PointScene, select: SelectScene, start: number): number {
  portrait(hero, 0);
  hero.u.uFly.value = 1;
  const focus = Math.min(PORTRAIT.focusDuration, start);
  tl.to(about.focusFromHero(hero), { value: 1, duration: focus, ease: 'sine.inOut' }, start - focus);
  tl.call(() => select('hero'), [], start);
  tl.fromTo(hero.u.uFly, { value: 1 }, { value: 0, duration: PORTRAIT.back, ease: 'none', immediateRender: false }, start);
  return start + PORTRAIT.back;
}

export function flyToHero(tl: gsap.core.Timeline, hero: PointScene, about: PointScene, select: SelectScene, start: number): void {
  const title = pullAway(tl, hero, about, select, start) - PORTRAIT.titleBefore;
  tl.set('.hero', { visibility: 'visible' }, title);
  tl.add(collapseHeroTitle(true), title);
  tl.fromTo([...scrollHints(), '.hero__arrow'], { opacity: 0 },
    { opacity: 1, duration: SD.out, immediateRender: false }, title + SD.rise);
}

export function flyToPortfolio(tl: gsap.core.Timeline, hero: PointScene, about: PointScene, select: SelectScene, carousel: Carousel, start: number): void {
  pullAway(tl, hero, about, select, start);
  const cards = start + PORTRAIT.cardsAfter;
  carousel.setPresence(0);
  tl.set('.portfolio', { visibility: 'hidden' }, 0);
  tl.set('.portfolio', { visibility: 'visible' }, cards + T1.cardStart);
  tl.to(hero.u.uRecede, { value: 1, duration: PM.heroPortfolio, ease: 'sine.inOut' }, cards);
  tl.to(hero.u.uDim, { value: portfolioDim, duration: PM.heroPortfolio }, cards);
  tl.to('.veil', { opacity: portfolioVeil, duration: PM.heroPortfolio }, cards);
  addPortfolioArrival(tl, carousel, cards);
}
