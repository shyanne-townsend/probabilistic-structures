/** Public entry point — load any serialized structure, dispatching on `type`. */

import { readFileSync } from "node:fs";

import { BloomFilter } from "./bloom.js";
import { CountingBloomFilter } from "./countingBloom.js";
import { CountMinSketch } from "./countMin.js";
import { HyperLogLog } from "./hyperloglog.js";
import { MinHash } from "./minhash.js";
import type { StructureDict } from "./types.js";

export { BloomFilter } from "./bloom.js";
export { CountingBloomFilter } from "./countingBloom.js";
export { CountMinSketch } from "./countMin.js";
export { HyperLogLog } from "./hyperloglog.js";
export { MinHash } from "./minhash.js";
export * from "./hashing.js";
export * from "./types.js";

export type LoadedStructure =
  | BloomFilter
  | CountingBloomFilter
  | CountMinSketch
  | HyperLogLog
  | MinHash;

/** Build a structure instance from a parsed JSON dict. */
export function fromDict(d: StructureDict): LoadedStructure {
  switch (d.type) {
    case "bloom":
      return BloomFilter.fromDict(d);
    case "counting_bloom":
      return CountingBloomFilter.fromDict(d);
    case "count_min":
      return CountMinSketch.fromDict(d);
    case "hyperloglog":
      return HyperLogLog.fromDict(d);
    case "minhash":
      return MinHash.fromDict(d);
    default: {
      const exhaustive: never = d;
      throw new Error(`unknown structure type: ${JSON.stringify(exhaustive)}`);
    }
  }
}

/** Parse a JSON string into a structure. */
export function fromJson(text: string): LoadedStructure {
  return fromDict(JSON.parse(text) as StructureDict);
}

/** Load and parse a structure from a JSON file path. */
export function loadFile(path: string): LoadedStructure {
  return fromJson(readFileSync(path, "utf-8"));
}
