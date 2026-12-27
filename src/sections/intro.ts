import gsap from 'gsap';
import { isReduced } from '../core/motion';
import { INTRO, introTiming, NM, SD } from '../core/timings';
import { gooIn, gooOut } from '../fx/goo';
import type { PointScene } from '../gl/pointScene';
import type { Preset } from '../gl/preset';
import { heroWords, scrollHints } from './hero';

const loaderWords = () => Array.from(document.querySelectorAll<HTMLElement>('.preloader [data-goo]'));
const headerWords = () => Array.from(document.querySelectorAll<HTMLElement>('.logo [data-goo], .nav__link'));

function mark(phase: string): void {
  if (import.meta.env.VITE_EXPOSE_APP === '1') performance.mark(`intro:${phase}`);
}

let loaderReveal: gsap.core.Animation | undefined;

let startReveal: (() => void) | undefined;

/**
 * Called as soon as fonts are ready, before the main bundle and while the point cloud may still be sampling.
 * The title stays hidden until `releaseLoader` reports the main-thread prewarm done (or `titleWait` passes),
 * so its liquid reveal is drawn whole by the WebGL ink instead of stalling or changing renderer halfway.
 */
export function beginLoader(): gsap.core.Animation {
  if (loaderReveal) return loaderReveal;
  const title = loaderWords();
  document.body.style.visibility = 'visible';
  if (isReduced()) {
    mark('title-in');
    return loaderReveal = gsap.fromTo(title, { opacity: 0 }, { opacity: 1, duration: SD.in });
  }
  const reveal = gooIn(title, { duration: INTRO.titleIn, stagger: INTRO.titleStagger, rise: INTRO.titleRise, ease: INTRO.titleEase });
  reveal.pause();
  const fallback = gsap.delayedCall(INTRO.titleWait, () => startReveal?.());
  startReveal = () => {
    startReveal = undefined;
    fallback.kill();
    mark('title-in');
    // Scene work still shares the main thread; a stalled frame pauses the reveal rather than skipping ahead.
    gsap.ticker.lagSmoothing(80, 16);
    reveal.eventCallback('onComplete', () => gsap.ticker.lagSmoothing(500, 33));
    reveal.play();
  };
  return loaderReveal = reveal;
}

/** True while the loader title is hidden, waiting for `releaseLoader`. */
export function loaderHeld(): boolean {
  return !!startReveal;
}

/**
 * Starts the held title reveal once `ready` settles (immediately without it). Resolves when the title reads,
 * `titleSettle` into its reveal.
 */
export function releaseLoader(ready?: PromiseLike<unknown>): Promise<void> {
  const reveal = beginLoader();
  if (!ready) startReveal?.();
  else void Promise.resolve(ready).finally(() => startReveal?.());
  return new Promise(resolve => {
    const at = reveal.duration() * INTRO.titleSettle;
    if (reveal.time() >= at) resolve();
    else if (reveal instanceof gsap.core.Timeline) reveal.call(resolve, undefined, at);
    else void reveal.then(() => resolve());
  });
}

export function finishIntro(): void {
  gsap.ticker.lagSmoothing(500, 33);
  document.body.style.visibility = 'visible';
  document.documentElement.classList.remove('is-intro', 'has-intro-particles');
}

export function playIntro(scene: PointScene | null, preset: Preset): gsap.core.Timeline {
  beginLoader();
  const tl = gsap.timeline();
  const title = loaderWords();
  const words = heroWords();
  const header = headerWords();
  const hints = scrollHints();
  const arrow = document.querySelector<SVGSVGElement>('.hero__arrow');
  const paths = arrow ? Array.from(arrow.querySelectorAll('path')) : [];
  const finish = () => { finishIntro(); mark('end'); };

  if (!scene) {
    // Finish the title reveal if the still was ready before the font animation settled.
    const reveal = loaderReveal!;
    const fadeAt = Math.max(0, reveal.duration() - reveal.time());
    tl.to(title, { opacity: 0, duration: SD.out }, fadeAt);
    tl.to([...words, ...header, ...hints, ...(arrow ? [arrow] : [])], {
      opacity: 1, duration: SD.out,
      onComplete: () => { for (const el of [...words, ...header, ...hints]) el.classList.add('is-in'); },
    }, fadeAt + SD.out);
    return tl.call(finish);
  }

  const { dustStart, morphStart, morphDuration, portraitStart, photoStart, photoDuration, nameOut, textStart, headerStart, scrollStart } = introTiming(preset);

  const endCalibration = scene.calibrateIntro();
  tl.eventCallback('onInterrupt', endCalibration);
  tl.addLabel('dust', dustStart);
  tl.call(() => { endCalibration(); document.documentElement.classList.add('has-intro-particles'); }, [], 'dust');
  tl.to(scene.u.uIntro, { value: 1, duration: morphStart - dustStart, ease: 'none' }, 'dust');
  tl.call(() => mark('morph-start'), [], morphStart);
  // Per-point ordering and the sine ease are applied in the point shader.
  tl.to(scene.u.uMorph, { value: 1, duration: morphDuration, ease: 'none' }, morphStart);
  tl.addLabel('portrait', portraitStart);
  tl.addLabel('photo', photoStart);
  tl.call(() => mark('photo-start'), [], 'photo');
  tl.to(scene.u.uPhoto, { value: 1, duration: photoDuration, ease: 'sine.inOut' }, 'photo');
  tl.addLabel('photo-in', photoStart + photoDuration);

  tl.addLabel('name-out', nameOut);
  tl.add(gooOut(title), 'name-out');
  tl.addLabel('hero-words', textStart);
  tl.call(() => mark('hero-text'), [], 'hero-words');
  tl.add(gooIn(words, { duration: NM.duration, stagger: NM.stagger }), 'hero-words');
  tl.call(() => mark('header'), [], headerStart);
  tl.add(gooIn(header), headerStart);
  tl.call(() => mark('scroll'), [], scrollStart);
  tl.add(gooIn(hints), scrollStart);
  for (const path of paths) {
    const length = path.pathLength.baseVal || path.getTotalLength();
    tl.fromTo(path, { strokeDasharray: length, strokeDashoffset: length },
      { strokeDashoffset: 0, duration: SD.in, ease: 'power2.out' }, scrollStart);
  }
  if (arrow) tl.to(arrow, { opacity: 1, duration: SD.in }, scrollStart);
  // Keep the live film grain moving under the final title. Once the intro
  // completes this callback stops along with the authored motion.
  tl.to({}, { duration: tl.duration() - (photoStart + photoDuration), onUpdate: scene.animateIntroGrain }, 'photo-in');
  return tl.call(finish);
}
