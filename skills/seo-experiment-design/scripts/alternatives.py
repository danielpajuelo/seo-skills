"""Pre-launch randomization diagnostics. No post-period selection or live analysis."""
import numpy as np
from paired import PRE, wilson
from randomization import draws, enumeration, reject
from design import TRIALS, BLOCK, WINDOWS, SEED

METHODS = ('paired_did', 'balanced_did', 'paired_adjusted', 'balanced_adjusted')


def simulate_design(y, method, effect, delay, block):
    """Estimate the chance of detecting additional clicks on an observed panel.

    First compute the false alarm frequency under no change. Then add Poisson
    counts for treated pages after the chosen delay and measure positive power.
    """
    paired = method.startswith('paired')
    n, days = len(y), y.shape[1]-PRE
    grid = enumeration(n, paired)
    pre, post = y[:, :PRE].sum(1), y[:, PRE:].sum(1)
    x = pre - pre.mean()
    rng = np.random.default_rng([SEED, block, days, n, int(paired)])
    effect_rng = np.random.default_rng([SEED, block, days, n, effect, delay])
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
                obs = obs + (z > 0)*effect_rng.poisson(exposed*(pct/100), z.shape)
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
