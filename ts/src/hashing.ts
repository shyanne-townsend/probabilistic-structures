/**
 * Deterministic seeded hashing — a bit-exact port of the Python
 * `probstructs.hashing` module.
 *
 * Every operation uses `BigInt` masked to 64 bits so the results match a
 * language using unsigned 64-bit integers.  These functions MUST stay in lock
 * step with the Python implementation or cross-language fixtures will fail.
 */

export const MASK64 = (1n << 64n) - 1n;
const FNV64_OFFSET = 0xcbf29ce484222325n;
const FNV64_PRIME = 0x100000001b3n;

/** Canonicalise an item into bytes, matching Python `to_bytes`. */
export function toBytes(item: unknown): Uint8Array {
  if (item instanceof Uint8Array) return item;
  if (typeof item === "string") return new TextEncoder().encode(item);
  if (typeof item === "boolean") {
    return new TextEncoder().encode(item ? "b:1" : "b:0");
  }
  if (typeof item === "bigint") {
    return new TextEncoder().encode("i:" + item.toString());
  }
  if (typeof item === "number" && Number.isInteger(item)) {
    return new TextEncoder().encode("i:" + item.toString());
  }
  return new TextEncoder().encode(String(item));
}

/** 64-bit FNV-1a hash with an integer seed XORed into the offset basis. */
export function fnv1a64(data: Uint8Array, seed: bigint | number = 0): bigint {
  const s = BigInt(seed) & MASK64;
  let h = (FNV64_OFFSET ^ s) & MASK64;
  for (let i = 0; i < data.length; i++) {
    h ^= BigInt(data[i]);
    h = (h * FNV64_PRIME) & MASK64;
  }
  return h;
}

/** SplitMix64 finalizer — strong avalanche over all 64 bits. */
export function mix64(x: bigint): bigint {
  x &= MASK64;
  x ^= x >> 30n;
  x = (x * 0xbf58476d1ce4e5b9n) & MASK64;
  x ^= x >> 27n;
  x = (x * 0x94d049bb133111ebn) & MASK64;
  x ^= x >> 31n;
  return x & MASK64;
}

/** Single 64-bit digest for an item under a seed. */
export function hash64(item: unknown, seed: bigint | number = 0): bigint {
  return fnv1a64(toBytes(item), seed);
}

/** Well-mixed 64-bit digest: `mix64(fnv1a64(item, seed))`. */
export function hash64Mixed(item: unknown, seed: bigint | number = 0): bigint {
  return mix64(fnv1a64(toBytes(item), seed));
}

/** Two independent 32-bit halves (Kirsch-Mitzenmacher base hashes). */
export function doubleHash(
  data: Uint8Array,
  seed: bigint | number = 0,
): [bigint, bigint] {
  const s = BigInt(seed);
  const a = fnv1a64(data, s);
  const b = fnv1a64(data, s ^ 0x9e3779b97f4a7c15n);
  const h1 = a & 0xffffffffn;
  let h2 = (b >> 32n) & 0xffffffffn;
  h2 |= 1n; // must be odd & non-zero
  return [h1, h2];
}

/** Compute `k` bucket indices in `[0, m)` via double hashing. */
export function kIndices(
  item: unknown,
  k: number,
  m: number,
  seed: bigint | number = 0,
): number[] {
  const data = toBytes(item);
  const [h1, h2] = doubleHash(data, seed);
  const mB = BigInt(m);
  const out: number[] = [];
  for (let i = 0n; i < BigInt(k); i++) {
    const idx = (h1 + i * h2) % mB;
    out.push(Number(idx));
  }
  return out;
}
