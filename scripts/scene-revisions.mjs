// Usage: node scripts/scene-revisions.mjs
// Run after changing anything in public/scenes: gives the changed scene a new address in code, CSS and index.html.
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';

const written = ['src/core/scenes.ts', 'index.html'];
const sheets = { hero: ['entry', 'hero'], about: ['about', 'contacts'] };
for (const kind of ['hero', 'about']) {
  const folder = `public/scenes/${kind}/`, hash = createHash('sha256');
  for (const name of readdirSync(folder).sort()) {
    const file = readFileSync(folder + name);
    hash.update(name).update(name.endsWith('.json') ? file.toString().replace(/\r\n/g, '\n') : file);
  }
  const revision = `?v=${hash.digest('hex').slice(0, 12)}`;
  const edit = (file, pattern, to) => writeFileSync(file, readFileSync(file, 'utf8').replace(pattern, to));
  for (const file of written) edit(file, new RegExp(`${kind}: '\\?v=\\w+'`), `${kind}: '${revision}'`);
  for (const sheet of sheets[kind]) {
    edit(`src/styles/${sheet}.css`, new RegExp(`(/scenes/${kind}/[a-z-]+\\.webp)(\\?v=\\w+)?`, 'g'), `$1${revision}`);
  }
  console.log(kind, revision);
}
