import csv
import hashlib
import io
import json
import os
from inputs import records, require, stamp, write


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def table(path, rows, keys):
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(keys)
    w.writerows(rows)
    write(path, f.getvalue())


METRICS = ["date", "page", "clicks", "impressions"]


def load_metrics(cache, key, cohort):
    require(len(key) == 64 and all(c in "0123456789abcdef" for c in key), "Clave inválida")
    path = cache / (key + ".csv")
    require(
        path.is_file()
        and not path.is_symlink()
        and path.stat().st_size <= 128 * 1024**2
        and digest(path.read_text()) == key,
        "Caché alterada",
    )
    lookup = {digest(page): page for page in cohort}
    return [[r["date"], lookup[r["page"]], r["clicks"], r["impressions"]] for r in records(path, METRICS)]


def store_metrics(cache, rows, cohort):
    """Persist only pseudonymous IDs and numeric series in a private local directory."""
    cache.mkdir(mode=0o700, exist_ok=True)
    require(os.name == "nt" or not cache.stat().st_mode & 0o077, "Usa un directorio de caché privado")
    ids = {page: digest(page) for page in cohort}
    f = io.StringIO()
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(METRICS)
    writer.writerows((d, ids[page], c, i) for d, page, c, i in rows)
    data = f.getvalue()
    require(len(data.encode()) <= 128 * 1024**2, "Reduce la ventana de datos")
    key = digest(data)
    write(cache / (key + ".csv"), data)
    return key


def fingerprint(cfg, units):
    keys = "mode method launch start baseline end fields target watcher filters source_id gsc_property html_host auto_dates frozen_on harm_thresholds synthetic".split()

    def design(row):
        return sorted((k, v) for k, v in row.items() if k in ("group", "pair") or k.endswith(("_before", "_expected")))

    return digest([[cfg.get(k) for k in keys], sorted((r["page"], design(r)) for r in units)])


def compare(t, previous):
    signals = {digest(p["page"]): [sorted(p["issues"]), digest(p["changes"]), p["missing"]] for p in t["pages"]}
    now = dict(signals=signals, final=t["final"], asof=t["asof"], phase=t["phase"])
    if not previous:
        return (now, "Primer corte guardado. Las próximas revisiones se compararán con este.")
    old = previous["signals"]
    require(set(old) == set(signals), "El reparto ha cambiado")
    added = sum(len(set(s[0]) - set(old[k][0])) for k, s in signals.items())
    gone = sum(len(set(old[k][0]) - set(s[0])) for k, s in signals.items())
    changed = sum(s[1] != old[k][1] for k, s in signals.items())
    gaps = sum(s[2] - old[k][2] for k, s in signals.items())
    days = (stamp(t["final"]) - stamp(previous["final"])).days
    return (
        now,
        f"Desde {previous['asof']} · {days} días definitivos nuevos · {changed} URL con cambios de HTML · {added} incidencias nuevas · {gone} resueltas · {gaps:+d} huecos.",
    )


def checkpoint(html, container):
    return container / (hashlib.sha256(html.read_bytes()).hexdigest() + ".state.json")


def restore_observations(report, previous, units, fields):
    """Reuse the last verified report after close. Do not retain duplicate HTML snapshots."""
    require(previous and "panel_index" in previous, "Falta una captura previa al cierre")
    data = report.read_text(encoding="utf-8").partition('id="experiments">')[2]
    panels, _ = json.JSONDecoder().raw_decode(data)
    saved = panels[previous["panel_index"]]["pages"]
    by_page = {item["page"]: item for item in saved}
    require(set(by_page) == {r["page"] for r in units}, "Revisa las páginas del informe")
    for row in units:
        item = by_page[row["page"]]
        require(digest(item["changes"]) == previous["signals"][digest(row["page"])][1], "Observación alterada")
        row.update(http_status=item["http"], checked_on=item["checked"])
        values = {v[0]: v[3] for v in item["changes"]}
        for field in fields:
            row[field + "_current"] = values.get(field, "")
