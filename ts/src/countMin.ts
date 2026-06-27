/** Count-Min Sketch reader — frequency estimates over a Python-serialized table. */

import { hash64 } from "./hashing.js";
import { b64ToBytes, type CountMinDict } from "./types.js";

export class CountMinSketch {
  readonly width: number;
  readonly depth: number;
  readonly seed: number;
  readonly total: number;
  private readonly table: number[];
  private readonly rowSeeds: number[];
  private readonly tracked: Record<string, number>;

  constructor(
    width: number,
    depth: number,
    seed: number,
    total: number,
    table: number[],
    tracked: Record<string, number>,
  ) {
    this.width = width;
    this.depth = depth;
    this.seed = seed;
    this.total = total;
    this.table = table;
    this.tracked = tracked;
    // per-row seeds derived the same way as Python (mod 2^32)
    this.rowSeeds = [];
    for (let row = 0; row < depth; row++) {
      this.rowSeeds.push((seed + row * 0x9e3779b1) >>> 0);
    }
  }

  static fromDict(d: CountMinDict): CountMinSketch {
    if (d.type !== "count_min") {
      throw new Error(`not a count_min dict: ${d.type}`);
    }
    const raw = b64ToBytes(d.table);
    const n = d.width * d.depth;
    const table: number[] = new Array(n);
    const view = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
    for (let i = 0; i < n; i++) {
      table[i] = view.getUint32(i * 4, true); // little-endian
    }
    return new CountMinSketch(
      d.width,
      d.depth,
      d.seed,
      d.total,
      table,
      d.tracked ?? {},
    );
  }

  private columns(item: unknown): number[] {
    const cols: number[] = new Array(this.depth);
    const w = BigInt(this.width);
    for (let row = 0; row < this.depth; row++) {
      cols[row] = Number(hash64(item, this.rowSeeds[row]) % w);
    }
    return cols;
  }

  estimate(item: unknown): number {
    const cols = this.columns(item);
    let min = Infinity;
    for (let row = 0; row < this.depth; row++) {
      const v = this.table[row * this.width + cols[row]];
      if (v < min) min = v;
    }
    return min;
  }

  /** Top-k by estimate over tracked items (matches Python heavy_hitters). */
  heavyHitters(k: number): Array<[string, number]> {
    const scored: Array<[string, number]> = Object.keys(this.tracked).map(
      (it) => [it, this.estimate(it)],
    );
    scored.sort((a, b) => b[1] - a[1]);
    return scored.slice(0, k);
  }
}
