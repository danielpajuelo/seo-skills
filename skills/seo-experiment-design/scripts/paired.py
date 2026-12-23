"""Randomization inference for matched pages. All inputs are in-memory counts."""
import numpy as np

PRE = 42


def wilson(hits, n):
    z = 1.959963984540054
    p = hits / n
    center = p + z*z/(2*n)
    radius = z * np.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return dict(hits=int(hits), rate=float(p), low=float(max(0, (center-radius)/(1+z*z/n))),
                high=float(min(1, (center+radius)/(1+z*z/n))))


def signs(rng, shape):
    return rng.integers(0, 2, shape, dtype=np.int8) * 2 - 1


def pvalues(diffs, rng):
    """Two-sided test under the sharp null. Absolute ties count as extreme."""
    n, pairs = diffs.shape
    obs = np.abs(diffs.sum(axis=1))
    if pairs <= 10:
        grid = np.arange(2**pairs)[:, None]
        flips = ((grid >> np.arange(pairs)) & 1) * 2 - 1
        return (np.abs(diffs @ flips.T) >= obs[:, None]).mean(axis=1)
    counts = np.zeros(n, dtype=int)
    batch = max(1, 20000 // pairs)
    for i in range(0, n, batch):
        block = diffs[i:i+batch]
        flips = signs(rng, (len(block), 999, pairs))
        null = np.einsum('ijk,ik->ij', flips, block, dtype=np.int64)
        counts[i:i+batch] = (np.abs(null) >= obs[i:i+batch, None]).sum(axis=1)
    return (counts + 1) / 1000


def simulate(pre, post, exposed, days, pct, seed, trials=2000):
    rng = np.random.default_rng(seed)
    change = post * PRE - pre * days
    delta = change[::2] - change[1::2]
    hits = 0
    for offset in range(0, trials, 128):
        size = min(128, trials - offset)
        draw = signs(rng, (size, len(delta)))
        treated = np.where(draw > 0, exposed[::2], exposed[1::2])
        diffs = draw * delta + PRE * rng.poisson(treated * (pct / 100))
        reject = pvalues(diffs, rng) <= .05
        if pct:
            reject &= diffs.sum(axis=1) > 0
        hits += int(reject.sum())
    return wilson(hits, trials)
