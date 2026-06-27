import math

import pytest

from probstructs.bloom import BloomFilter, optimal_k, optimal_m


def test_optimal_sizing_formulas():
    m = optimal_m(1000, 0.01)
    # known approximation: ~9585 bits for 1000 items at 1%
    assert 9000 < m < 10000
    k = optimal_k(m, 1000)
    assert 6 <= k <= 8


def test_optimal_m_validation():
    with pytest.raises(ValueError):
        optimal_m(0, 0.01)
    with pytest.raises(ValueError):
        optimal_m(100, 0.0)
    with pytest.raises(ValueError):
        optimal_m(100, 1.0)


def test_no_false_negatives():
    bf = BloomFilter.from_capacity(1000, 0.01, seed=1)
    items = [f"item-{i}" for i in range(1000)]
    bf.add_all(items)
    for it in items:
        assert bf.contains(it), f"false negative for {it}"


def test_contains_dunder():
    bf = BloomFilter(128, 3)
    bf.add("x")
    assert "x" in bf


def test_false_positive_rate_within_bounds():
    # Build for 2000 items at 1% target, add 2000, measure FPP on 20000 absent.
    n = 2000
    bf = BloomFilter.from_capacity(n, 0.01, seed=7)
    for i in range(n):
        bf.add(f"present-{i}")
    false_positives = 0
    trials = 20000
    for i in range(trials):
        if bf.contains(f"absent-{i}"):
            false_positives += 1
    fpp = false_positives / trials
    # should be near 1%; allow generous upper bound to avoid flakiness
    assert fpp < 0.03, f"observed fpp {fpp} too high"


def test_estimated_fpp_matches_observed_order():
    n = 1000
    bf = BloomFilter.from_capacity(n, 0.01, seed=3)
    for i in range(n):
        bf.add(str(i))
    est = bf.estimated_fpp()
    assert 0.005 < est < 0.02


def test_bits_set_increases():
    bf = BloomFilter(1024, 4)
    assert bf.bits_set() == 0
    bf.add("a")
    assert bf.bits_set() > 0


def test_serialization_round_trip():
    bf = BloomFilter.from_capacity(500, 0.02, seed=9)
    items = [f"w{i}" for i in range(400)]
    bf.add_all(items)
    d = bf.to_dict()
    restored = BloomFilter.from_dict(d)
    assert restored.m == bf.m
    assert restored.k == bf.k
    assert restored.seed == bf.seed
    assert restored.n_added == bf.n_added
    for it in items:
        assert restored.contains(it)
    # bit arrays identical
    assert restored._bits == bf._bits


def test_from_dict_rejects_wrong_type():
    with pytest.raises(ValueError):
        BloomFilter.from_dict({"type": "hyperloglog"})


def test_from_dict_rejects_bad_length():
    bf = BloomFilter(128, 3)
    d = bf.to_dict()
    d["m"] = 999999
    with pytest.raises(ValueError):
        BloomFilter.from_dict(d)


def test_invalid_construction():
    with pytest.raises(ValueError):
        BloomFilter(0, 3)
    with pytest.raises(ValueError):
        BloomFilter(128, 0)
