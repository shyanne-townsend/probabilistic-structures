"""End-to-end demo comparing each probabilistic structure to an exact baseline.

Run with ``python python/examples/demo.py``.  It builds each structure over a
synthetic stream, prints the estimate alongside the exact answer and the
observed error, and demonstrates the serialize/deserialize round-trip.  This is
documentation-as-code: it shows how the public API is meant to be used.
"""

from __future__ import annotations

import os
import sys

# allow running directly without installing the package
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from probstructs import (  # noqa: E402
    BloomFilter,
    CountingBloomFilter,
    CountMinSketch,
    HyperLogLog,
    MinHash,
)
from probstructs.serialization import from_json, to_json  # noqa: E402


def banner(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def demo_bloom() -> None:
    banner("Bloom filter — set membership")
    n = 5000
    bf = BloomFilter.from_capacity(n, 0.01, seed=1)
    members = [f"user-{i}" for i in range(n)]
    bf.add_all(members)
    print(f"sized m={bf.m} bits, k={bf.k} hashes for n={n} @ p=0.01")
    # no false negatives
    fn = sum(1 for it in members if not bf.contains(it))
    print(f"false negatives: {fn} (must be 0)")
    # false positive rate
    fp = sum(1 for i in range(20000) if bf.contains(f"ghost-{i}"))
    print(f"observed FPP: {fp / 20000:.4f} (target 0.01)")
    print(f"estimated FPP from fill: {bf.estimated_fpp():.4f}")


def demo_counting_bloom() -> None:
    banner("Counting Bloom filter — membership with deletion")
    cbf = CountingBloomFilter.from_capacity(2000, 0.01, seed=2)
    cbf.add_all(f"k-{i}" for i in range(1000))
    print(f"contains k-500 before remove: {cbf.contains('k-500')}")
    cbf.remove("k-500")
    print(f"contains k-500 after remove:  {cbf.contains('k-500')}")
    print(f"remove of unknown returns: {cbf.remove('never-seen')}")


def demo_count_min() -> None:
    banner("Count-Min Sketch — frequency + heavy hitters")
    cms = CountMinSketch.from_error(0.0005, 0.01, seed=3)
    print(f"sized width={cms.width}, depth={cms.depth}")
    # zipfian-ish stream
    for i in range(1, 101):
        cms.add(f"word-{i}", count=i * i)
    for word in ("word-100", "word-50", "word-1"):
        exact = {f"word-{i}": i * i for i in range(1, 101)}[word]
        est = cms.estimate(word)
        print(f"{word}: exact={exact:>6}  est={est:>6}  over={est - exact}")
    top = cms.heavy_hitters(3)
    print("top-3 heavy hitters:", [it for it, _ in top])


def demo_hyperloglog() -> None:
    banner("HyperLogLog — cardinality estimation")
    for n in (100, 1000, 10000, 100000):
        hll = HyperLogLog(precision=14, seed=4)
        hll.add_all(str(i) for i in range(n))
        est = hll.cardinality()
        err = abs(est - n) / n
        print(f"true={n:>7}  est={est:>7}  rel_err={err:.4%}")


def demo_minhash() -> None:
    banner("MinHash — Jaccard similarity")
    a = MinHash(num_perm=256, seed=5)
    b = MinHash(num_perm=256, seed=5)
    set_a = set(range(0, 1000))
    set_b = set(range(600, 1600))
    a.update_all(str(x) for x in set_a)
    b.update_all(str(x) for x in set_b)
    true_j = len(set_a & set_b) / len(set_a | set_b)
    print(f"true Jaccard={true_j:.4f}  estimate={a.jaccard(b):.4f}")


def demo_serialization() -> None:
    banner("Serialization round-trip")
    hll = HyperLogLog(precision=12, seed=6)
    hll.add_all(str(i) for i in range(20000))
    text = to_json(hll, indent=2)
    print(f"serialized {len(text)} bytes of JSON")
    restored = from_json(text)
    print(f"restored cardinality matches: "
          f"{restored.cardinality() == hll.cardinality()}")


def main() -> None:
    demo_bloom()
    demo_counting_bloom()
    demo_count_min()
    demo_hyperloglog()
    demo_minhash()
    demo_serialization()
    print("\nall demos complete")


if __name__ == "__main__":
    main()
