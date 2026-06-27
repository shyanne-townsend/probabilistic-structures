# probabilistic-structures

A polyglot library of **probabilistic data structures implemented from scratch**,
with a **language-portable JSON serialization format**.

- **Python 3.10** (`python/`) — the reference implementation. Builds, queries,
  and serializes every structure.
- **TypeScript on Node 22** (`ts/`) — an independent client that *loads the
  Python-produced JSON* and answers the same queries, proving the serialized
  format is cross-language compatible.

The two implementations share **no code**. They only share a precisely specified
hashing scheme and JSON format (documented below). Committed fixtures in
`fixtures/` are produced by Python and read back by the TypeScript test suite.

## Structures

| Structure | Answers | Key parameters |
|---|---|---|
| **Bloom filter** | approximate set membership (no false negatives) | optimal `m`, `k` from capacity `n` + target FPP `p` |
| **Counting Bloom filter** | membership **with deletion** | per-bucket counters (4/8/16-bit, saturating) |
| **Count-Min Sketch** | frequency estimate + heavy hitters | `width`, `depth` from error `ε`, confidence `1-δ` |
| **HyperLogLog** | distinct-count (cardinality) | `precision` p ⇒ `2^p` registers; linear-counting small-range bias correction |
| **MinHash** | Jaccard similarity between sets | `num_perm` permutations |

## Layout

```
python/
  probstructs/
    hashing.py        # FNV-1a + SplitMix64 finalizer, double hashing (shared scheme)
    bloom.py          # BloomFilter + optimal_m / optimal_k
    counting_bloom.py # CountingBloomFilter (deletion)
    count_min.py      # CountMinSketch (+ heavy hitters)
    hyperloglog.py    # HyperLogLog (+ bias correction, merge)
    minhash.py        # MinHash / Jaccard estimator (+ merge)
    serialization.py  # to_json / from_json dispatch + save / load
    cli.py            # build/query CLI
  gen_fixtures.py     # writes fixtures/ + manifest.json consumed by TS tests
  tests/              # pytest suite (incl. statistical accuracy tests)
ts/
  src/                # independent readers for each structure + dispatch loader + CLI
  test/               # vitest suite (hashing parity + reads Python fixtures)
fixtures/             # Python-produced JSON + manifest of expected answers (tracked)
```

## Quickstart

### Python

```bash
cd python
python -m pytest                       # run tests
python gen_fixtures.py                  # regenerate cross-language fixtures
python -m probstructs.cli bloom-build --capacity 1000 --fpp 0.01 \
    --items a b c --out /tmp/bloom.json
python -m probstructs.cli bloom-query --in /tmp/bloom.json --item a   # -> true
```

### TypeScript

```bash
cd ts
npm install
npm run typecheck
npm test                               # incl. tests that read Python fixtures
node --import tsx src/cli.ts ../fixtures/bloom.json query item-1       # -> true
node --import tsx src/cli.ts jaccard ../fixtures/minhash_a.json ../fixtures/minhash_b.json
```

## The shared hashing scheme

Cross-language reproducibility requires both sides to compute **bit-identical**
hashes. Python's built-in `hash()` is salted and unusable, so we define hashing
explicitly. All arithmetic is modulo `2^64` (TypeScript uses `BigInt`).

1. **Canonicalisation** (`to_bytes`): `bytes` verbatim; `str` → UTF-8;
   `bool` → `b:1`/`b:0`; `int` → ASCII of `i:<n>`; otherwise `str(x)` UTF-8.
2. **FNV-1a 64-bit** with the seed XORed into the offset basis:
   `h = (0xcbf29ce484222325 ^ seed)`, then for each byte
   `h = ((h ^ byte) * 0x100000001b3) mod 2^64`.
3. **SplitMix64 finalizer** (`mix64`) is applied **only** where the *position*
   of bits matters (HyperLogLog slices the top `p` bits, and FNV-1a diffuses its
   high bits poorly). Structures that take `hash mod m` of the low bits
   (Count-Min, MinHash, Bloom double-hashing) use raw FNV-1a.
4. **Double hashing** (Kirsch-Mitzenmacher) synthesises `k` Bloom indices from
   two base hashes: `h_i = (h1 + i·h2) mod m`, with `h2` forced odd.

## Serialization format

Every structure serializes to a JSON object with a `type` discriminator and a
`version`. Numeric arrays (bit arrays, counters, registers, signatures) are
**base64-encoded** so they round-trip exactly across languages. JSON keys are
emitted **sorted** for stable cross-language diffs. The dispatch loader
(`from_json` / `fromJson`) selects the class from `type`.

### `bloom`
```json
{ "type": "bloom", "version": 1,
  "m": 9586, "k": 7, "seed": 42, "n_added": 500,
  "bits": "<base64 of ceil(m/8) bytes, bit i = byte[i>>3] & (1<<(i&7))>" }
```

### `counting_bloom`
```json
{ "type": "counting_bloom", "version": 1,
  "m": 9586, "k": 7, "seed": 7, "counter_bits": 8, "n_added": 250,
  "counts": "<base64; 8-bit: one byte/counter; 16-bit: LE uint16; 4-bit: two counters/byte, low nibble first>" }
```

### `count_min`
```json
{ "type": "count_min", "version": 1,
  "width": 2719, "depth": 5, "seed": 99, "total": 11475,
  "table": "<base64 of width*depth little-endian uint32, row-major>",
  "tracked": { "tok-50": 150, "tok-49": 147 } }
```
Row `r` uses seed `(seed + r*0x9E3779B1) mod 2^32`. `tracked` is an optional map
of string items → estimate used to answer heavy-hitter queries without a second
pass.

### `hyperloglog`
```json
{ "type": "hyperloglog", "version": 1,
  "precision": 14, "seed": 5,
  "registers": "<base64 of 2^precision bytes, one rank per register>" }
```
Register index = top `precision` bits of `mix64(fnv1a64(item, seed))`; the
register stores the leftmost-1-bit position (rank) of the remaining bits.

### `minhash`
```json
{ "type": "minhash", "version": 1,
  "num_perm": 256, "seed": 3,
  "signature": "<base64 of num_perm little-endian uint32 minima>" }
```
Permutation `i` is `((a_i·x + b_i) mod (2^61 - 1)) mod 2^32` with `(a_i, b_i)`
derived deterministically from `seed` and `i`.

## Accuracy guarantees (exercised by tests)

- **Bloom**: zero false negatives; observed FPP near the configured target.
- **Count-Min**: estimates never under-count; additive error ≤ `ε·N` w.h.p.
- **HyperLogLog**: relative error within ~3% at precision 14 (std. error ≈0.65%).
- **MinHash**: Jaccard estimate within ~5% of the true value at 256–512 perms.

See `TASK.md` for extension tasks.
