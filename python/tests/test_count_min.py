import pytest

from probstructs.count_min import CountMinSketch


def test_estimate_never_underestimates():
    cms = CountMinSketch.from_error(0.001, 0.01, seed=1)
    exact = {}
    for i in range(100):
        tok = f"t{i}"
        c = (i % 7) + 1
        cms.add(tok, c)
        exact[tok] = exact.get(tok, 0) + c
    for tok, c in exact.items():
        assert cms.estimate(tok) >= c


def test_estimate_within_error_bound():
    eps, delta = 0.001, 0.01
    cms = CountMinSketch.from_error(eps, delta, seed=2)
    exact = {}
    # heavy stream
    for i in range(1, 201):
        tok = f"tok-{i}"
        cms.add(tok, i)
        exact[tok] = i
    total = cms.total
    # additive error should be <= eps * total with high probability
    over_count = 0
    for tok, c in exact.items():
        est = cms.estimate(tok)
        if est - c > eps * total:
            over_count += 1
    # allow a tiny fraction over the bound (delta failure prob)
    assert over_count <= 2


def test_heavy_hitters_returns_top():
    cms = CountMinSketch.from_error(0.001, 0.01, seed=3)
    for i in range(1, 51):
        cms.add(f"item-{i}", i)
    top = cms.heavy_hitters(5)
    names = [it for it, _ in top]
    # the 5 largest should be item-50..item-46
    for expected in ["item-50", "item-49", "item-48", "item-47", "item-46"]:
        assert expected in names


def test_heavy_hitters_above_fraction():
    cms = CountMinSketch.from_error(0.001, 0.01, seed=4)
    cms.add("dominant", 900)
    for i in range(10):
        cms.add(f"small-{i}", 10)
    hh = cms.heavy_hitters_above(0.5)
    assert len(hh) == 1
    assert hh[0][0] == "dominant"


def test_getitem():
    cms = CountMinSketch.from_error(0.01, 0.05, seed=5)
    cms.add("z", 4)
    assert cms["z"] >= 4


def test_serialization_round_trip():
    cms = CountMinSketch.from_error(0.005, 0.02, seed=6)
    for i in range(50):
        cms.add(f"w{i}", i + 1)
    d = cms.to_dict()
    restored = CountMinSketch.from_dict(d)
    assert restored.width == cms.width
    assert restored.depth == cms.depth
    assert restored.total == cms.total
    assert restored._table == cms._table
    for i in range(50):
        assert restored.estimate(f"w{i}") == cms.estimate(f"w{i}")


def test_serialization_preserves_tracked():
    cms = CountMinSketch.from_error(0.005, 0.02, seed=7)
    cms.add("alpha", 5)
    cms.add("beta", 3)
    restored = CountMinSketch.from_dict(cms.to_dict())
    names = [it for it, _ in restored.heavy_hitters(2)]
    assert "alpha" in names and "beta" in names


def test_negative_count_rejected():
    cms = CountMinSketch(10, 3)
    with pytest.raises(ValueError):
        cms.add("x", -1)


def test_from_error_validation():
    with pytest.raises(ValueError):
        CountMinSketch.from_error(0.0, 0.1)
    with pytest.raises(ValueError):
        CountMinSketch.from_error(0.1, 1.0)
