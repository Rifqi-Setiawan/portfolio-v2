import type { Director } from '../core/director';
import { isNarrow, motionMode } from '../core/motion';
import { FILM } from '../core/timings';
import { CaseFilm } from '../gl/caseFilm';
import type { Stage } from '../gl/stage';
import { caseOpening } from './case';

/** Moving pictures for the case pages. Created with the first case, so other routes never pay for it. */
export function initCaseMotion(director: Director, getStage: () => Stage | null, slugs: string[]): () => CaseFilm | undefined {
  let film: CaseFilm | undefined;
  let timer = 0;
  const media = (slug: string) => document.querySelector<HTMLElement>(`.case__entry[data-case="${CSS.escape(slug)}"] .case__media`)!;
  function follow(): void {
    clearTimeout(timer);
    const state = director.state, stage = getStage();
    if (state.kind !== 'case' || !stage) { film?.leave(); return; }
    if (motionMode() !== 'full' || isNarrow()) return;
    film ??= new CaseFilm(stage);
    const at = slugs.indexOf(state.slug), n = slugs.length;
    const neighbours = [slugs[(at + 1) % n], slugs[(at + n - 1) % n]];
    film.watch(media(state.slug), neighbours.map(media));
    // The next and previous covers wait ready, so the strip can start on the click.
    timer = window.setTimeout(() => {
      for (const slug of neighbours) for (const image of caseOpening(slug)) void film?.prepare(image, false);
    }, FILM.neighboursAfter * 1000);
  }
  director.addEventListener('transitionstart', () => clearTimeout(timer));
  director.addEventListener('change', follow);
  director.addEventListener('ready', follow);
  return () => film;
}
