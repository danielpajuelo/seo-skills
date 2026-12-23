"""Plan matched-page tests of organic clicks. Local input, aggregate JSON output."""
import argparse
import csv
import hashlib
import json
import platform
import re
import sys
from datetime import date, timedelta

import numpy as np

PRE = 42
BLOCK = 84
WINDOWS = (14, 28, 42)
TRIALS = 2000
SEED = 6731


def read_daily(source, start, blocks):
    """Preserve omitted unit-days as -1, even when other units report clicks."""
    reader = csv.reader(source, strict=True)
    if next(reader, None) != ["date", "unit", "clicks"]:
        raise ValueError("Cabecera requerida: date,unit,clicks")
    panel = {}
    for number, row in enumerate(reader, 2):
        try:
            day, unit, value = row
            stamp = date.fromisoformat(day)
            if day != stamp.isoformat() or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", unit):
                raise ValueError
            if not re.fullmatch(r"[0-9]{1,9}", value):
                raise ValueError
        except ValueError:
            raise ValueError(f"Fecha, ID opaco o clics inválidos en fila {number}") from None
        index = (stamp - start).days
        if not 0 <= index < blocks * BLOCK:
            raise ValueError(f"Fecha fuera del intervalo en fila {number}")
        if unit not in panel:
            if len(panel) >= 50000:
                raise ValueError("Selecciona una cohorte de hasta 50000 unidades")
            panel[unit] = np.full(blocks * BLOCK, -1, dtype=np.int64)
        if panel[unit][index] != -1:
            raise ValueError(f"Unidad y fecha duplicadas en fila {number}")
        panel[unit][index] = int(value)
    if not panel:
        raise ValueError("CSV sin observaciones")
    return np.stack([panel[k] for k in sorted(panel)])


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


def simulate(pre, post, exposed, days, pct, seed, trials=TRIALS):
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


def fingerprinted(stream, digest):
    for line in stream:
        digest.update(line.encode("utf-8"))
        yield line


def demo_rows():
    """Generate an independent, fictional CSV without reading or writing files."""
    yield "date,unit,clicks\n"
    rng = np.random.default_rng(986)
    for i in range(24):
        for day, value in enumerate(rng.poisson(12+4*(i//2), size=168)):
            yield f"{date(2024,1,1)+timedelta(days=day)},u{i:02d},{value}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("csv", nargs="?", help="CSV local o - para entrada estándar")
    parser.add_argument("--start", required=True, help="Primer día del histórico, AAAA-MM-DD")
    parser.add_argument("--blocks", type=int, choices=[1, 2], default=2)
    parser.add_argument("--effect", type=int, default=5)
    parser.add_argument("--delay", type=int, default=0)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--explore-missing", action="store_true")
    parser.add_argument("--provenance", action="store_true",
                        help="Incluye inicio y huella del CSV normalizado en el informe privado")
    args = parser.parse_args()
    if args.demo == bool(args.csv):
        parser.error("Indica un CSV o --demo")
    if args.demo and (args.start != "2024-01-01" or args.blocks != 2):
        parser.error("El ejemplo requiere --start 2024-01-01 y dos bloques")
    digest = hashlib.sha256()
    try:
        try:
            start = date.fromisoformat(args.start)
            if args.start != start.isoformat():
                raise ValueError
        except ValueError:
            raise ValueError("Inicio inválido, usa AAAA-MM-DD") from None
        if args.demo:
            matrix = read_daily(fingerprinted(demo_rows(), digest), start, args.blocks)
        elif args.csv == "-":
            matrix = read_daily(fingerprinted(sys.stdin, digest), start, args.blocks)
        else:
            with open(args.csv, encoding="utf-8-sig", newline="") as stream:
                matrix = read_daily(fingerprinted(stream, digest), start, args.blocks)
        result = plan(matrix, args.effect, args.delay, args.seed, args.explore_missing)
    except (OSError, UnicodeError, csv.Error):
        parser.error("No se pudo leer el CSV local en UTF-8")
    except ValueError as exc:
        parser.error(str(exc))
    result["synthetic"] = args.demo
    result["python"] = platform.python_version()
    if args.provenance:
        result.update(start=start.isoformat(), csv_utf8_sha256=digest.hexdigest())
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
