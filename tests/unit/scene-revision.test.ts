import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import { sceneRevision } from '../../src/core/scenes';

const sheets = { hero: { entry: 1, hero: 2 }, about: { about: 1, contacts: 1 } };

// The server lets browsers keep /scenes/ for a year, so changed files need a changed address.
it.each(['hero', 'about'] as const)('gives the %s files a new address whenever one of them changes', kind => {
  const folder = `public/scenes/${kind}/`, hash = createHash('sha256');
  for (const name of readdirSync(folder).sort()) {
    const file = readFileSync(folder + name);
    hash.update(name).update(name.endsWith('.json') ? file.toString().replace(/\r\n/g, '\n') : file);
  }
  const revision = `?v=${hash.digest('hex').slice(0, 12)}`;
  expect(sceneRevision(kind)).toBe(revision);
  expect(readFileSync('index.html', 'utf8')).toContain(`${kind}: '${revision}'`);
  for (const [sheet, count] of Object.entries(sheets[kind])) {
    const urls = readFileSync(`src/styles/${sheet}.css`, 'utf8').match(new RegExp(`/scenes/${kind}/[^)']*`, 'g'))!;
    expect(urls).toHaveLength(count);
    for (const url of urls) expect(url.endsWith(revision), url).toBe(true);
  }
});
