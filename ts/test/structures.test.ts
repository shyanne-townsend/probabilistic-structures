import { describe, expect, it } from "vitest";

import { fromDict, fromJson } from "../src/index.js";
import { BloomFilter } from "../src/bloom.js";
import { CountMinSketch } from "../src/countMin.js";
import { HyperLogLog } from "../src/hyperloglog.js";
import type {
  BloomDict,
  CountMinDict,
  HyperLogLogDict,
} from "../src/types.js";

describe("dispatch loader", () => {
  it("rejects unknown type", () => {
    expect(() => fromJson(JSON.stringify({ type: "nope" }))).toThrow();
  });

  it("loads a hand-built bloom dict", () => {
    // m=8 bits => 1 byte; set all bits so anything 'contains'
    const d: BloomDict = {
      type: "bloom",
      version: 1,
      m: 8,
      k: 1,
      seed: 0,
      n_added: 0,
      bits: Buffer.from([0xff]).toString("base64"),
    };
    const bf = fromDict(d) as BloomFilter;
    expect(bf.contains("anything")).toBe(true);
  });

  it("validates bloom bit length", () => {
    const d: BloomDict = {
      type: "bloom",
      version: 1,
      m: 64,
      k: 1,
      seed: 0,
      n_added: 0,
      bits: Buffer.from([0x00]).toString("base64"), // too short
    };
    expect(() => fromDict(d)).toThrow(/length mismatch/);
  });
});

describe("HyperLogLog reader can also build", () => {
  it("empty registers estimate ~0", () => {
    const d: HyperLogLogDict = {
      type: "hyperloglog",
      version: 1,
      precision: 8,
      seed: 0,
      registers: Buffer.alloc(256).toString("base64"),
    };
    const hll = fromDict(d) as HyperLogLog;
    expect(hll.cardinality()).toBe(0);
  });

  it("adding distinct items grows the estimate", () => {
    const hll = new HyperLogLog(12, 0, new Uint8Array(1 << 12));
    for (let i = 0; i < 2000; i++) hll.add(String(i));
    const est = hll.cardinality();
    expect(Math.abs(est - 2000) / 2000).toBeLessThan(0.05);
  });
});

describe("Count-Min reader handles missing tracked", () => {
  it("works without a tracked map", () => {
    // width=2, depth=1, table=[5, 0]
    const table = Buffer.alloc(8);
    table.writeUInt32LE(5, 0);
    table.writeUInt32LE(0, 4);
    const d: CountMinDict = {
      type: "count_min",
      version: 1,
      width: 2,
      depth: 1,
      seed: 0,
      total: 5,
      table: table.toString("base64"),
    };
    const cms = fromDict(d) as CountMinSketch;
    expect(cms.heavyHitters(5)).toEqual([]);
  });
});
