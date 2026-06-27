"""Classic Bloom filter with optimal-parameter sizing.

A Bloom filter is a space-efficient probabilistic set: ``add`` and ``contains``
with no false negatives but a tunable false-positive rate.  Given an expected
number of items ``n`` and a target false-positive probability ``p`` we size the
bit array ``m`` and number of hash functions ``k`` optimally:

    m = ceil(-(n * ln p) / (ln 2)^2)
    k = round((m / n) * ln 2)

The bit array is stored as a Python ``bytearray`` and serialized to JSON as a
base64 string so it round-trips cleanly across languages.
"""

from __future__ import annotations

import base64
import math
from typing import Dict, List

from .hashing import k_indices

LN2 = math.log(2)


def optimal_m(n: int, p: float) -> int:
    """Optimal number of bits for ``n`` items at false-positive rate ``p``."""
    if n <= 0:
        raise ValueError("n must be positive")
    if not (0.0 < p < 1.0):
        raise ValueError("p must be in (0, 1)")
    m = math.ceil(-(n * math.log(p)) / (LN2 * LN2))
    return max(1, int(m))


def optimal_k(m: int, n: int) -> int:
    """Optimal number of hash functions given ``m`` bits and ``n`` items."""
    if n <= 0:
        raise ValueError("n must be positive")
    k = round((m / n) * LN2)
    return max(1, int(k))


class BloomFilter:
    """A standard Bloom filter."""

    VERSION = 1

    def __init__(self, m: int, k: int, seed: int = 0) -> None:
        if m <= 0:
            raise ValueError("m must be positive")
        if k <= 0:
            raise ValueError("k must be positive")
        self.m = int(m)
        self.k = int(k)
        self.seed = int(seed)
        self.n_added = 0
        # ceil(m / 8) bytes of backing storage
        self._bits = bytearray((self.m + 7) // 8)

    # -- construction helpers ------------------------------------------------

    @classmethod
    def from_capacity(cls, n: int, p: float, seed: int = 0) -> "BloomFilter":
        """Build a filter sized for ``n`` items at false-positive rate ``p``."""
        m = optimal_m(n, p)
        k = optimal_k(m, n)
        return cls(m, k, seed=seed)

    # -- bit helpers ---------------------------------------------------------

    def _set_bit(self, idx: int) -> None:
        self._bits[idx >> 3] |= 1 << (idx & 7)

    def _get_bit(self, idx: int) -> bool:
        return bool(self._bits[idx >> 3] & (1 << (idx & 7)))

    # -- core API ------------------------------------------------------------

    def add(self, item: object) -> None:
        for idx in k_indices(item, self.k, self.m, self.seed):
            self._set_bit(idx)
        self.n_added += 1

    def add_all(self, items) -> None:
        for it in items:
            self.add(it)

    def contains(self, item: object) -> bool:
        return all(
            self._get_bit(idx)
            for idx in k_indices(item, self.k, self.m, self.seed)
        )

    def __contains__(self, item: object) -> bool:
        return self.contains(item)

    # -- diagnostics ---------------------------------------------------------

    def bits_set(self) -> int:
        """Number of 1-bits currently set (popcount)."""
        return sum(bin(b).count("1") for b in self._bits)

    def estimated_fpp(self) -> float:
        """Estimate current false-positive probability from fill ratio.

        Uses ``(1 - e^{-k n / m})^k`` with ``n = n_added``.
        """
        if self.n_added == 0:
            return 0.0
        return (1.0 - math.exp(-self.k * self.n_added / self.m)) ** self.k

    # -- serialization -------------------------------------------------------

    def to_dict(self) -> Dict[str, object]:
        return {
            "type": "bloom",
            "version": self.VERSION,
            "m": self.m,
            "k": self.k,
            "seed": self.seed,
            "n_added": self.n_added,
            "bits": base64.b64encode(bytes(self._bits)).decode("ascii"),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, object]) -> "BloomFilter":
        if d.get("type") != "bloom":
            raise ValueError(f"not a bloom filter dict: {d.get('type')!r}")
        obj = cls(int(d["m"]), int(d["k"]), seed=int(d["seed"]))
        obj.n_added = int(d["n_added"])
        raw = base64.b64decode(str(d["bits"]))
        expected = (obj.m + 7) // 8
        if len(raw) != expected:
            raise ValueError(
                f"bit array length mismatch: got {len(raw)}, expected {expected}"
            )
        obj._bits = bytearray(raw)
        return obj
