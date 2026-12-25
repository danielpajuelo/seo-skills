import json
from datetime import date
from inputs import DAY, records, require, stamp, write
from experiment import build
from sources import capture, increment, last_final
from snapshots import (METRICS, compare, fingerprint, load_metrics, restore_observations, store_metrics, table)


def update(src, dest, cfg, out, cache, prev, index, connect):
    def pages():
        table(dest / "pages.csv", [r.values() for r in units], units[0].keys())

    units = list(records(src / "pages.csv", ["page", "group"]))
    require(units, "Faltan páginas")
    cohort = {r["page"] for r in units}
    protocol = fingerprint(cfg, units)
    probe = dict(cfg)
    if cfg.get("auto_dates") is True:
        today = date.today().isoformat()
        probe.update(as_of=today, final_through=min(cfg["end"], today))
    write(dest / "experiment.json", json.dumps(probe))
    pages()
    table(dest / "daily.csv", [], ["date", "page", "clicks"])
    build(dest)
    if prev:
        require(prev["protocol"] == protocol, "Cambió el diseño. Usa un destino nuevo.")
    query, fetch = connect(src, cfg.copy())
    if cfg.get("auto_dates") is True:
        require(query, "El corte automático necesita GSC")
        cfg["as_of"] = today
        last = min(cfg["end"], cfg["as_of"])
        cfg["final_through"] = (
            prev["final"]
            if prev and prev["final"] == last
            else last_final(query, cfg["baseline"], last, cfg.get("filters", []))
        )
        write(dest / "experiment.json", json.dumps(cfg))
    if prev:
        require(
            prev["asof"] <= cfg["as_of"]
            and prev["final"] <= cfg["final_through"],
            "Cambió el protocolo o retrocedió el corte. Usa un informe nuevo.",
        )

    if cfg.get("gsc_property"):
        require(query, "Falta autorizar la consulta de GSC")
    if cfg.get("html_host"):
        require(fetch, "Falta autorizar el host HTML")
    require(not cache.is_symlink(), "Ruta de caché no válida")
    if query:
        require(cfg.get("source_id"), "Indica el origen")
        prior = (prev or {}).get("cached")
        first = stamp(prev["final"]) + DAY if prior else stamp(cfg["baseline"])
        end = min(stamp(cfg["end"]), stamp(cfg["final_through"]))
        rows = load_metrics(cache, prior, cohort) if prior else []
        rows.extend(increment(query, cohort, first, end, cfg.get("filters", [])))
    else:
        rows = [
            [r["date"], r["page"], r["clicks"], r.get("impressions", "")]
            for r in records(src / "daily.csv", METRICS[:3])
        ]
    table(dest / "daily.csv", rows, METRICS)
    if fetch:
        if cfg["as_of"] <= cfg["end"]:
            capture(units, cfg.get("fields", ["title"]), fetch, cfg["as_of"])
        else:
            restore_observations(out, prev, units, cfg.get("fields", ["title"]))
        pages()
    test = build(dest)
    record, news = compare(test, prev)
    record["protocol"] = protocol
    if fetch:
        record["panel_index"] = index
    if query:
        record["cached"] = store_metrics(cache, rows, cohort)
    return record, news
