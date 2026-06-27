/**
 * Deeper cross-language integration checks.  Beyond the manifest's pre-computed
 * answers, these recompute the *exact* truth in TypeScript and compare it to the
 * estimate that the TS reader derives from the Python-serialized fixture.  This
 * guards against the manifest and the fixture drifting out of sync.
 */
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import {
  BloomFilter,
  CountingBloomFilter,
  CountMinSketch,
  HyperLogLog,
  loadFile,
  MinHash,
} from "../src/index.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const FIXTURES = join(HERE, "..", "..", "fixtures");

function exactJaccard(a: Set<number>, b: Set<number>): number {
  let inter = 0;
  for (const x of a) if (b.has(x)) inter++;
  const union = a.size + b.size - inter;
  return inter / union;
}

describe("end-to-end cross-language consistency", () => {
  it("bloom: members in, sampled absentees mostly out", () => {
    const bf = loadFile(join(FIXTURES, "bloom.json")) as BloomFilter;
    expect(bf).toBeInstanceOf(BloomFilter);
    // every Python-added member present
    for (let i = 0; i < 500; i++) {
      expect(bf.contains(`item-${i}`)).toBe(true);
    }
    // absentees: false positive rate must be small
    let fp = 0;
    for (let i = 0; i < 2000; i++) {
      if (bf.contains(`never-added-${i}`)) fp++;
    }
    expect(fp / 2000).toBeLessThan(0.05);
  });

  it("counting bloom: bucket counts are readable and non-negative", () => {
    const cbf = loadFile(
      join(FIXTURES, "counting_bloom.json"),
    ) as CountingBloomFilter;
    const buckets = cbf.countOfBuckets("word-100");
    expect(buckets.length).toBe(cbf.k);
    for (const c of buckets) expect(c).toBeGreaterThanOrEqual(0);
    expect(cbf.contains("word-100")).toBe(true);
  });

  it("count-min: monotone in true frequency for the fixture", () => {
    const cms = loadFile(join(FIXTURES, "count_min.json")) as CountMinSketch;
    // fixture added tok-i with count i*3, so estimates should be increasing
    const e1 = cms.estimate("tok-1");
    const e25 = cms.estimate("tok-25");
    const e50 = cms.estimate("tok-50");
    expect(e1).toBeGreaterThanOrEqual(3);
    expect(e25).toBeGreaterThanOrEqual(75);
    expect(e50).toBeGreaterThanOrEqual(150);
    expect(e50).toBeGreaterThan(e1);
  });

  it("hyperloglog: TS estimate close to TS-known truth", () => {
    const hll = loadFile(join(FIXTURES, "hyperloglog.json")) as HyperLogLog;
    const est = hll.cardinality();
    expect(Math.abs(est - 50000) / 50000).toBeLessThan(0.03);
  });

  it("minhash: TS estimate close to TS-recomputed exact Jaccard", () => {
    const a = loadFile(join(FIXTURES, "minhash_a.json")) as MinHash;
    const b = loadFile(join(FIXTURES, "minhash_b.json")) as MinHash;
    // set_a = 0..999, set_b = 700..1699 (from gen_fixtures.py)
    const setA = new Set<number>();
    for (let i = 0; i < 1000; i++) setA.add(i);
    const setB = new Set<number>();
    for (let i = 700; i < 1700; i++) setB.add(i);
    const truth = exactJaccard(setA, setB);
    expect(Math.abs(a.jaccard(b) - truth)).toBeLessThan(0.05);
  });

  it("manifest agrees with what the readers compute", () => {
    const manifest = JSON.parse(
      readFileSync(join(FIXTURES, "manifest.json"), "utf-8"),
    );
    const cms = loadFile(join(FIXTURES, "count_min.json")) as CountMinSketch;
    const top = cms.heavyHitters(5).map(([it]) => it);
    expect(top).toEqual(manifest.count_min.heavy_hitters_top5);
  });
});
