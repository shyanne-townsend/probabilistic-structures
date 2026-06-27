"""HyperLogLog — cardinality (distinct count) estimation in tiny space.

HyperLogLog estimates the number of *distinct* items in a stream using
``m = 2^p`` small registers.  For each item we hash it to 64 bits, use the top
``p`` bits to pick a register, and store the position of the leftmost 1-bit in
the remaining bits.  The harmonic mean of ``2^register`` across all registers,
scaled by a bias constant ``alpha_m``, estimates the cardinality.

We implement the standard small/large range bias corrections from the original
Flajolet et al. paper:

* small range (E <= 2.5m and there are empty registers): linear counting.
* large range (E > 2^32 / 30): correction for 32-bit hash collisions — not
  needed here since we use 64-bit hashes, but the linear-counting small-range
  correction is the one that materially improves accuracy and is included.
"""

from __future__ import annotations

import base64
import math
from typing import Dict

from .hashing import hash64_mixed


def _alpha(m: int) -> float:
    """Bias-correction constant for ``m`` registers."""
    if m == 16:
        return 0.673
    if m == 32:
        return 0.697
    if m == 64:
        return 0.709
    return 0.7213 / (1.0 + 1.079 / m)


class HyperLogLog:
    """HyperLogLog cardinality estimator."""

    VERSION = 1

    def __init__(self, precision: int = 14, seed: int = 0) -> None:
        if not (4 <= precision <= 18):
            raise ValueError("precision must be in [4, 18]")
        self.precision = int(precision)
        self.seed = int(seed)
        self.m = 1 << self.precision
        self.alpha = _alpha(self.m)
        self._registers = bytearray(self.m)

    # -- core API ------------------------------------------------------------

    def _register_and_rank(self, item: object):
        h = hash64_mixed(item, self.seed)
        # top `precision` bits select the register
        idx = h >> (64 - self.precision)
        # remaining bits used to count leading zeros (+1)
        w = (h << self.precision) & ((1 << 64) - 1)
        # rank = position of leftmost 1-bit in the 64-bit window, 1-based,
        # over the (64 - precision) meaningful bits.
        rank = self._leading_zeros_rank(w)
        return idx, rank

    def _leading_zeros_rank(self, w: int) -> int:
        max_bits = 64 - self.precision
        # count leading zeros in the top `max_bits` of the 64-bit value w
        if w == 0:
            return max_bits + 1
        # number of leading zero bits in full 64-bit word
        lz = 64 - w.bit_length()
        # but only the top max_bits are meaningful; clamp
        return min(lz, max_bits) + 1

    def add(self, item: object) -> None:
        idx, rank = self._register_and_rank(item)
        if rank > self._registers[idx]:
            self._registers[idx] = rank

    def add_all(self, items) -> None:
        for it in items:
            self.add(it)

    def _raw_estimate(self) -> float:
        s = 0.0
        for r in self._registers:
            s += 2.0 ** (-r)
        return self.alpha * self.m * self.m / s

    def count(self) -> float:
        """Estimate the number of distinct items added."""
        e = self._raw_estimate()
        # small-range correction: linear counting if there are empty registers
        if e <= 2.5 * self.m:
            zeros = self._registers.count(0)
            if zeros != 0:
                return self.m * math.log(self.m / zeros)
        return e

    def cardinality(self) -> int:
        return int(round(self.count()))

    def merge(self, other: "HyperLogLog") -> None:
        """Merge another HLL (same precision/seed) into this one in place."""
        if other.precision != self.precision or other.seed != self.seed:
            raise ValueError("cannot merge HLLs with different precision/seed")
        for i in range(self.m):
            if other._registers[i] > self._registers[i]:
                self._registers[i] = other._registers[i]

    # -- serialization -------------------------------------------------------

    def to_dict(self) -> Dict[str, object]:
        return {
            "type": "hyperloglog",
            "version": self.VERSION,
            "precision": self.precision,
            "seed": self.seed,
            "registers": base64.b64encode(bytes(self._registers)).decode("ascii"),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, object]) -> "HyperLogLog":
        if d.get("type") != "hyperloglog":
            raise ValueError(f"not a hyperloglog dict: {d.get('type')!r}")
        obj = cls(int(d["precision"]), seed=int(d["seed"]))
        raw = base64.b64decode(str(d["registers"]))
        if len(raw) != obj.m:
            raise ValueError(
                f"register length mismatch: got {len(raw)}, expected {obj.m}"
            )
        obj._registers = bytearray(raw)
        return obj
