"""Deterministic, seeded hashing primitives shared by every structure.

The whole point of this library is that a structure built in Python can be
re-loaded in TypeScript (or any other language) and produce *bit-identical*
answers.  That only works if both sides compute exactly the same hash values,
so the hashing here is defined precisely and implemented without relying on any
language-specific hash (``hash()`` in Python is salted and useless for this).

We use a 64-bit FNV-1a hash as the base primitive.  FNV-1a is trivial to
re-implement in any language, has no lookup tables, and mixes well enough for
sketching once combined with a seed.  Wider digests (for MinHash / HyperLogLog)
are produced by chaining FNV-1a over the input prefixed with a per-stream seed.

All arithmetic is done modulo ``2**64`` explicitly so the behaviour matches a
language using unsigned 64-bit integers / BigInt.
"""

from __future__ import annotations

from typing import List

MASK64 = (1 << 64) - 1
FNV64_OFFSET = 0xCBF29CE484222325
FNV64_PRIME = 0x100000001B3


def to_bytes(item: object) -> bytes:
    """Canonicalise an arbitrary item into bytes for hashing.

    The serialization format is language agnostic, so the canonicalisation
    rules are fixed and documented:

    * ``bytes`` / ``bytearray`` are used verbatim.
    * ``str`` is encoded as UTF-8.
    * ``int`` is encoded as its decimal ASCII string (so ``42`` hashes the same
      as the string ``"42"`` would *not*; ints get a ``i:`` prefix to keep the
      namespaces disjoint).
    * everything else falls back to ``str(item)`` UTF-8 encoded.
    """
    if isinstance(item, (bytes, bytearray)):
        return bytes(item)
    if isinstance(item, str):
        return item.encode("utf-8")
    if isinstance(item, bool):
        # bool is a subclass of int; handle before int for clarity
        return (b"b:1" if item else b"b:0")
    if isinstance(item, int):
        return ("i:" + str(item)).encode("utf-8")
    return str(item).encode("utf-8")


def fnv1a64(data: bytes, seed: int = 0) -> int:
    """64-bit FNV-1a hash with an integer seed mixed into the basis.

    The seed is XORed into the offset basis before the main loop.  This gives a
    cheap family of independent-ish hash functions ``h_seed`` which is exactly
    what Bloom filters and friends need.
    """
    h = (FNV64_OFFSET ^ (seed & MASK64)) & MASK64
    for byte in data:
        h ^= byte
        h = (h * FNV64_PRIME) & MASK64
    return h


def mix64(x: int) -> int:
    """SplitMix64 finalizer — strong avalanche over all 64 output bits.

    FNV-1a alone has weak diffusion in its high bits for short inputs, which
    breaks structures (like HyperLogLog) that slice the *top* bits.  Running the
    digest through this finalizer guarantees every output bit depends on every
    input bit.  It is a fixed, table-free bijection, trivial to re-implement in
    any language with 64-bit/BigInt arithmetic.
    """
    x &= MASK64
    x ^= x >> 30
    x = (x * 0xBF58476D1CE4E5B9) & MASK64
    x ^= x >> 27
    x = (x * 0x94D049BB133111EB) & MASK64
    x ^= x >> 31
    return x & MASK64


def hash64_mixed(item: object, seed: int = 0) -> int:
    """Well-mixed 64-bit digest: ``mix64(fnv1a64(item, seed))``.

    Use this whenever bit *position* within the digest matters (HyperLogLog
    register selection / leading-zero rank).
    """
    return mix64(fnv1a64(to_bytes(item), seed))


def double_hash(data: bytes, seed: int = 0) -> tuple[int, int]:
    """Return two independent 32-bit-ish halves from a single 64-bit hash.

    Kirsch-Mitzenmacher: ``h_i = h1 + i*h2`` lets us synthesise ``k`` hash
    functions from just two base hashes without measurable loss of accuracy.
    We derive ``h1`` and ``h2`` from one 64-bit digest (upper/lower 32 bits)
    plus a second digest with a tweaked seed to decorrelate them.
    """
    a = fnv1a64(data, seed)
    b = fnv1a64(data, seed ^ 0x9E3779B97F4A7C15)
    h1 = a & 0xFFFFFFFF
    h2 = (b >> 32) & 0xFFFFFFFF
    # h2 must be odd & non-zero for good coverage over the index space
    h2 |= 1
    return h1, h2


def k_indices(item: object, k: int, m: int, seed: int = 0) -> List[int]:
    """Compute ``k`` distinct bucket indices in ``[0, m)`` for ``item``.

    Uses the Kirsch-Mitzenmacher double-hashing scheme so the result is
    reproducible across languages.  ``m`` is the number of buckets.
    """
    data = to_bytes(item)
    h1, h2 = double_hash(data, seed)
    out: List[int] = []
    for i in range(k):
        idx = (h1 + i * h2) % m
        out.append(idx)
    return out


def hash64(item: object, seed: int = 0) -> int:
    """Single 64-bit digest for an item under a given seed."""
    return fnv1a64(to_bytes(item), seed)
