/** HyperLogLog reader — cardinality estimation over Python-serialized registers. */

import { hash64Mixed, MASK64 } from "./hashing.js";
import { b64ToBytes, type HyperLogLogDict } from "./types.js";

function alpha(m: number): number {
  if (m === 16) return 0.673;
  if (m === 32) return 0.697;
  if (m === 64) return 0.709;
  return 0.7213 / (1.0 + 1.079 / m);
}

export class HyperLogLog {
  readonly precision: number;
  readonly seed: number;
  readonly m: number;
  private readonly alphaM: number;
  private readonly registers: Uint8Array;

  constructor(precision: number, seed: number, registers: Uint8Array) {
    this.precision = precision;
    this.seed = seed;
    this.m = 1 << precision;
    this.alphaM = alpha(this.m);
    this.registers = registers;
  }

  static fromDict(d: HyperLogLogDict): HyperLogLog {
    if (d.type !== "hyperloglog") {
      throw new Error(`not a hyperloglog dict: ${d.type}`);
    }
    const registers = b64ToBytes(d.registers);
    const m = 1 << d.precision;
    if (registers.length !== m) {
      throw new Error(
        `register length mismatch: got ${registers.length}, expected ${m}`,
      );
    }
    return new HyperLogLog(d.precision, d.seed, registers);
  }

  /** Add an item locally (so the TS reader can also be used as a builder). */
  add(item: unknown): void {
    const h = hash64Mixed(item, this.seed);
    const idx = Number(h >> BigInt(64 - this.precision));
    const w = (h << BigInt(this.precision)) & MASK64;
    const rank = this.leadingZerosRank(w);
    if (rank > this.registers[idx]) this.registers[idx] = rank;
  }

  private leadingZerosRank(w: bigint): number {
    const maxBits = 64 - this.precision;
    if (w === 0n) return maxBits + 1;
    // bit length of the 64-bit value
    let bitLen = 0;
    let v = w;
    while (v > 0n) {
      v >>= 1n;
      bitLen++;
    }
    const lz = 64 - bitLen;
    return Math.min(lz, maxBits) + 1;
  }

  private rawEstimate(): number {
    let s = 0.0;
    for (const r of this.registers) {
      s += 2.0 ** -r;
    }
    return (this.alphaM * this.m * this.m) / s;
  }

  count(): number {
    const e = this.rawEstimate();
    if (e <= 2.5 * this.m) {
      let zeros = 0;
      for (const r of this.registers) if (r === 0) zeros++;
      if (zeros !== 0) {
        return this.m * Math.log(this.m / zeros);
      }
    }
    return e;
  }

  cardinality(): number {
    return Math.round(this.count());
  }
}
