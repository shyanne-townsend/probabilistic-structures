import pytest

from probstructs.hyperloglog import HyperLogLog, _alpha


def test_alpha_constants():
    assert _alpha(16) == 0.673
    assert _alpha(32) == 0.697
    assert _alpha(64) == 0.709
    assert abs(_alpha(16384) - 0.7213 / (1 + 1.079 / 16384)) < 1e-12


def test_small_cardinality_exact_ish():
    hll = HyperLogLog(precision=14, seed=1)
    for i in range(100):
        hll.add(f"item-{i}")
    est = hll.count()
    # linear counting should be very accurate for small sets
    assert abs(est - 100) / 100 < 0.05


def test_large_cardinality_within_tolerance():
    hll = HyperLogLog(precision=14, seed=2)
    n = 100000
    for i in range(n):
        hll.add(str(i))
    est = hll.count()
    rel_err = abs(est - n) / n
    # 14-bit precision -> standard error ~0.65%; allow 3% to be safe
    assert rel_err < 0.03, f"relative error {rel_err} too high"


def test_duplicates_dont_inflate():
    hll = HyperLogLog(precision=12, seed=3)
    for _ in range(10):
        for i in range(500):
            hll.add(str(i))
    est = hll.count()
    assert abs(est - 500) / 500 < 0.06


def test_empty_is_zero():
    hll = HyperLogLog(precision=10, seed=0)
    assert hll.cardinality() == 0


def test_merge():
    a = HyperLogLog(precision=12, seed=4)
    b = HyperLogLog(precision=12, seed=4)
    for i in range(0, 5000):
        a.add(str(i))
    for i in range(2500, 7500):
        b.add(str(i))
    a.merge(b)
    # union is 0..7500 -> 7500 distinct
    rel_err = abs(a.count() - 7500) / 7500
    assert rel_err < 0.04


def test_merge_mismatch_raises():
    a = HyperLogLog(precision=12, seed=1)
    b = HyperLogLog(precision=10, seed=1)
    with pytest.raises(ValueError):
        a.merge(b)


def test_serialization_round_trip():
    hll = HyperLogLog(precision=12, seed=5)
    for i in range(10000):
        hll.add(str(i))
    d = hll.to_dict()
    restored = HyperLogLog.from_dict(d)
    assert restored.precision == hll.precision
    assert restored.seed == hll.seed
    assert restored._registers == hll._registers
    assert restored.cardinality() == hll.cardinality()


def test_precision_validation():
    with pytest.raises(ValueError):
        HyperLogLog(precision=3)
    with pytest.raises(ValueError):
        HyperLogLog(precision=19)


def test_register_length():
    hll = HyperLogLog(precision=10)
    assert len(hll._registers) == 1024
