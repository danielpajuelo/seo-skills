import math
import statistics
from inputs import DAY, records, require, stamp

def estimate(units, pre, post, days):
    """Interval for mean paired additive change, scaled by a fixed historical reference."""
    pairs = {}
    for key, row in units.items():
        pairs.setdefault(row["pair"], {})[row["group"]] = key
    delta = [
        post[p["treatment"]] - pre[p["treatment"]] - (post[p["control"]] - pre[p["control"]]) for p in pairs.values()
    ]
    base = sum(pre[p["treatment"]] for p in pairs.values())
    if not base or len(delta) < 30 or not statistics.stdev(delta):
        return None
    diff = sum(delta)
    radius = 1.96 * statistics.stdev(delta) * math.sqrt(len(delta))
    return dict(
        pct=100 * diff / base,
        lower=100 * (diff - radius) / base,
        upper=100 * (diff + radius) / base,
        extra=diff * days,
        spread=radius * days,
        pairs=len(delta),
    )


def aggregate(folder, units, groups, first, launch, start, end, final):
    finish = min(end, final)
    dates = [
        first + i * DAY
        for i in range((finish - first).days + 1)
        if first + i * DAY < launch or first + i * DAY >= start
    ]
    require(len(dates) * len(units) <= 3000000, "Reduce el intervalo antes de procesar")
    index = {d: i for i, d in enumerate(dates)}
    values = {k: [None] * len(dates) for k in units}
    impressions = True
    for r in records(folder / "daily.csv", ["page", "date", "clicks"]):
        k = r["page"]
        require(k in units, "Hay una URL ajena al reparto")
        d = stamp(r["date"])
        if d not in index:
            continue
        i = index[d]
        require(values[k][i] is None, "Fecha y página duplicadas")
        clicks = int(r["clicks"])
        imp = int(r["impressions"]) if r.get("impressions") else None
        require(clicks >= 0 and (imp is None or imp >= clicks), "Clics o impresiones no válidos")
        impressions &= imp is not None
        values[k][i] = (clicks, imp)
    split = sum(d < launch for d in dates)
    days = len(dates) - split
    pre, post = {}, {}
    for k, seq in values.items():
        missing = seq.count(None)
        units[k]["missing"] = missing
        if missing:
            units[k]["issues"].append("Faltan datos")
        elif days:
            pre[k] = sum(v[0] for v in seq[:split]) / split
            post[k] = sum(v[0] for v in seq[split:]) / days
    missing = sum(r["missing"] for r in units.values())
    series = []
    for group in groups:
        subset = [values[k] for k, r in units.items() if r["group"] == group]
        points = []
        for i in range(len(dates)):
            obs = [v[i] for v in subset if v[i] is not None]
            points.append(
                [
                    sum(v[0] for v in obs) if obs else None,
                    sum(v[1] for v in obs) if obs and impressions else None,
                    len(obs),
                ]
            )
        series.append(dict(group=group, count=len(subset), points=points))
    return dates, split, days, pre, post, missing, series, impressions
