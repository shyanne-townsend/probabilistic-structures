"""Integration tests exercising the full build -> serialize -> reload flow.

These mirror the cross-language fixtures: they build each structure, serialize
to JSON, reload through the dispatch loader, and assert the reloaded structure
answers queries identically and within accuracy tolerances.  The TypeScript side
runs the analogous assertions against the same JSON.
"""

from __future__ import annotations

from probstructs import (
    BloomFilter,
    CountingBloomFilter,
    CountMinSketch,
    HyperLogLog,
    MinHash,
)
from probstructs.serialization import from_json, to_json


def test_bloom_full_flow():
    bf = BloomFilter.from_capacity(1000, 0.01, seed=42)
    members = [f"item-{i}" for i in range(500)]
    bf.add_all(members)
    reloaded = from_json(to_json(bf))
    for m in members:
        assert reloaded.contains(m)
    fp = sum(1 for i in range(2000) if reloaded.contains(f"absent-{i}"))
    assert fp / 2000 < 0.05


def test_counting_bloom_deletion_persists_through_serialization():
    cbf = CountingBloomFilter.from_capacity(1000, 0.01, seed=7)
    words = [f"word-{i}" for i in range(300)]
    cbf.add_all(words)
    for w in words[:50]:
        cbf.remove(w)
    reloaded = from_json(to_json(cbf))
    for w in words[50:]:
        assert reloaded.contains(w)
    absent = sum(1 for w in words[:50] if not reloaded.contains(w))
    assert absent > 50 * 0.8


def test_count_min_heavy_hitters_stable_across_reload():
    cms = CountMinSketch.from_error(0.001, 0.01, seed=99)
    for i in range(1, 51):
        cms.add(f"tok-{i}", i * 3)
    before = [it for it, _ in cms.heavy_hitters(5)]
    reloaded = from_json(to_json(cms))
    after = [it for it, _ in reloaded.heavy_hitters(5)]
    assert before == after
    assert "tok-50" in after


def test_hll_cardinality_stable_across_reload():
    hll = HyperLogLog(precision=14, seed=5)
    hll.add_all(str(i) for i in range(50000))
    before = hll.cardinality()
    reloaded = from_json(to_json(hll))
    assert reloaded.cardinality() == before
    assert abs(before - 50000) / 50000 < 0.03


def test_minhash_jaccard_stable_across_reload():
    a = MinHash(num_perm=256, seed=3)
    b = MinHash(num_perm=256, seed=3)
    a.update_all(str(x) for x in range(0, 1000))
    b.update_all(str(x) for x in range(700, 1700))
    before = a.jaccard(b)
    ra = from_json(to_json(a))
    rb = from_json(to_json(b))
    assert ra.jaccard(rb) == before
    true_j = 300 / 1700
    assert abs(before - true_j) < 0.05
