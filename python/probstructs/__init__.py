"""probstructs — probabilistic data structures from scratch.

Public API re-exports every structure plus the serialization helpers so callers
can ``from probstructs import BloomFilter, HyperLogLog, ...``.
"""

from __future__ import annotations

from .bloom import BloomFilter, optimal_k, optimal_m
from .count_min import CountMinSketch
from .counting_bloom import CountingBloomFilter
from .hashing import fnv1a64, hash64, k_indices, to_bytes
from .hyperloglog import HyperLogLog
from .minhash import MinHash
from .serialization import from_dict, from_json, load, save, to_json

__all__ = [
    "BloomFilter",
    "CountingBloomFilter",
    "CountMinSketch",
    "HyperLogLog",
    "MinHash",
    "optimal_m",
    "optimal_k",
    "fnv1a64",
    "hash64",
    "k_indices",
    "to_bytes",
    "to_json",
    "from_json",
    "from_dict",
    "save",
    "load",
]

__version__ = "1.0.0"
