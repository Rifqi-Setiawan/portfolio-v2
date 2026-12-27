/** Also written in index.html and the scene stylesheets; `node scripts/scene-revisions.mjs` updates them all. */
const REVISIONS = { hero: '?v=78f22676b50b', about: '?v=ed8c4936086d' };

export function sceneRevision(kind: 'hero' | 'about'): string {
  return REVISIONS[kind];
}
