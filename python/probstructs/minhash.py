"""MinHash — Jaccard similarity estimation between sets.

A MinHash signature is a vector of ``num_perm`` minimum hash values, one per
hash permutation.  The fraction of positions where two signatures agree is an
unbiased estimator of the Jaccard similarity ``|A ∩ B| / |A ∪ B|`` of the
original sets.

We implement the permutations as a family of universal hash functions over a
Mersenne prime ``(a*x + b) mod p mod 2^32``, seeded deterministically so the
same coefficients are produced in any language.
"""

from __future__ import annotations

import base64
import struct
from typing import Dict, List

from .hashing import hash64

# Mersenne prime 2^61 - 1, comfortably larger than our 32-bit hash domain.
MERSENNE_PRIME = (1 << 61) - 1
MAX32 = (1 << 32) - 1


class MinHash:
    """MinHash signature for Jaccard similarity estimation."""

    VERSION = 1

    def __init__(self, num_perm: int = 128, seed: int = 0) -> None:
        if num_perm <= 0:
            raise ValueError("num_perm must be positive")
        self.num_perm = int(num_perm)
        self.seed = int(seed)
        self._a, self._b = self._build_permutations()
        self._sig = [MAX32] * self.num_perm

    def _build_permutations(self):
        """Derive ``num_perm`` (a, b) coefficient pairs deterministically."""
        a: List[int] = []
        b: List[int] = []
        for i in range(self.num_perm):
            # use the shared hash to derive coefficients from the seed + index
            ai = hash64(("a", i), self.seed) % (MERSENNE_PRIME - 1) + 1  # a != 0
            bi = hash64(("b", i), self.seed) % MERSENNE_PRIME
            a.append(ai)
            b.append(bi)
        return a, b

    # -- core API ------------------------------------------------------------

    def update(self, item: object) -> None:
        """Add one element to the set this signature represents."""
        x = hash64(item, self.seed) & MAX32
        for i in range(self.num_perm):
            hv = ((self._a[i] * x + self._b[i]) % MERSENNE_PRIME) & MAX32
            if hv < self._sig[i]:
                self._sig[i] = hv

    def update_all(self, items) -> None:
        for it in items:
            self.update(it)

    def jaccard(self, other: "MinHash") -> float:
        """Estimate Jaccard similarity with another signature."""
        if other.num_perm != self.num_perm or other.seed != self.seed:
            raise ValueError("signatures must share num_perm and seed")
        matches = sum(
            1 for i in range(self.num_perm) if self._sig[i] == other._sig[i]
        )
        return matches / self.num_perm

    def merge(self, other: "MinHash") -> None:
        """Merge another signature (union of underlying sets) in place."""
        if other.num_perm != self.num_perm or other.seed != self.seed:
            raise ValueError("signatures must share num_perm and seed")
        for i in range(self.num_perm):
            if other._sig[i] < self._sig[i]:
                self._sig[i] = other._sig[i]

    @property
    def signature(self) -> List[int]:
        return list(self._sig)

    # -- serialization -------------------------------------------------------

    def to_dict(self) -> Dict[str, object]:
        packed = struct.pack("<%dI" % self.num_perm, *self._sig)
        return {
            "type": "minhash",
            "version": self.VERSION,
            "num_perm": self.num_perm,
            "seed": self.seed,
            "signature": base64.b64encode(packed).decode("ascii"),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, object]) -> "MinHash":
        if d.get("type") != "minhash":
            raise ValueError(f"not a minhash dict: {d.get('type')!r}")
        obj = cls(int(d["num_perm"]), seed=int(d["seed"]))
        raw = base64.b64decode(str(d["signature"]))
        obj._sig = list(struct.unpack("<%dI" % obj.num_perm, raw))
        return obj
