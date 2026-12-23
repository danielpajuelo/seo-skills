"""Eligibility, historical splits and planning criteria for a matched design."""
import numpy as np

from paired import PRE, simulate

BLOCK = 84
WINDOWS = (14, 28, 42)
TRIALS = 2000
SEED = 6731


def window(history, block, days, pct, delay, seed, exploratory):
    before = history[:, :PRE]
    # Stable ties use opaque IDs sorted before any post-period selection.
    eligible = np.flatnonzero((before.min(axis=1) >= 0) & (before.sum(axis=1) > 0))
    pairs = len(eligible) // 2
    result = dict(block=block+1, days=days, eligible=len(eligible), pairs=pairs)
    if (history[:, :PRE+days] < 0).all(axis=0).any():
        return dict(result, status="missing_day")
    if pairs < 6:
        return dict(result, status="insufficient_pairs")
    if pairs > 1000:
        return dict(result, status="compute_limit")
    totals = before.sum(axis=1)
    selected = eligible[np.argsort(totals[eligible], kind="stable")[:2*pairs]]
    post = history[selected, PRE:PRE+days]
    missing = int((post < 0).sum())
    result["missing_unit_days"] = missing
    if missing and not exploratory:
        return dict(result, status="missing_observations")
    if not missing and not np.ptp(history[selected, :PRE+days], axis=1).any():
        return dict(result, status="flat_history")
    post = np.maximum(0, post)
    pre = totals[selected]
    observed = post.sum(axis=1)
    exposed = post[:, delay:].sum(axis=1)
    placebo = simulate(pre, observed, observed, days, 0, [seed, block, days, 0])
    power = simulate(pre, observed, exposed, days, pct, [seed, block, days, pct, delay])
    result.update(placebo=placebo, power=power, max_pre_share=float(pre.max()/pre.sum()))
    if missing:
        status = "exploratory"
    elif placebo["low"] > .05:
        status = "placebo_excess"
    elif power["low"] >= .8:
        status = "passes_window"
    else:
        status = "below_target"
    return dict(result, status=status)


def plan(matrix, pct=5, delay=0, seed=SEED, exploratory=False):
    if matrix.ndim != 2 or not len(matrix) or matrix.shape[1] not in (BLOCK, BLOCK*2):
        raise ValueError("Se requieren 84 o 168 días por cohorte")
    if not 1 <= pct <= 100 or not 0 <= delay < 14 or not 0 <= seed < 2**32:
        raise ValueError("Efecto 1–100, retraso 0–13 y semilla de 32 bits")
    blocks = matrix.shape[1] // BLOCK
    rows = [window(matrix[:, b*BLOCK:(b+1)*BLOCK], b, d, pct, delay, seed, exploratory)
            for b in range(blocks) for d in WINDOWS]
    candidates = [d for d in WINDOWS if blocks == 2 and
                  all(r['status'] == 'passes_window' for r in rows if r['days'] == d)]
    return dict(version="1.0", numpy=np.__version__, seed=seed, effect_pct=pct,
                inference="conditional_on_observed_traffic",
                interval_scope="monte_carlo_only",
                placebo_scope="randomization_check_only",
                delay_days=delay, trials=TRIALS, blocks=blocks, alpha=.05, target=.8,
                allow_missing_sensitivity=exploratory, candidate_days=candidates,
                windows=rows)
