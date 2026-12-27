/** Also written in index.html and the hero stylesheets; tests/unit/scene-revision.test.ts prints the value to use. */
const HERO_REVISION = '?v=37196f12b2f8';

export function sceneRevision(kind: 'hero' | 'about'): string {
  return kind === 'hero' ? HERO_REVISION : '';
}
