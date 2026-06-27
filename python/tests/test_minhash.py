import pytest

from probstructs.minhash import MinHash


def _jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b)


def test_identical_sets_jaccard_one():
    a = MinHash(num_perm=128, seed=1)
    b = MinHash(num_perm=128, seed=1)
    items = [str(i) for i in range(200)]
    a.update_all(items)
    b.update_all(items)
    assert a.jaccard(b) == 1.0


def test_disjoint_sets_jaccard_low():
    a = MinHash(num_perm=256, seed=2)
    b = MinHash(num_perm=256, seed=2)
    a.update_all(str(i) for i in range(500))
    b.update_all(str(i) for i in range(1000, 1500))
    assert a.jaccard(b) < 0.05


def test_partial_overlap_within_tolerance():
    set_a = list(range(0, 1000))
    set_b = list(range(700, 1700))
    true_j = _jaccard(set_a, set_b)
    a = MinHash(num_perm=512, seed=3)
    b = MinHash(num_perm=512, seed=3)
    a.update_all(str(x) for x in set_a)
    b.update_all(str(x) for x in set_b)
    est = a.jaccard(b)
    assert abs(est - true_j) < 0.05, f"est {est} vs true {true_j}"


def test_merge_is_union():
    a = MinHash(num_perm=256, seed=4)
    b = MinHash(num_perm=256, seed=4)
    union = MinHash(num_perm=256, seed=4)
    set_a = [str(i) for i in range(300)]
    set_b = [str(i) for i in range(200, 600)]
    a.update_all(set_a)
    b.update_all(set_b)
    union.update_all(set_a)
    union.update_all(set_b)
    a.merge(b)
    # merged signature should equal the directly-built union signature
    assert a.signature == union.signature


def test_signature_length():
    mh = MinHash(num_perm=64)
    assert len(mh.signature) == 64


def test_mismatched_perm_raises():
    a = MinHash(num_perm=64, seed=1)
    b = MinHash(num_perm=128, seed=1)
    with pytest.raises(ValueError):
        a.jaccard(b)


def test_serialization_round_trip():
    a = MinHash(num_perm=256, seed=5)
    a.update_all(str(i) for i in range(400))
    d = a.to_dict()
    restored = MinHash.from_dict(d)
    assert restored.num_perm == a.num_perm
    assert restored.signature == a.signature


def test_serialized_jaccard_preserved():
    a = MinHash(num_perm=256, seed=6)
    b = MinHash(num_perm=256, seed=6)
    a.update_all(str(i) for i in range(0, 1000))
    b.update_all(str(i) for i in range(500, 1500))
    direct = a.jaccard(b)
    ra = MinHash.from_dict(a.to_dict())
    rb = MinHash.from_dict(b.to_dict())
    assert ra.jaccard(rb) == direct
