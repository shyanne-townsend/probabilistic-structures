"""Command-line interface for building and querying structures.

Examples::

    python -m probstructs.cli bloom-build --capacity 1000 --fpp 0.01 \
        --items a b c --out bloom.json
    python -m probstructs.cli bloom-query --in bloom.json --item a
    python -m probstructs.cli hll-build --precision 12 --items $(seq 1 1000) \
        --out hll.json
    python -m probstructs.cli hll-query --in hll.json
"""

from __future__ import annotations

import argparse
import sys
from typing import List

from .bloom import BloomFilter
from .count_min import CountMinSketch
from .counting_bloom import CountingBloomFilter
from .hyperloglog import HyperLogLog
from .minhash import MinHash
from .serialization import load, save


def _read_items(args) -> List[str]:
    items = list(args.items or [])
    if args.items_file:
        with open(args.items_file, "r", encoding="utf-8") as fh:
            items.extend(line.rstrip("\n") for line in fh if line.strip())
    return items


def cmd_bloom_build(args) -> int:
    bf = BloomFilter.from_capacity(args.capacity, args.fpp, seed=args.seed)
    bf.add_all(_read_items(args))
    save(bf, args.out)
    print(f"bloom m={bf.m} k={bf.k} n={bf.n_added} -> {args.out}")
    return 0


def cmd_bloom_query(args) -> int:
    bf = load(args.inp)
    print("true" if bf.contains(args.item) else "false")
    return 0


def cmd_cbloom_build(args) -> int:
    cbf = CountingBloomFilter.from_capacity(args.capacity, args.fpp, seed=args.seed)
    cbf.add_all(_read_items(args))
    save(cbf, args.out)
    print(f"counting_bloom m={cbf.m} k={cbf.k} n={cbf.n_added} -> {args.out}")
    return 0


def cmd_cms_build(args) -> int:
    cms = CountMinSketch.from_error(args.epsilon, args.delta, seed=args.seed)
    cms.add_all(_read_items(args))
    save(cms, args.out)
    print(f"count_min w={cms.width} d={cms.depth} total={cms.total} -> {args.out}")
    return 0


def cmd_cms_query(args) -> int:
    cms = load(args.inp)
    print(cms.estimate(args.item))
    return 0


def cmd_hll_build(args) -> int:
    hll = HyperLogLog(args.precision, seed=args.seed)
    hll.add_all(_read_items(args))
    save(hll, args.out)
    print(f"hyperloglog p={hll.precision} est={hll.cardinality()} -> {args.out}")
    return 0


def cmd_hll_query(args) -> int:
    hll = load(args.inp)
    print(hll.cardinality())
    return 0


def cmd_minhash_build(args) -> int:
    mh = MinHash(args.num_perm, seed=args.seed)
    mh.update_all(_read_items(args))
    save(mh, args.out)
    print(f"minhash num_perm={mh.num_perm} -> {args.out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="probstructs")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_common_items(sp):
        sp.add_argument("--items", nargs="*", help="items to add")
        sp.add_argument("--items-file", help="file with one item per line")
        sp.add_argument("--seed", type=int, default=0)

    bb = sub.add_parser("bloom-build")
    bb.add_argument("--capacity", type=int, required=True)
    bb.add_argument("--fpp", type=float, default=0.01)
    bb.add_argument("--out", required=True)
    add_common_items(bb)
    bb.set_defaults(func=cmd_bloom_build)

    bq = sub.add_parser("bloom-query")
    bq.add_argument("--in", dest="inp", required=True)
    bq.add_argument("--item", required=True)
    bq.set_defaults(func=cmd_bloom_query)

    cb = sub.add_parser("cbloom-build")
    cb.add_argument("--capacity", type=int, required=True)
    cb.add_argument("--fpp", type=float, default=0.01)
    cb.add_argument("--out", required=True)
    add_common_items(cb)
    cb.set_defaults(func=cmd_cbloom_build)

    cm = sub.add_parser("cms-build")
    cm.add_argument("--epsilon", type=float, default=0.001)
    cm.add_argument("--delta", type=float, default=0.01)
    cm.add_argument("--out", required=True)
    add_common_items(cm)
    cm.set_defaults(func=cmd_cms_build)

    cq = sub.add_parser("cms-query")
    cq.add_argument("--in", dest="inp", required=True)
    cq.add_argument("--item", required=True)
    cq.set_defaults(func=cmd_cms_query)

    hb = sub.add_parser("hll-build")
    hb.add_argument("--precision", type=int, default=14)
    hb.add_argument("--out", required=True)
    add_common_items(hb)
    hb.set_defaults(func=cmd_hll_build)

    hq = sub.add_parser("hll-query")
    hq.add_argument("--in", dest="inp", required=True)
    hq.set_defaults(func=cmd_hll_query)

    mb = sub.add_parser("minhash-build")
    mb.add_argument("--num-perm", type=int, default=128)
    mb.add_argument("--out", required=True)
    add_common_items(mb)
    mb.set_defaults(func=cmd_minhash_build)

    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
