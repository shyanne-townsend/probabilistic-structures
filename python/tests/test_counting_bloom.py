import pytest

from probstructs.counting_bloom import CountingBloomFilter


def test_add_and_contains():
    cbf = CountingBloomFilter.from_capacity(500, 0.01, seed=1)
    cbf.add("apple")
    assert cbf.contains("apple")
    assert not cbf.contains("definitely-not-there-zzz")


def test_no_false_negatives():
    cbf = CountingBloomFilter.from_capacity(1000, 0.01, seed=2)
    items = [f"k{i}" for i in range(800)]
    cbf.add_all(items)
    for it in items:
        assert cbf.contains(it)


def test_remove_makes_absent():
    cbf = CountingBloomFilter.from_capacity(1000, 0.001, seed=3)
    cbf.add("gone")
    assert cbf.contains("gone")
    assert cbf.remove("gone") is True
    assert not cbf.contains("gone")


def test_remove_unknown_returns_false():
    cbf = CountingBloomFilter.from_capacity(1000, 0.001, seed=3)
    assert cbf.remove("never-added") is False


def test_duplicate_add_then_remove_once_still_present():
    cbf = CountingBloomFilter.from_capacity(1000, 0.001, seed=4)
    cbf.add("dup")
    cbf.add("dup")
    assert cbf.remove("dup") is True
    # still present because it was added twice
    assert cbf.contains("dup")


def test_counter_values():
    cbf = CountingBloomFilter.from_capacity(1000, 0.001, seed=5)
    cbf.add("x")
    cbf.add("x")
    vals = cbf.count_of_buckets("x")
    assert all(v >= 2 for v in vals)


def test_n_added_tracking():
    cbf = CountingBloomFilter.from_capacity(1000, 0.01, seed=6)
    cbf.add("a")
    cbf.add("b")
    assert cbf.n_added == 2
    cbf.remove("a")
    assert cbf.n_added == 1


@pytest.mark.parametrize("bits", [4, 8, 16])
def test_serialization_round_trip_all_widths(bits):
    cbf = CountingBloomFilter.from_capacity(300, 0.01, seed=7, counter_bits=bits)
    items = [f"t{i}" for i in range(200)]
    cbf.add_all(items)
    d = cbf.to_dict()
    restored = CountingBloomFilter.from_dict(d)
    assert restored.counter_bits == bits
    assert restored._counts == cbf._counts
    for it in items:
        assert restored.contains(it)


def test_invalid_counter_bits():
    with pytest.raises(ValueError):
        CountingBloomFilter(128, 3, counter_bits=7)


def test_4bit_saturation():
    cbf = CountingBloomFilter(64, 2, seed=1, counter_bits=4)
    for _ in range(100):
        cbf.add("sat")
    vals = cbf.count_of_buckets("sat")
    assert all(v == 15 for v in vals)  # saturated at 2^4 - 1
