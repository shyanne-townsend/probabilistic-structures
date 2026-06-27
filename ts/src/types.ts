/** Shared serialization dict shapes — mirror of the Python JSON format. */

export interface BloomDict {
  type: "bloom";
  version: number;
  m: number;
  k: number;
  seed: number;
  n_added: number;
  bits: string; // base64
}

export interface CountingBloomDict {
  type: "counting_bloom";
  version: number;
  m: number;
  k: number;
  seed: number;
  counter_bits: number;
  n_added: number;
  counts: string; // base64
}

export interface CountMinDict {
  type: "count_min";
  version: number;
  width: number;
  depth: number;
  seed: number;
  total: number;
  table: string; // base64 of little-endian uint32[]
  tracked?: Record<string, number>;
}

export interface HyperLogLogDict {
  type: "hyperloglog";
  version: number;
  precision: number;
  seed: number;
  registers: string; // base64
}

export interface MinHashDict {
  type: "minhash";
  version: number;
  num_perm: number;
  seed: number;
  signature: string; // base64 of little-endian uint32[]
}

export type StructureDict =
  | BloomDict
  | CountingBloomDict
  | CountMinDict
  | HyperLogLogDict
  | MinHashDict;

/** Decode a base64 string into a Uint8Array (Node Buffer-backed). */
export function b64ToBytes(s: string): Uint8Array {
  return new Uint8Array(Buffer.from(s, "base64"));
}
