/** Also written in index.html and the scene stylesheets; `node scripts/scene-revisions.mjs` updates them all. */
const REVISIONS = { hero: '?v=37196f12b2f8', about: '?v=f22f6c39d9b9' };

export function sceneRevision(kind: 'hero' | 'about'): string {
  return REVISIONS[kind];
}
