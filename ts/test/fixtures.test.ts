import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import { beforeAll, describe, expect, it } from "vitest";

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

interface Manifest {
  bloom: {
    file: string;
    members: string[];
    non_members_sample: string[];
  };
  counting_bloom: {
    file: string;
    removed_absent: string[];
    still_present: string[];
  };
  count_min: {
    file: string;
    exact_frequencies: Record<string, number>;
    heavy_hitters_top5: string[];
  };
  hyperloglog: {
    file: string;
    true_cardinality: number;
    tolerance_fraction: number;
  };
  minhash: {
    file_a: string;
    file_b: string;
    true_jaccard: number;
    tolerance: number;
  };
}

let manifest: Manifest;

beforeAll(() => {
  manifest = JSON.parse(
    readFileSync(join(FIXTURES, "manifest.json"), "utf-8"),
  ) as Manifest;
});

describe("Bloom filter fixture (Python-written)", () => {
  it("reports every member present (no false negatives)", () => {
    const bf = loadFile(join(FIXTURES, manifest.bloom.file));
    expect(bf).toBeInstanceOf(BloomFilter);
    for (const m of manifest.bloom.members) {
      expect((bf as BloomFilter).contains(m)).toBe(true);
    }
  });

  it("false-positive rate stays low on known absentees", () => {
    const bf = loadFile(join(FIXTURES, manifest.bloom.file)) as BloomFilter;
    let fp = 0;
    for (const x of manifest.bloom.non_members_sample) {
      if (bf.contains(x)) fp++;
    }
    const rate = fp / manifest.bloom.non_members_sample.length;
    expect(rate).toBeLessThan(0.05);
  });
});

describe("Counting Bloom fixture", () => {
  it("removed items are absent, survivors present", () => {
    const cbf = loadFile(
      join(FIXTURES, manifest.counting_bloom.file),
    ) as CountingBloomFilter;
    for (const w of manifest.counting_bloom.still_present) {
      expect(cbf.contains(w)).toBe(true);
    }
    // most removed items should now be absent (a few may remain via overlap)
    let absent = 0;
    for (const w of manifest.counting_bloom.removed_absent) {
      if (!cbf.contains(w)) absent++;
    }
    expect(absent).toBeGreaterThan(
      manifest.counting_bloom.removed_absent.length * 0.8,
    );
  });
});

describe("Count-Min fixture", () => {
  it("estimates never under-count the exact frequencies", () => {
    const cms = loadFile(
      join(FIXTURES, manifest.count_min.file),
    ) as CountMinSketch;
    for (const [tok, exact] of Object.entries(
      manifest.count_min.exact_frequencies,
    )) {
      expect(cms.estimate(tok)).toBeGreaterThanOrEqual(exact);
    }
  });

  it("heavy hitters match the Python-computed top 5", () => {
    const cms = loadFile(
      join(FIXTURES, manifest.count_min.file),
    ) as CountMinSketch;
    const top = cms.heavyHitters(5).map(([it]) => it);
    expect(top).toEqual(manifest.count_min.heavy_hitters_top5);
  });
});

describe("HyperLogLog fixture", () => {
  it("estimates cardinality within tolerance", () => {
    const hll = loadFile(
      join(FIXTURES, manifest.hyperloglog.file),
    ) as HyperLogLog;
    const est = hll.cardinality();
    const truth = manifest.hyperloglog.true_cardinality;
    const relErr = Math.abs(est - truth) / truth;
    expect(relErr).toBeLessThan(manifest.hyperloglog.tolerance_fraction);
  });
});

describe("MinHash fixture", () => {
  it("estimates Jaccard within tolerance", () => {
    const a = loadFile(join(FIXTURES, manifest.minhash.file_a)) as MinHash;
    const b = loadFile(join(FIXTURES, manifest.minhash.file_b)) as MinHash;
    const est = a.jaccard(b);
    expect(Math.abs(est - manifest.minhash.true_jaccard)).toBeLessThan(
      manifest.minhash.tolerance,
    );
  });
});
