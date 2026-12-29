import type { Preset } from '../gl/preset';

export const SD = { out: .3, in: .55, stagger: .016, rise: .45, blur: .3 };
export const NM = { duration: 1, stagger: .08, headerAt: .2, scrollAt: .6 };
// The loader title rises word by word once the main-thread prewarm is done (`titleWait` at most). The particle
// intro starts when the scene is prepared and the title reads (`titleSettle` of its reveal; the eased tail barely
// moves); `warmup` hides the first GPU calibration frames before the dust.
export const INTRO = {
  titleIn: 1.1, titleStagger: .15, titleRise: .7, titleEase: 'power3.out', titleWait: .8, titleSettle: .65,
  warmup: .45, nameExitPhotoFraction: .75,
};
export const PM = { heroPortfolio: 1.45, casePortfolio: 1.3, aboutPortfolio: 1.3 };
export const T1 = { cardStart: SD.out, controlsAt: 1 };
export const YD = { grow: 26, growNarrow: 17, open: .9, captionAt: .2, glide: 'power3.inOut' };
export const LM = { speed: 1.2, pullBack: .8, overlap: .08, cut: .3, flyThrough: 1.1, flyBack: 1.2, aboutLeave: 1.5 };
export const XU = { split: .78, shift: 165, shiftY: 34, edgeSoft: 800, edgeRough: 300 };
// Work pages clear off the room by `leave`; a page that rises over the picture covers it in `enter`.
export const WIPE = { leave: .75, enter: .8, panel: .12 };
// The flight between the room and the face. The camera eases itself at both ends (pointScene.ts), so every move
// is one steady run of uFly: nothing stops halfway. `cover` is how long two equal pictures take to change places.
export const PORTRAIT = {
  collapseAt: 0, pullAt: .15, flight: 1.5, workFlight: 1, workOverlap: .12, back: 1.4,
  focusDuration: LM.cut, cover: .14,
  splitAfter: .12, splitDuration: SD.in, leaveSplit: SD.rise,
  // Into a returning flight: the title opens as the camera settles, the cards arrive once the room is in view.
  titleBefore: .4, cardsAfter: .4,
  frameDuration: LM.pullBack, cornersAt: SD.rise, linksAt: LM.pullBack, formAt: LM.pullBack + SD.out,
};
// Fractions of the viewport height, shared by the About scene and its CSS still.
export const MOBILE_ABOUT = { portraitHeight: .75, panelStart: .56, pointFadeEnd: .72 };
export const OD = { fade: 1.6, stagger: .07, slide: 1.1, block: 3.2 };
export const DU = { follow: 30, glide: 7, fling: .3, give: .35 };
export const SCROLL = { follow: 7 };
export const TRAIL = { hero: 1.9, about: 2 };
export const GOO_EASE = '0.25,1,0.5,1';
export const LOAD_TIMEOUT = 8;
export const WARMUP = { sliceMs: 4, pointerIdleMs: 500 };
// Missing every other beat of a 120-240 Hz screen is still 60 fps or more: judge every screen by a 60 Hz beat.
export const QUALITY = { firstWindowMs: 1000, responseFrames: 30, fastestMs: 1000 / 60 };
export const MOVE_SETTLE = .12;
// Relief is the near-to-far travel as a fraction of the card; `pivot` is the depth that stays still (the screens).
export const CAROUSEL = {
  captionIn: .8, flip: SD.in, wheelQuiet: MOVE_SETTLE,
  reliefX: .055, reliefY: .032, push: .18, pivot: .42, pointerFollow: 9,
};
// Hero layers. Depths are in picture heights before (+) or behind (-) the picture plane; the face is the pivot.
// `far` and `near` are the ends of the packed depth range (scripts/pack-hero.mjs).
export const ROOM = { parallax: 2.4, pivot: .069, wall: -.162, front: .75, far: -.44, near: .2, arrive: .8, flatAt: .35, sweep: .8, frontScale: 1.2 };
// Case pictures. `speed` is the scroll speed (px/s) of a full bend; `arc` and `drum` are px at that bend, `radius` is in column widths.
export const FILM = { speed: 2600, arc: 46, drum: 150, follow: 14, radius: .82, move: SD.out + SD.in, leadWait: 1.2, neighboursAfter: 1.5 };
export const CONTACTS = { clockRefresh: 30, window: .75, photoToInk: SD.out, eyesExpandAt: SD.out / 2, scrollBack: SD.out, linksBefore: .1, formAfter: .15 };
export const NAV_COLOR = .5;
export const ENTRY = { loader: 1.2, portfolioMorph: 2.38, portfolioPhotoAt: 1.08, portfolioPhoto: 2 };

export function introTiming(preset: Preset) {
  const dustStart = INTRO.warmup;
  const morphStart = dustStart + SD.in;
  const morphDuration = preset.morph.duration + preset.morph.stagger;
  const portraitStart = morphStart + morphDuration;
  const photoStart = portraitStart + preset.photo.delay;
  const nameOut = photoStart + preset.photo.duration * INTRO.nameExitPhotoFraction;
  const textStart = nameOut + SD.out;
  return {
    dustStart, morphStart, morphDuration, portraitStart, photoStart, photoDuration: preset.photo.duration,
    nameOut, textStart, headerStart: textStart + NM.headerAt, scrollStart: textStart + NM.scrollAt,
  };
}
