import gsap from 'gsap';
import type { State } from '../core/routes';
import { SD, WIPE, YD } from '../core/timings';
import { gooIn } from '../fx/goo';
import type { Carousel } from '../gl/carousel';
import { showCase } from './case';
import { navTone } from './navTone';

const OPEN = 'inset(0% 0% 0% 0%)', ABOVE = 'inset(0% 0% 100% 0%)', BELOW = 'inset(100% 0% 0% 0%)';
const section = (kind: string) => document.querySelector<HTMLElement>(`main > .${kind}`)!;

export function revealCaseText(tl: gsap.core.Timeline, entry: HTMLElement): void {
  // Keep the original stagger slots. Offscreen sections of the inert reader can
  // start in their settled state without promoting its entire scroll height.
  const items = Array.from(entry.querySelectorAll<HTMLElement>('[data-case-fade]'))
    .map((item, index) => ({ item, index, rect: item.getBoundingClientRect() }));
  for (const { item, index, rect } of items) {
    if (rect.bottom < 0 || rect.top > innerHeight) continue;
    // The headline starts to read before the paragraph and facts below it.
    const at = SD.out + (index - 1) * SD.stagger + (index > 1 ? 2 * SD.stagger : 0);
    tl.fromTo(item, { opacity: 0, y: `${SD.rise}em` },
      { opacity: 1, y: 0, duration: Math.min(SD.in, YD.open - at), ease: 'sine.out' }, at);
  }
  tl.add(gooIn(entry.querySelector<HTMLElement>('.case__title')!), YD.open - SD.in);
}

/** The work clears off the room, which is free at WIPE.leave. */
export function leaveWork(tl: gsap.core.Timeline, from: State, getCarousel: () => Carousel): void {
  const work = section(from.kind), roomAt = WIPE.leave;
  tl.to('.veil', { opacity: 0, duration: roomAt }, 0);
  if (from.kind === 'portfolio') {
    const carousel = getCarousel();
    // Section chrome is DOM; the visible cards fold in the overlay scene.
    tl.to(work, { opacity: 0, duration: SD.out }, 0);
    tl.to(carousel, { departureFold: 1, duration: roomAt, ease: 'power2.in' }, 0);
    tl.call(() => { carousel.setPresence(0); carousel.departureFold = 0; }, [], roomAt);
    return;
  }
  // The page lifts off in one move, from its bottom edge, while the text is still fading.
  const entry = work.querySelector<HTMLElement>('.case__entry:not([hidden])')!;
  const text = entry.querySelectorAll('[data-case-fade], .case__title');
  tl.to(text, { opacity: 0, duration: SD.out }, 0);
  tl.fromTo(entry, { clipPath: OPEN }, { clipPath: ABOVE, duration: roomAt, ease: 'power2.inOut', immediateRender: false }, 0);
  navTone(tl, 'light', roomAt * .8);
  tl.set(work, { visibility: 'hidden' }, roomAt);
  tl.set(text, { clearProps: 'opacity' }, roomAt);
  tl.set(entry, { clearProps: 'clipPath' }, roomAt);
}

/** A case page rises over whatever is on screen; that picture is covered at the returned time. */
export function enterCase(tl: gsap.core.Timeline, slug: string, at = 0): number {
  showCase(slug, { deferMedia: true });
  const work = section('case');
  const entry = work.querySelector<HTMLElement>('.case__entry:not([hidden])')!;
  const panel = entry.querySelector<HTMLElement>('.case__panel')!;
  const covered = at + WIPE.enter;
  tl.set(work, { visibility: 'visible' }, at);
  tl.fromTo(entry, { clipPath: BELOW }, { clipPath: OPEN, duration: WIPE.enter, ease: 'power3.inOut' }, at);
  // On a phone the panel is one of the page's rows.
  if (getComputedStyle(entry).display === 'grid') {
    tl.fromTo(panel, { xPercent: 100 }, { xPercent: 0, duration: WIPE.enter, ease: 'power3.out' }, at + WIPE.panel);
  }
  const copy = gsap.timeline();
  revealCaseText(copy, entry);
  tl.add(copy, at + WIPE.panel);
  navTone(tl, 'case', at + WIPE.enter * .7);
  tl.set(entry, { clearProps: 'clipPath' }, covered);
  tl.set(panel, { clearProps: 'transform' }, covered + WIPE.panel);
  return covered;
}

/** Lifts a covering sheet off the page below it, along the same edge a case page rises with. */
export function liftSheet(tl: gsap.core.Timeline, sheet: HTMLElement, at: number): number {
  tl.fromTo(sheet, { clipPath: OPEN }, { clipPath: ABOVE, duration: WIPE.enter, ease: 'power3.inOut', immediateRender: false }, at);
  return at + WIPE.enter;
}
