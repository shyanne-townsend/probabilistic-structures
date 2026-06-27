/** Bloom filter reader — loads a Python-serialized filter and answers membership. */

import { kIndices } from "./hashing.js";
import { b64ToBytes, type BloomDict } from "./types.js";

export class BloomFilter {
  readonly m: number;
  readonly k: number;
  readonly seed: number;
  readonly nAdded: number;
  private readonly bits: Uint8Array;

  constructor(m: number, k: number, seed: number, nAdded: number, bits: Uint8Array) {
    this.m = m;
    this.k = k;
    this.seed = seed;
    this.nAdded = nAdded;
    this.bits = bits;
  }

  static fromDict(d: BloomDict): BloomFilter {
    if (d.type !== "bloom") {
      throw new Error(`not a bloom dict: ${d.type}`);
    }
    const bits = b64ToBytes(d.bits);
    const expected = (d.m + 7) >> 3;
    if (bits.length !== expected) {
      throw new Error(
        `bit array length mismatch: got ${bits.length}, expected ${expected}`,
      );
    }
    return new BloomFilter(d.m, d.k, d.seed, d.n_added, bits);
  }

  private getBit(idx: number): boolean {
    return (this.bits[idx >> 3] & (1 << (idx & 7))) !== 0;
  }

  contains(item: unknown): boolean {
    for (const idx of kIndices(item, this.k, this.m, this.seed)) {
      if (!this.getBit(idx)) return false;
    }
    return true;
  }

  bitsSet(): number {
    let count = 0;
    for (const b of this.bits) {
      let v = b;
      while (v) {
        v &= v - 1;
        count++;
      }
    }
    return count;
  }
}
