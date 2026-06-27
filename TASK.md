# Tasks

## Long-horizon goal

A polyglot probabilistic-data-structures library where a **Python reference
implementation** builds and serializes structures and an **independent
TypeScript client** loads the serialized JSON and answers the same queries —
proving the on-disk format is language-portable. All accuracy properties are
backed by statistical tests on both sides.

## Done (baseline)

- [x] Shared, documented, seeded hashing (FNV-1a + SplitMix64 finalizer, double hashing).
- [x] Bloom filter with optimal `m`/`k` sizing; no-false-negative + FPP-bound tests.
- [x] Counting Bloom filter with deletion; 4/8/16-bit saturating counters.
- [x] Count-Min Sketch with point estimates + heavy hitters; error-bound tests.
- [x] HyperLogLog with linear-counting bias correction + merge; cardinality tolerance tests.
- [x] MinHash / Jaccard estimator + merge; similarity tolerance tests.
- [x] Unified JSON serialization (base64 payloads, sorted keys, `type` dispatch).
- [x] Python CLI (build/query) and TS CLI (load/query/jaccard).
- [x] Committed fixtures + manifest; TS tests read Python-written fixtures.
- [x] Cross-language hashing parity test (Python reference vectors asserted in TS).

## Extension tasks

1. **Cuckoo filter** — add as a new structure (membership + deletion with better
   space than Counting Bloom); serialize and add a TS reader + parity tests.
2. **Register packing for HLL** — store 6-bit registers densely instead of one
   byte each; bump the `version` and have both sides read v1 and v2.
3. **HLL++ bias correction** — implement the empirical bias-correction tables
   from the Heule et al. paper and add accuracy tests at low cardinality.
4. **Count-Min conservative update** — implement conservative updates and show
   the reduced over-estimation in tests.
5. **LSH banding over MinHash** — add locality-sensitive hashing to find
   candidate near-duplicate pairs; serialize the band tables.
6. **Mergeable everything in TS** — make the TS readers also support `merge`
   and write a round-trip test (Python builds two, TS merges, compares).
7. **Property-based tests** — add `hypothesis` (Python) / `fast-check` (TS)
   generating random streams and asserting invariants.
8. **Benchmarks** — add timing/space benchmarks comparing each structure to an
   exact `set`/`dict` baseline.
9. **Streaming CLI** — read items from stdin so structures can be built over
   large inputs without materialising the whole stream.
10. **Format versioning** — define and test a migration path when a structure's
    serialized layout changes.

## Invariants to preserve

- The two language implementations share **no source**, only the documented
  hashing scheme and JSON format.
- Serialization keys stay **sorted**; numeric payloads stay **base64**.
- Any change to hashing or layout must update the parity reference vectors in
  `ts/test/hashing.test.ts` and regenerate `fixtures/`.
- `python -m pytest` and `npm test` (which reads the fixtures) must both stay green.
