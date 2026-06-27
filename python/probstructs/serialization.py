"""Unified JSON serialization helpers for every structure.

Each structure exposes ``to_dict`` / ``from_dict``.  This module wraps those in
file-level helpers and a dispatch table so a caller can save/load any structure
without knowing its concrete type — the ``type`` discriminator in the dict
selects the right class.
"""

from __future__ import annotations

import json
from typing import Dict, Type

from .bloom import BloomFilter
from .count_min import CountMinSketch
from .counting_bloom import CountingBloomFilter
from .hyperloglog import HyperLogLog
from .minhash import MinHash

# discriminator -> class
_REGISTRY: Dict[str, Type] = {
    "bloom": BloomFilter,
    "counting_bloom": CountingBloomFilter,
    "count_min": CountMinSketch,
    "hyperloglog": HyperLogLog,
    "minhash": MinHash,
}


def to_json(obj, *, indent: int | None = None) -> str:
    """Serialize any structure to a JSON string."""
    return json.dumps(obj.to_dict(), indent=indent, sort_keys=True)


def from_json(text: str):
    """Deserialize a structure from a JSON string, dispatching on ``type``."""
    d = json.loads(text)
    return from_dict(d)


def from_dict(d: dict):
    t = d.get("type")
    cls = _REGISTRY.get(t)
    if cls is None:
        raise ValueError(f"unknown structure type: {t!r}")
    return cls.from_dict(d)


def save(obj, path: str, *, indent: int | None = 2) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(to_json(obj, indent=indent))


def load(path: str):
    with open(path, "r", encoding="utf-8") as fh:
        return from_json(fh.read())
