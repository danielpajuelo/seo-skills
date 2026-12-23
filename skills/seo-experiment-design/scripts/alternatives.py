"""Pre-launch randomization diagnostics. No post-period selection or live analysis."""
from itertools import combinations, product
from math import comb
import numpy as np
from paired import PRE, wilson
from design import TRIALS, BLOCK, WINDOWS, SEED

METHODS = ('paired_did', 'balanced_did', 'paired_adjusted', 'balanced_adjusted')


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


def simulate_design(y, method, effect, delay, block):
    paired = method.startswith('paired')
    n, days = len(y), y.shape[1]-PRE
    grid = enumeration(n, paired)
    pre, post = y[:, :PRE].sum(1), y[:, PRE:].sum(1)
    x = pre - pre.mean()
    rng = np.random.default_rng([SEED, block, days, n, int(paired)])
    inject = np.random.default_rng([SEED, block, days, n, effect, delay])
    exposed = y[:, PRE+delay:].sum(1)
    result = {}
    batch = 128 if grid is not None else max(1, 800000//(999*n))
    for pct in (0, effect):
        total = len(grid) if grid is not None and not pct else TRIALS
        hits = positive = 0
        for offset in range(0, total, batch):
            count = min(batch, total-offset)
            z = (grid[offset:offset+count] if grid is not None and not pct
                 else draws(rng, n, paired, count))
            obs = np.broadcast_to(post, z.shape)
            if pct:
                obs = obs + (z > 0)*inject.poisson(exposed*(pct/100), z.shape)
            if method.endswith('adjusted'):
                # Blind regression of post on baseline, constant across permutations.
                vals = obs - ((obs @ x)/max(float(x @ x), 1e-14))[:, None]*x
            else:
                vals = obs*PRE - pre*days
            sig, up = reject(vals, z, grid, rng, paired)
            hits += int(sig.sum())
            positive += int((sig & up).sum())
        if pct:
            result['power'] = wilson(positive, total)
        elif grid is not None:
            result['null'] = dict(exact=True, n=total, rate=hits/total, favorable=positive/total)
        else:
            result['null'] = dict(wilson(hits, total), exact=False, n=total,
                                  favorable=positive/total, favorable_interval=wilson(positive, total))
    return result


def diagnose(history, block, days, method, effect, delay, fill='strict'):
    before = history[:, :PRE]
    sums = before.sum(1)
    ids = np.flatnonzero((before.min(1) >= 0) & (sums > 0))
    n = len(ids)//2*2
    selected = ids[np.argsort(sums[ids], kind='stable')[:n]]
    y = history[selected, :PRE+days].astype(float)
    gaps = y[:, PRE:] < 0
    row = dict(block=block+1, days=days, method=method, delay=delay, fill=fill,
               eligible=len(ids), selected=n, missing=int(gaps.sum()),
               incomplete_before=int((before < 0).any(1).sum()),
               missing_dates=int((history[:, :PRE+days] < 0).all(0).sum()))
    if row['missing_dates']:
        return dict(row, status='missing_day')
    if n < (12 if method.startswith('paired') else 8):
        return dict(row, status='insufficient_units')
    if n > 2000:
        return dict(row, status='compute_limit')
    if gaps.any():
        if fill == 'strict':
            return dict(row, status='missing_observations')
        means = y[:, :PRE].reshape(n, 6, 7).mean(1)
        y[:, PRE:] = np.where(gaps, 0 if fill == 'zero' else np.tile(means, (1, days//7)), y[:, PRE:])
    if not np.ptp(y, axis=1).any():
        return dict(row, status='flat_history')
    row['largest_share'] = float(sums[selected].max()/sums[selected].sum())
    row.update(simulate_design(y, method, effect, delay, block))
    if fill != 'strict':
        return dict(row, status='sensitivity_only')
    if row['null']['exact']:
        if row['null']['rate'] > .05:
            raise ArithmeticError('Error de calibración exacta')
    elif row['null']['low'] > .05:
        return dict(row, status='calibration_alert')
    return dict(row, status='passes' if row['power']['low'] >= .8 else 'below_target')


def study(matrix, method, days, effect, delay, explore):
    if method not in METHODS or days not in WINDOWS or not 1 <= effect <= 100 or not 0 <= delay < 14:
        raise ValueError('Diseño o parámetros no admitidos')
    if matrix.ndim != 2 or not len(matrix) or matrix.shape[1] not in (BLOCK, BLOCK*2):
        raise ValueError('Se requieren 84 o 168 días')
    main, other = [], []
    for b, h in enumerate(np.split(matrix, matrix.shape[1]//BLOCK, axis=1)):
        primary = diagnose(h, b, days, method, effect, delay)
        main.append(primary)
        if not explore:
            continue
        for alt in METHODS:
            if alt != method:
                other.append(diagnose(h, b, days, alt, effect, delay))
        if primary['status'] == 'missing_observations':
            for fill in ('zero', 'weekday'):
                other.append(diagnose(h, b, days, method, effect, delay, fill))
        other.append(diagnose(h, b, days, method, effect, 0 if delay else 7))
        for d in WINDOWS:
            if d != days:
                other.append(diagnose(h, b, d, method, effect, delay))
    return dict(primary=main, exploration_only=other, seed=SEED, trials=TRIALS,
                passes_both=len(main)==2 and all(r['status']=='passes' for r in main))
