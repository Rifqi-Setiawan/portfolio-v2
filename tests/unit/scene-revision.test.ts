import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import { sceneRevision } from '../../src/core/scenes';

// The server lets browsers keep /scenes/ for a year, so changed files need a changed address.
it('gives the hero files a new address whenever one of them changes', () => {
  const folder = 'public/scenes/hero/', hash = createHash('sha256');
  for (const name of readdirSync(folder).sort()) {
    const file = readFileSync(folder + name);
    hash.update(name).update(name.endsWith('.json') ? file.toString().replace(/\r\n/g, '\n') : file);
  }
  const revision = `?v=${hash.digest('hex').slice(0, 12)}`;
  expect(sceneRevision('hero')).toBe(revision);
  expect(sceneRevision('about')).toBe('');
  expect(readFileSync('index.html', 'utf8')).toContain(`'${revision}'`);
  for (const [sheet, count] of [['entry', 1], ['hero', 2]] as const) {
    const urls = readFileSync(`src/styles/${sheet}.css`, 'utf8').match(/\/scenes\/hero\/[^)]*/g)!;
    expect(urls).toHaveLength(count);
    for (const url of urls) expect(url.endsWith(revision), url).toBe(true);
  }
});
