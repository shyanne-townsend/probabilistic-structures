"""Generate cross-language fixtures consumed by the TypeScript test suite.

Run with::

    python python/gen_fixtures.py

It writes JSON-serialized structures plus a manifest of expected query answers
into the top-level ``fixtures/`` directory.  The TS side loads each structure,
re-runs the queries, and asserts it gets the same answers — proving the
serialization format is language-portable.
"""

from __future__ import annotations

import json
import os

from probstructs import (
    BloomFilter,
    CountingBloomFilter,
    CountMinSketch,
    HyperLogLog,
    MinHash,
)
from probstructs.serialization import to_json

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE_DIR = os.path.normpath(os.path.join(HERE, "..", "fixtures"))


def _write(name: str, text: str) -> None:
    path = os.path.join(FIXTURE_DIR, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"wrote {path}")


def gen_bloom():
    bf = BloomFilter.from_capacity(1000, 0.01, seed=42)
    members = [f"item-{i}" for i in range(500)]
    bf.add_all(members)
    non_members = [f"absent-{i}" for i in range(500)]
    _write("bloom.json", to_json(bf, indent=2))
    return {
        "file": "bloom.json",
        "members": members,
        "non_members_sample": non_members,
        # every member must report present (no false negatives)
        "all_members_present": True,
    }


def gen_counting_bloom():
    cbf = CountingBloomFilter.from_capacity(1000, 0.01, seed=7)
    members = [f"word-{i}" for i in range(300)]
    cbf.add_all(members)
    # remove a few so the TS side can verify deletions persisted
    removed = members[:50]
    for w in removed:
        cbf.remove(w)
    still_present = members[50:]
    _write("counting_bloom.json", to_json(cbf, indent=2))
    return {
        "file": "counting_bloom.json",
        "removed_absent": removed,
        "still_present": still_present,
    }


def gen_count_min():
    cms = CountMinSketch.from_error(0.001, 0.01, seed=99)
    # build a known frequency distribution
    freqs = {}
    for i in range(1, 51):
        token = f"tok-{i}"
        count = i * 3  # tok-1 -> 3, tok-50 -> 150
        cms.add(token, count)
        freqs[token] = count
    _write("count_min.json", to_json(cms, indent=2))
    top = cms.heavy_hitters(5)
    return {
        "file": "count_min.json",
        "exact_frequencies": freqs,
        "heavy_hitters_top5": [it for it, _ in top],
    }


def gen_hyperloglog():
    hll = HyperLogLog(precision=14, seed=5)
    n_distinct = 50000
    hll.add_all(str(i) for i in range(n_distinct))
    _write("hyperloglog.json", to_json(hll, indent=2))
    return {
        "file": "hyperloglog.json",
        "true_cardinality": n_distinct,
        # 14-bit precision => standard error ~0.81/sqrt(2^14) ~= 0.0065
        "tolerance_fraction": 0.03,
    }


def gen_minhash():
    a = MinHash(num_perm=256, seed=3)
    b = MinHash(num_perm=256, seed=3)
    set_a = set(range(0, 1000))
    set_b = set(range(700, 1700))  # overlap of 300 over union 1700
    for x in set_a:
        a.update(str(x))
    for x in set_b:
        b.update(str(x))
    inter = len(set_a & set_b)
    union = len(set_a | set_b)
    true_jaccard = inter / union
    _write("minhash_a.json", to_json(a, indent=2))
    _write("minhash_b.json", to_json(b, indent=2))
    return {
        "file_a": "minhash_a.json",
        "file_b": "minhash_b.json",
        "true_jaccard": true_jaccard,
        "tolerance": 0.05,
    }


def main():
    os.makedirs(FIXTURE_DIR, exist_ok=True)
    manifest = {
        "generated_by": "python/gen_fixtures.py",
        "bloom": gen_bloom(),
        "counting_bloom": gen_counting_bloom(),
        "count_min": gen_count_min(),
        "hyperloglog": gen_hyperloglog(),
        "minhash": gen_minhash(),
    }
    _write("manifest.json", json.dumps(manifest, indent=2, sort_keys=True))
    print("fixtures complete")


if __name__ == "__main__":
    main()
