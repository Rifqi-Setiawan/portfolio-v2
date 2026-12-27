import { FILM } from '../core/timings';

/** Scroll speed in px/s to a signed bend: 1 is the most the pictures ever curve. */
export function bendFor(speed: number): number {
  const amount = Math.max(-1, Math.min(1, speed / FILM.speed));
  return Math.abs(amount) < .02 ? 0 : amount;
}

/** Which way the strip runs: the next project comes from the right, also from the last one round to the first. */
export function filmDirection(from: number, to: number, count: number): 1 | -1 {
  if (to === (from + 1) % count) return 1;
  if (from === (to + 1) % count) return -1;
  return to > from ? 1 : -1;
}

/** The strip lies flat at both ends of a move and curves most halfway. */
export function filmRoll(progress: number): number {
  return progress <= 0 || progress >= 1 ? 0 : Math.sin(Math.PI * progress);
}
