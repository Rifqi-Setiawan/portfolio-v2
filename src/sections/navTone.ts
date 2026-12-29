import type { Director } from '../core/director';

/** What the menu lies on. The route only changes when a transition ends, so while it runs the picture decides. */
export type Tone = 'light' | 'sheet' | 'about' | 'case';

export function navTone(tl: gsap.core.Timeline, tone: Tone, at: number): void {
  tl.call(() => { document.documentElement.dataset.nav = tone; }, [], at);
}

export function initNavTone(director: Director): void {
  director.addEventListener('change', () => { delete document.documentElement.dataset.nav; });
}
