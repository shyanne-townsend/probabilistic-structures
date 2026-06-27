import { describe, expect, it } from "vitest";

import {
  doubleHash,
  fnv1a64,
  hash64,
  hash64Mixed,
  kIndices,
  mix64,
  toBytes,
} from "../src/hashing.js";

/**
 * Cross-language parity: these reference values were produced by the Python
 * `probstructs.hashing` module.  If they ever diverge, the serialized fixtures
 * become unreadable, so this is the canary.
 */
describe("hashing parity with Python", () => {
  it("fnv1a64 known vectors", () => {
    expect(fnv1a64(new Uint8Array())).toBe(14695981039346656037n);
    expect(fnv1a64(toBytes("a"))).toBe(12638187200555641996n);
    expect(fnv1a64(toBytes("foobar"), 7)).toBe(27916084410503379n);
  });

  it("mix64 matches", () => {
    expect(mix64(1n)).toBe(6238072747940578789n);
  });

  it("hash64 / hash64Mixed match", () => {
    expect(hash64("hello", 3)).toBe(16406694749856026166n);
    expect(hash64Mixed("hello", 3)).toBe(2040289154717489593n);
  });

  it("kIndices matches", () => {
    expect(kIndices("hello", 5, 1000, 3)).toEqual([958, 767, 576, 385, 194]);
  });
});

describe("hashing internals", () => {
  it("toBytes canonicalisation", () => {
    expect(Array.from(toBytes("abc"))).toEqual([97, 98, 99]);
    expect(new TextDecoder().decode(toBytes(42))).toBe("i:42");
    expect(new TextDecoder().decode(toBytes(true))).toBe("b:1");
  });

  it("fnv stays in 64 bits", () => {
    const h = fnv1a64(toBytes("a longer string"), 12345);
    expect(h).toBeGreaterThanOrEqual(0n);
    expect(h).toBeLessThanOrEqual((1n << 64n) - 1n);
  });

  it("doubleHash h2 is odd", () => {
    const [, h2] = doubleHash(toBytes("x"));
    expect(h2 & 1n).toBe(1n);
  });

  it("seed changes hash", () => {
    expect(hash64("hello", 0)).not.toBe(hash64("hello", 1));
  });
});
