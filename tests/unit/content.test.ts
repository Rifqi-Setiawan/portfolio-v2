import { describe, it, expect } from 'vitest';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { content } from '../../src/content';

const slugs = ['dapur-manis', 'tig-recruitment', 'tribunpass', 'wellmom', 'smokeguard', 'tel-u-cup', 'agentic-ai-kms'];
const bySlug = (s: string) => content.projects.find((p) => p.slug === s)!;

describe('content', () => {
  it('has seven projects in portfolio order', () => {
    expect(content.projects.map((p) => p.slug)).toEqual(slugs);
  });

  it('keeps every layered cover versioned and within the weight budget', () => {
    const rendered = content.projects.filter(p => p.layers);
    expect(rendered.map(p => p.slug)).toContain('dapur-manis');
    for (const p of rendered) {
      const file = (url: string) => readFileSync(`public${url.split('?')[0]}`);
      const plate = file(p.layers!.plate), depth = file(p.layers!.depth);
      const revision = createHash('sha256').update(plate).update(depth).digest('hex').slice(0, 12);
      for (const url of Object.values(p.layers!)) expect(url, p.slug).toMatch(new RegExp(`\\?v=${revision}$`));
      expect(depth.length / 1024, `${p.slug} depth`).toBeLessThanOrEqual(20);
      expect(plate.length / 1024, `${p.slug} plate`).toBeLessThanOrEqual(35);
      expect(readFileSync(`public${p.cover.split('?')[0]}`).length / 1024, `${p.slug} cover`).toBeLessThanOrEqual(90);
    }
  });

  it.each(['dapur-manis', 'tig-recruitment', 'agentic-ai-kms', 'tribunpass'])('versions both %s cover URLs when either image changes', slug => {
    const project = bySlug(slug);
    const paths = [1200, 2000].map(width => `/media/${slug}/cover-${width}.webp`);
    const hash = createHash('sha256');
    for (const path of paths) hash.update(readFileSync(`public${path}`));
    const revision = hash.digest('hex').slice(0, 12);
    expect([project.cover, project.media[0].src]).toEqual(paths.map(path => `${path}?v=${revision}`));
  });

  it('every project is complete', () => {
    for (const p of content.projects) {
      expect(p.headline.dim.length, p.slug).toBeGreaterThan(0);
      expect(p.headline.strong.length, p.slug).toBeGreaterThan(0);
      expect(p.about.trim().split(/\s+/).length, p.slug).toBeLessThanOrEqual(30);
      for (const v of Object.values(p.palette)) expect(v).toMatch(/^#[0-9a-f]{6}$/);
      expect(p.categories.length, p.slug).toBeGreaterThanOrEqual(1);
      expect(p.cover.length, p.slug).toBeGreaterThan(0);
      expect(p.media.length, p.slug).toBeGreaterThanOrEqual(1);
      expect(p.how.length, p.slug).toBeGreaterThanOrEqual(2);
    }
  });

  it('categories match spec', () => {
    const expected: Record<string, string[]> = {
      'dapur-manis': ['backend', 'ai'],
      'tig-recruitment': ['backend', 'ai'],
      tribunpass: ['backend'],
      wellmom: ['backend', 'ai'], smokeguard: ['ai'], 'tel-u-cup': ['backend', 'ai'],
      'agentic-ai-kms': ['ai', 'data'],
    };
    for (const [s, c] of Object.entries(expected)) expect(bySlug(s).categories).toEqual(c);
  });

  it('palettes match asset table', () => {
    const expected: Record<string, [string, string, string]> = {
      'dapur-manis': ['#e8dccb', '#21170f', '#9a5a22'],
      'tig-recruitment': ['#d6d9de', '#151a21', '#34508f'],
      tribunpass: ['#d8dccb', '#16201a', '#2f6b3a'],
      wellmom: ['#e6d6cf', '#22191a', '#b24a6b'],
      smokeguard: ['#ddd0c8', '#1d1716', '#c0351f'],
      'tel-u-cup': ['#d6d9cf', '#171a16', '#c1561b'],
      'agentic-ai-kms': ['#dcd8c4', '#1a1b14', '#5d7a1f'],
    };
    for (const [s, [bg, fg, accent]] of Object.entries(expected)) expect(bySlug(s).palette).toEqual({ bg, fg, accent });
  });

  it('slugs are url-safe and unique', () => {
    const all = content.projects.map((p) => p.slug);
    expect(new Set(all).size).toBe(all.length);
    for (const s of all) expect(s).toMatch(/^[a-z0-9]+(-[a-z0-9]+)*$/);
  });

  it('includes architecture on the diagram projects and omits Snowflake identifiers', () => {
    const withArch = content.projects.filter((p) => p.architecture).map((p) => p.slug);
    expect(withArch).toEqual(slugs);
    const s = JSON.stringify(content);
    expect(s).not.toMatch(/snowflakecomputing|\.snowflake\.com/i);
    expect(s).not.toMatch(/snowflake\W{0,3}(account|identifier|locator)/i);
    expect(s).not.toMatch(/\b[a-z0-9]{5,}-[a-z0-9]{3,}\.snowflake/i);
  });
});
