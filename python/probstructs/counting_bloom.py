"""Counting Bloom filter — supports deletion at the cost of more space.

Instead of single bits, each bucket is a small counter (default 8-bit, with
saturation).  ``add`` increments the ``k`` counters, ``remove`` decrements them,
and ``contains`` checks that all ``k`` counters are non-zero.  Because counters
can saturate, ``remove`` after saturation can in principle cause false
negatives; we document that and clamp at the maximum.
"""

from __future__ import annotations

import base64
import math
from typing import Dict

from .bloom import optimal_k, optimal_m
from .hashing import k_indices


class CountingBloomFilter:
    """Bloom filter with per-bucket counters supporting deletion."""

    VERSION = 1

    def __init__(self, m: int, k: int, seed: int = 0, counter_bits: int = 8) -> None:
        if m <= 0:
            raise ValueError("m must be positive")
        if k <= 0:
            raise ValueError("k must be positive")
        if counter_bits not in (4, 8, 16):
            raise ValueError("counter_bits must be one of 4, 8, 16")
        self.m = int(m)
        self.k = int(k)
        self.seed = int(seed)
        self.counter_bits = int(counter_bits)
        self.max_count = (1 << counter_bits) - 1
        self.n_added = 0
        # store counters as a flat list of ints; serialization packs them
        self._counts = [0] * self.m

    @classmethod
    def from_capacity(
        cls, n: int, p: float, seed: int = 0, counter_bits: int = 8
    ) -> "CountingBloomFilter":
        m = optimal_m(n, p)
        k = optimal_k(m, n)
        return cls(m, k, seed=seed, counter_bits=counter_bits)

    # -- core API ------------------------------------------------------------

    def add(self, item: object) -> None:
        for idx in k_indices(item, self.k, self.m, self.seed):
            if self._counts[idx] < self.max_count:
                self._counts[idx] += 1
        self.n_added += 1

    def add_all(self, items) -> None:
        for it in items:
            self.add(it)

    def remove(self, item: object) -> bool:
        """Remove an item.  Returns ``False`` if it was definitely not present.

        If any counter is zero we know the item was never added (no false
        negative possible), so we return ``False`` and change nothing.
        """
        idxs = k_indices(item, self.k, self.m, self.seed)
        if any(self._counts[i] == 0 for i in idxs):
            return False
        for i in idxs:
            # do not decrement saturated counters (information was lost)
            if self._counts[i] < self.max_count:
                self._counts[i] -= 1
        self.n_added = max(0, self.n_added - 1)
        return True

    def contains(self, item: object) -> bool:
        return all(
            self._counts[idx] > 0
            for idx in k_indices(item, self.k, self.m, self.seed)
        )

    def count_of_buckets(self, item: object):
        """Return the counter values for an item's buckets (diagnostic)."""
        return [self._counts[i] for i in k_indices(item, self.k, self.m, self.seed)]

    def __contains__(self, item: object) -> bool:
        return self.contains(item)

    def estimated_fpp(self) -> float:
        if self.n_added == 0:
            return 0.0
        return (1.0 - math.exp(-self.k * self.n_added / self.m)) ** self.k

    # -- serialization -------------------------------------------------------

    def _pack(self) -> bytes:
        """Pack counters into bytes using ``counter_bits`` per counter."""
        if self.counter_bits == 8:
            return bytes(c & 0xFF for c in self._counts)
        if self.counter_bits == 16:
            out = bytearray()
            for c in self._counts:
                out.append(c & 0xFF)
                out.append((c >> 8) & 0xFF)
            return bytes(out)
        # 4-bit: two counters per byte, low nibble first
        out = bytearray((self.m + 1) // 2)
        for i, c in enumerate(self._counts):
            if i & 1:
                out[i >> 1] |= (c & 0xF) << 4
            else:
                out[i >> 1] |= c & 0xF
        return bytes(out)

    @staticmethod
    def _unpack(raw: bytes, m: int, counter_bits: int):
        if counter_bits == 8:
            return list(raw[:m])
        if counter_bits == 16:
            return [raw[2 * i] | (raw[2 * i + 1] << 8) for i in range(m)]
        counts = []
        for i in range(m):
            byte = raw[i >> 1]
            counts.append((byte >> 4) & 0xF if (i & 1) else byte & 0xF)
        return counts

    def to_dict(self) -> Dict[str, object]:
        return {
            "type": "counting_bloom",
            "version": self.VERSION,
            "m": self.m,
            "k": self.k,
            "seed": self.seed,
            "counter_bits": self.counter_bits,
            "n_added": self.n_added,
            "counts": base64.b64encode(self._pack()).decode("ascii"),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, object]) -> "CountingBloomFilter":
        if d.get("type") != "counting_bloom":
            raise ValueError(f"not a counting_bloom dict: {d.get('type')!r}")
        obj = cls(
            int(d["m"]),
            int(d["k"]),
            seed=int(d["seed"]),
            counter_bits=int(d["counter_bits"]),
        )
        obj.n_added = int(d["n_added"])
        raw = base64.b64decode(str(d["counts"]))
        obj._counts = cls._unpack(raw, obj.m, obj.counter_bits)
        return obj
