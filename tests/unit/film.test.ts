import { describe, expect, it } from 'vitest';
import { bendFor, filmDirection, filmRoll } from '../../src/gl/filmMath';

describe('film', () => {
  it('bends with speed, never past its limit, and ignores a crawl', () => {
    expect(bendFor(0)).toBe(0);
    expect(bendFor(4)).toBe(0);
    expect(bendFor(1e6)).toBe(1);
    expect(bendFor(-1e6)).toBe(-1);
    expect(bendFor(600)).toBeGreaterThan(0);
    expect(bendFor(-600)).toBe(-bendFor(600));
  });
  it('runs in the direction of the link, also around the ends', () => {
    expect(filmDirection(0, 1, 7)).toBe(1);
    expect(filmDirection(3, 2, 7)).toBe(-1);
    expect(filmDirection(6, 0, 7)).toBe(1);
    expect(filmDirection(0, 6, 7)).toBe(-1);
    expect(filmDirection(1, 5, 7)).toBe(1);
  });
  it('is flat at both ends of a move', () => {
    expect(filmRoll(0)).toBe(0);
    expect(filmRoll(1)).toBe(0);
    expect(filmRoll(.5)).toBe(1);
  });
});
