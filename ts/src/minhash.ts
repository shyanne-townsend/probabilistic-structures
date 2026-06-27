/** MinHash reader — Jaccard estimation over Python-serialized signatures. */

import { b64ToBytes, type MinHashDict } from "./types.js";

export class MinHash {
  readonly numPerm: number;
  readonly seed: number;
  private readonly sig: number[];

  constructor(numPerm: number, seed: number, sig: number[]) {
    this.numPerm = numPerm;
    this.seed = seed;
    this.sig = sig;
  }

  static fromDict(d: MinHashDict): MinHash {
    if (d.type !== "minhash") {
      throw new Error(`not a minhash dict: ${d.type}`);
    }
    const raw = b64ToBytes(d.signature);
    const view = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
    const sig: number[] = new Array(d.num_perm);
    for (let i = 0; i < d.num_perm; i++) {
      sig[i] = view.getUint32(i * 4, true); // little-endian uint32
    }
    return new MinHash(d.num_perm, d.seed, sig);
  }

  get signature(): number[] {
    return [...this.sig];
  }

  jaccard(other: MinHash): number {
    if (other.numPerm !== this.numPerm || other.seed !== this.seed) {
      throw new Error("signatures must share num_perm and seed");
    }
    let matches = 0;
    for (let i = 0; i < this.numPerm; i++) {
      if (this.sig[i] === other.sig[i]) matches++;
    }
    return matches / this.numPerm;
  }
}
