/** Counting Bloom filter reader — membership over Python-serialized counters. */

import { kIndices } from "./hashing.js";
import { b64ToBytes, type CountingBloomDict } from "./types.js";

export class CountingBloomFilter {
  readonly m: number;
  readonly k: number;
  readonly seed: number;
  readonly counterBits: number;
  readonly nAdded: number;
  private readonly counts: number[];

  constructor(
    m: number,
    k: number,
    seed: number,
    counterBits: number,
    nAdded: number,
    counts: number[],
  ) {
    this.m = m;
    this.k = k;
    this.seed = seed;
    this.counterBits = counterBits;
    this.nAdded = nAdded;
    this.counts = counts;
  }

  static fromDict(d: CountingBloomDict): CountingBloomFilter {
    if (d.type !== "counting_bloom") {
      throw new Error(`not a counting_bloom dict: ${d.type}`);
    }
    const raw = b64ToBytes(d.counts);
    const counts = CountingBloomFilter.unpack(raw, d.m, d.counter_bits);
    return new CountingBloomFilter(
      d.m,
      d.k,
      d.seed,
      d.counter_bits,
      d.n_added,
      counts,
    );
  }

  private static unpack(raw: Uint8Array, m: number, counterBits: number): number[] {
    const counts: number[] = new Array(m);
    if (counterBits === 8) {
      for (let i = 0; i < m; i++) counts[i] = raw[i];
      return counts;
    }
    if (counterBits === 16) {
      for (let i = 0; i < m; i++) counts[i] = raw[2 * i] | (raw[2 * i + 1] << 8);
      return counts;
    }
    // 4-bit: two counters per byte, low nibble first
    for (let i = 0; i < m; i++) {
      const byte = raw[i >> 1];
      counts[i] = i & 1 ? (byte >> 4) & 0xf : byte & 0xf;
    }
    return counts;
  }

  contains(item: unknown): boolean {
    for (const idx of kIndices(item, this.k, this.m, this.seed)) {
      if (this.counts[idx] <= 0) return false;
    }
    return true;
  }

  countOfBuckets(item: unknown): number[] {
    return kIndices(item, this.k, this.m, this.seed).map((i) => this.counts[i]);
  }
}
