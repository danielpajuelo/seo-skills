"""Random assignment of page groups and a two-sided permutation test for SEO trials.

Each row represents one assignment. Columns are pages. Values of +1 and -1
indicate the treatment and control groups. Only equal-sized groups are used.
"""
from itertools import combinations, product
from math import comb

import numpy as np


def draws(rng, n, paired, count):
    if paired:
        v = rng.integers(0, 2, (count, n//2), dtype=np.int8) * 2 - 1
        return np.stack((v, -v), axis=2).reshape(count, n)
    ranks = np.argpartition(rng.random((count, n)), n//2, axis=1)
    z = np.full((count, n), -1, dtype=np.int8)
    np.put_along_axis(z, ranks[:, :n//2], 1, axis=1)
    return z


def enumeration(n, paired):
    size = 2**(n//2) if paired else comb(n, n//2)
    if size > 4096:
        return None
    if paired:
        return np.array([[s for v in group for s in (v, -v)]
                         for group in product((-1, 1), repeat=n//2)], dtype=float)
    return np.array([[1 if j in group else -1 for j in range(n)]
                     for group in combinations(range(n), n//2)], dtype=float)


def reject(vals, labels, grid, rng, paired):
    """Two-sided sharp-null test. Each Monte Carlo draw has its own null sample."""
    stat = (vals * labels).sum(1)
    cutoff = abs(stat) - 1e-12 * np.maximum(1, abs(vals).sum(1))
    if grid is not None:
        extreme = (abs(vals @ grid.T) >= cutoff[:, None]).sum(1)
        return extreme * 20 <= len(grid), stat > 0
    n = vals.shape[1]
    bank = draws(rng, n, paired, len(vals)*999).reshape(len(vals), 999, n)
    null = np.einsum('ijk,ik->ij', bank, vals)
    extreme = (abs(null) >= cutoff[:, None]).sum(1)
    return (extreme + 1)*20 <= 1000, stat > 0
