import pytest

from probstructs.hashing import (
    double_hash,
    fnv1a64,
    hash64,
    k_indices,
    to_bytes,
)

MASK64 = (1 << 64) - 1


def test_fnv1a64_known_vectors():
    # FNV-1a 64-bit of empty string is the offset basis.
    assert fnv1a64(b"") == 0xCBF29CE484222325
    # Known FNV-1a 64 of "a"
    assert fnv1a64(b"a") == 0xAF63DC4C8601EC8C
    # "foobar"
    assert fnv1a64(b"foobar") == 0x85944171F73967E8


def test_fnv1a64_stays_in_64_bits():
    for s in (b"", b"x", b"a longer string with stuff", bytes(range(256))):
        h = fnv1a64(s, seed=12345)
        assert 0 <= h <= MASK64


def test_seed_changes_hash():
    assert fnv1a64(b"hello", 0) != fnv1a64(b"hello", 1)


def test_to_bytes_canonicalisation():
    assert to_bytes("abc") == b"abc"
    assert to_bytes(b"abc") == b"abc"
    assert to_bytes(bytearray(b"abc")) == b"abc"
    assert to_bytes(42) == b"i:42"
    assert to_bytes(True) == b"b:1"
    assert to_bytes(False) == b"b:0"


def test_int_and_str_disjoint():
    # int 42 and string "42" must not collide in canonical form
    assert to_bytes(42) != to_bytes("42")


def test_double_hash_h2_odd():
    for item in (b"a", b"bb", b"ccc"):
        _, h2 = double_hash(item)
        assert h2 & 1 == 1


def test_k_indices_in_range_and_count():
    idxs = k_indices("hello", k=7, m=1000, seed=3)
    assert len(idxs) == 7
    assert all(0 <= i < 1000 for i in idxs)


def test_k_indices_deterministic():
    a = k_indices("repeatme", 5, 4096, seed=11)
    b = k_indices("repeatme", 5, 4096, seed=11)
    assert a == b


def test_hash64_matches_fnv():
    assert hash64("foobar", 0) == fnv1a64(b"foobar", 0)


def test_tuple_hashing_via_str():
    # tuples are hashed via their str() form deterministically
    assert hash64(("a", 1)) == hash64(("a", 1))
