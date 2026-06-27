"""Parameterised statistical-accuracy tests across seeds and configurations.

The per-structure tests cover correctness; this module hammers the *statistical*
guarantees across many seeds and parameter choices so a regression in the
hashing or estimator math shows up as a tolerance breach rather than passing by
luck on one favourable seed.
"""

from __future__ import annotations

import pytest

from probstructs import (
    BloomFilter,
    CountMinSketch,
    HyperLogLog,
    MinHash,
)


@pytest.mark.parametrize("seed", [0, 1, 7, 13, 99])
@pytest.mark.parametrize("target_p", [0.01, 0.05])
def test_bloom_fpp_near_target_across_seeds(seed, target_p):
    n = 3000
    bf = BloomFilter.from_capacity(n, target_p, seed=seed)
    for i in range(n):
        bf.add(f"m-{i}")
    trials = 15000
    fp = sum(1 for i in range(trials) if bf.contains(f"x-{i}"))
    observed = fp / trials
    # observed FPP should not exceed ~2.5x the target (generous for stability)
    assert observed < target_p * 2.5, (
        f"seed={seed} target={target_p} observed={observed}"
    )


@pytest.mark.parametrize("seed", [0, 2, 5, 11, 23])
def test_hll_relative_error_bounded(seed):
    n = 50000
    hll = HyperLogLog(precision=14, seed=seed)
    hll.add_all(str(i) for i in range(n))
    rel = abs(hll.count() - n) / n
    # precision 14 standard error ~0.65%; allow 3% across seeds
    assert rel < 0.03, f"seed={seed} rel_err={rel}"


@pytest.mark.parametrize("precision", [10, 12, 14])
def test_hll_precision_improves_error(precision):
    # higher precision should keep error within its theoretical envelope
    n = 20000
    hll = HyperLogLog(precision=precision, seed=4)
    hll.add_all(str(i) for i in range(n))
    rel = abs(hll.count() - n) / n
    # theoretical std err ~ 1.04 / sqrt(2^precision); allow 4x for the tail
    envelope = 4 * 1.04 / (2 ** (precision / 2))
    assert rel < envelope, f"p={precision} rel={rel} envelope={envelope}"


@pytest.mark.parametrize("seed", [0, 3, 8])
def test_count_min_error_bound_across_seeds(seed):
    eps, delta = 0.001, 0.01
    cms = CountMinSketch.from_error(eps, delta, seed=seed)
    exact = {}
    for i in range(1, 301):
        tok = f"t-{i}"
        cms.add(tok, i)
        exact[tok] = i
    total = cms.total
    breaches = sum(
        1 for tok, c in exact.items() if cms.estimate(tok) - c > eps * total
    )
    # at most delta-fraction of items may breach; be generous on small sample
    assert breaches <= 3, f"seed={seed} breaches={breaches}"


@pytest.mark.parametrize("num_perm", [64, 128, 256, 512])
def test_minhash_error_shrinks_with_perms(num_perm):
    # standard error of MinHash Jaccard ~ sqrt(J(1-J)/num_perm)
    set_a = list(range(0, 1000))
    set_b = list(range(500, 1500))
    true_j = 500 / 1500
    a = MinHash(num_perm=num_perm, seed=7)
    b = MinHash(num_perm=num_perm, seed=7)
    a.update_all(str(x) for x in set_a)
    b.update_all(str(x) for x in set_b)
    err = abs(a.jaccard(b) - true_j)
    # allow 4 standard errors
    std_err = (true_j * (1 - true_j) / num_perm) ** 0.5
    assert err < 4 * std_err + 0.01, f"num_perm={num_perm} err={err}"


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_minhash_disjoint_near_zero(seed):
    a = MinHash(num_perm=256, seed=seed)
    b = MinHash(num_perm=256, seed=seed)
    a.update_all(str(x) for x in range(0, 500))
    b.update_all(str(x) for x in range(10000, 10500))
    assert a.jaccard(b) < 0.05
