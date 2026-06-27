"""Count-Min Sketch — frequency estimation for a stream of items.

A Count-Min Sketch is a ``d x w`` grid of counters.  For each of ``d`` rows we
hash the item to a column in ``[0, w)`` (each row uses a different seed) and
increment that counter.  The frequency estimate is the *minimum* counter across
the ``d`` rows, which is an over-estimate that never under-counts.

Sizing for additive error ``epsilon`` (relative to total count ``N``) with
probability ``1 - delta``:

    w = ceil(e / epsilon)
    d = ceil(ln(1 / delta))

We also keep an optional top-k heavy-hitters tracker so the sketch can answer
"which items appeared most often" without a second pass.
"""

from __future__ import annotations

import base64
import heapq
import math
import struct
from typing import Dict, List, Tuple

from .hashing import hash64


class CountMinSketch:
    """Count-Min Sketch with optional heavy-hitter tracking."""

    VERSION = 1

    def __init__(self, width: int, depth: int, seed: int = 0) -> None:
        if width <= 0 or depth <= 0:
            raise ValueError("width and depth must be positive")
        self.width = int(width)
        self.depth = int(depth)
        self.seed = int(seed)
        self.total = 0
        # depth rows of width counters, flat row-major
        self._table = [0] * (self.width * self.depth)
        # per-row seeds derived deterministically from base seed
        self._row_seeds = [
            (self.seed + row * 0x9E3779B1) & 0xFFFFFFFF for row in range(self.depth)
        ]
        # heavy hitters: item -> estimated count (kept lazily, recomputed)
        self._tracked: Dict[object, int] = {}

    @classmethod
    def from_error(
        cls, epsilon: float, delta: float, seed: int = 0
    ) -> "CountMinSketch":
        """Size a sketch for additive error ``epsilon*N`` with prob ``1-delta``."""
        if not (0.0 < epsilon < 1.0):
            raise ValueError("epsilon must be in (0, 1)")
        if not (0.0 < delta < 1.0):
            raise ValueError("delta must be in (0, 1)")
        width = math.ceil(math.e / epsilon)
        depth = math.ceil(math.log(1.0 / delta))
        return cls(width, depth, seed=seed)

    # -- internal ------------------------------------------------------------

    def _columns(self, item: object) -> List[int]:
        return [
            hash64(item, self._row_seeds[row]) % self.width
            for row in range(self.depth)
        ]

    # -- core API ------------------------------------------------------------

    def add(self, item: object, count: int = 1) -> None:
        if count < 0:
            raise ValueError("count must be non-negative")
        for row, col in enumerate(self._columns(item)):
            self._table[row * self.width + col] += count
        self.total += count
        # maintain heavy hitter map with current estimate
        est = self.estimate(item)
        self._tracked[item] = est

    def add_all(self, items) -> None:
        for it in items:
            self.add(it)

    def estimate(self, item: object) -> int:
        cols = self._columns(item)
        return min(
            self._table[row * self.width + col]
            for row, col in enumerate(cols)
        )

    def __getitem__(self, item: object) -> int:
        return self.estimate(item)

    def heavy_hitters(self, k: int) -> List[Tuple[object, int]]:
        """Return up to ``k`` items with the highest estimated frequency.

        We track every distinct item we've seen and re-estimate from the table
        (so the counts reflect the final sketch state), then return the top
        ``k`` by estimate, ties broken by insertion-stable item ordering.
        """
        scored = [(self.estimate(it), it) for it in self._tracked]
        top = heapq.nlargest(k, scored, key=lambda t: t[0])
        return [(it, est) for est, it in top]

    def heavy_hitters_above(self, fraction: float) -> List[Tuple[object, int]]:
        """Return items whose estimate exceeds ``fraction * total``."""
        threshold = fraction * self.total
        out = [
            (it, self.estimate(it))
            for it in self._tracked
            if self.estimate(it) > threshold
        ]
        out.sort(key=lambda t: t[1], reverse=True)
        return out

    # -- serialization -------------------------------------------------------

    def _pack_table(self) -> bytes:
        """Pack the counter table as little-endian uint32 values."""
        return struct.pack("<%dI" % len(self._table), *self._table)

    def to_dict(self, include_tracked: bool = True) -> Dict[str, object]:
        d: Dict[str, object] = {
            "type": "count_min",
            "version": self.VERSION,
            "width": self.width,
            "depth": self.depth,
            "seed": self.seed,
            "total": self.total,
            "table": base64.b64encode(self._pack_table()).decode("ascii"),
        }
        if include_tracked:
            # only string-keyable items are exported; others are dropped
            tracked = {}
            for it in self._tracked:
                if isinstance(it, str):
                    tracked[it] = self.estimate(it)
            d["tracked"] = tracked
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, object]) -> "CountMinSketch":
        if d.get("type") != "count_min":
            raise ValueError(f"not a count_min dict: {d.get('type')!r}")
        obj = cls(int(d["width"]), int(d["depth"]), seed=int(d["seed"]))
        obj.total = int(d["total"])
        raw = base64.b64decode(str(d["table"]))
        n = obj.width * obj.depth
        obj._table = list(struct.unpack("<%dI" % n, raw))
        tracked = d.get("tracked") or {}
        obj._tracked = {k: int(v) for k, v in tracked.items()}
        return obj
