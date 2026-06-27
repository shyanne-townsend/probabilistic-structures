import json
import os
import tempfile

import pytest

from probstructs import (
    BloomFilter,
    CountingBloomFilter,
    CountMinSketch,
    HyperLogLog,
    MinHash,
)
from probstructs.serialization import from_dict, from_json, load, save, to_json


def _sample_structures():
    bf = BloomFilter.from_capacity(100, 0.01, seed=1)
    bf.add_all(["a", "b", "c"])

    cbf = CountingBloomFilter.from_capacity(100, 0.01, seed=2)
    cbf.add_all(["x", "y"])

    cms = CountMinSketch.from_error(0.01, 0.05, seed=3)
    cms.add("z", 5)

    hll = HyperLogLog(precision=8, seed=4)
    hll.add_all(["1", "2", "3"])

    mh = MinHash(num_perm=64, seed=5)
    mh.update_all(["p", "q"])
    return [bf, cbf, cms, hll, mh]


@pytest.mark.parametrize("obj", _sample_structures())
def test_dispatch_round_trip(obj):
    restored = from_json(to_json(obj))
    assert type(restored) is type(obj)
    assert restored.to_dict() == obj.to_dict()


def test_from_dict_unknown_type():
    with pytest.raises(ValueError):
        from_dict({"type": "nope"})


def test_save_load_file():
    hll = HyperLogLog(precision=10, seed=1)
    hll.add_all(str(i) for i in range(1000))
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "hll.json")
        save(hll, path)
        restored = load(path)
        assert restored.cardinality() == hll.cardinality()


def test_json_is_sorted_and_valid():
    bf = BloomFilter.from_capacity(50, 0.05, seed=0)
    bf.add("k")
    text = to_json(bf, indent=2)
    parsed = json.loads(text)
    assert parsed["type"] == "bloom"
    # keys must be sorted for stable cross-language diffs
    keys = list(parsed.keys())
    assert keys == sorted(keys)
