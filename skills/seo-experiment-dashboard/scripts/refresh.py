"""Rebuild private snapshots in one pass. No resident process, no embedded credentials."""

import argparse
import json
import os
import plistlib
import sys
import tempfile
from pathlib import Path
from dashboard import build, generate, read, records, require, stamp, write, DAY, ValidationError
from sources import increment, capture, google, public_html, last_final
from datetime import date


from snapshots import (METRICS, digest, checkpoint, compare, fingerprint, load_metrics,
                       restore_observations, store_metrics, table)

def run(root, out, connect=None):
    """Optional trusted caller returns (query, fetch) per folder. Never load code from data."""
    require(not root.is_symlink() and out.suffix == ".html", "Revisa las rutas")
    require(not out.is_dir() and not out.is_symlink(), "Destino no válido")
    container = out.with_suffix(".cache")
    require(not container.is_symlink(), "Caché no válida")
    container.mkdir(mode=0o700, exist_ok=True)
    require(os.name == "nt" or not container.stat().st_mode & 0o077, "Usa una caché privada")
    lock = container / "update.lock"
    require(not lock.is_symlink(), "Bloqueo no válido")
    with lock.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return locked(root, out, connect, container)


def locked(root, out, connect, container):
    old = {}
    if out.exists():
        state = checkpoint(out, container)
        require(state.exists(), "No hay un estado asociado al informe. Usa un destino nuevo.")
        old = read(state)
    new = {}
    notes = {}
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        base = Path(tmp)
        for src in sorted(root.iterdir()):
            if src == base or not (src / "experiment.json").is_file():
                continue
            require(not src.is_symlink(), "Carpeta no válida")
            dest = base / src.name
            dest.mkdir()
            cfg = read(src / "experiment.json")
            write(dest / "experiment.json", json.dumps(cfg))
            if cfg["mode"] == "draft":
                continue
            units = list(records(src / "pages.csv", ["page", "group"]))
            require(units, "Faltan páginas")
            cohort = {r["page"] for r in units}
            protocol = fingerprint(cfg, units)
            prev = old.get(src.name)
            probe = dict(cfg)
            if cfg.get("auto_dates") is True:
                probe.update(as_of=date.today().isoformat(), final_through=min(cfg["end"], date.today().isoformat()))
            write(dest / "experiment.json", json.dumps(probe))
            table(dest / "pages.csv", [r.values() for r in units], units[0].keys())
            table(dest / "daily.csv", [], ["date", "page", "clicks"])
            build(dest)
            if prev:
                require(prev["protocol"] == protocol, "Cambió el diseño. Usa un destino nuevo.")
            query, fetch = connect(src) if connect else (None, None)
            if cfg.get("auto_dates") is True:
                require(query, "El corte automático necesita GSC")
                cfg["as_of"] = date.today().isoformat()
                last = min(cfg["end"], cfg["as_of"])
                cfg["final_through"] = (
                    prev["final"]
                    if prev and prev["final"] == last
                    else last_final(query, cfg["baseline"], last, cfg.get("filters", []))
                )
                write(dest / "experiment.json", json.dumps(cfg))
            if prev:
                require(
                    prev["protocol"] == protocol
                    and prev["asof"] <= cfg["as_of"]
                    and prev["final"] <= cfg["final_through"],
                    "Cambió el protocolo o retrocedió el corte. Usa un informe nuevo.",
                )

            if cfg.get("gsc_property"):
                require(query, "Falta autorizar la consulta de GSC")
            if cfg.get("html_host"):
                require(fetch, "Falta autorizar el host HTML")
            cache = container / src.name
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
            table(dest / "pages.csv", [r.values() for r in units], units[0].keys())
            test = build(dest)
            record, news = compare(test, prev)
            record["protocol"] = protocol
            if fetch:
                record["panel_index"] = len([f for f in base.iterdir() if f.is_dir()]) - 1
            if query:
                record["cached"] = store_metrics(cache, rows, cohort)
            new[src.name] = record
            notes[src.name] = news
        require(set(old) <= set(new), "Falta un experimento de la revisión anterior")
        content = json.dumps(new)
        require(len(content.encode()) <= 8000000, "Divide la cartera en varios paneles")
        tests = generate(base, base / "latest.html", notes)
        write(checkpoint(base / "latest.html", container), content)
        os.replace(base / "latest.html", out)
        return tests


def schedule(root, out, when, flags=()):
    hour, minute = map(int, when.split(":"))
    require(0 <= hour < 24 and 0 <= minute < 60, "Hora no válida")
    require(
        out.suffix == ".html" and not out.with_suffix(".plist").exists(), "Elige un destino nuevo para la programación"
    )
    args = [sys.executable, str(Path(__file__).resolve()), str(root.resolve()), str(out.absolute()), *flags]
    data = dict(
        Label="local.seo.dashboard." + digest(args)[:12],
        ProgramArguments=args,
        StartCalendarInterval=dict(Hour=hour, Minute=minute),
        Umask=63,
    )
    write(out.with_suffix(".plist"), plistlib.dumps(data).decode())


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--schedule", metavar="HH:MM")
    parser.add_argument("--gsc-property")
    parser.add_argument("--html-host")
    args = parser.parse_args()
    try:
        flags = []
        if args.gsc_property:
            flags.extend(["--gsc-property", args.gsc_property])
        if args.html_host:
            flags.extend(["--html-host", args.html_host])

        def connector(src):

            cfg = read(src / "experiment.json")
            query = fetch = None
            if args.gsc_property and cfg.get("gsc_property"):
                require(
                    cfg["gsc_property"] == args.gsc_property and cfg.get("source_id") == args.gsc_property,
                    "Revisa el origen de GSC",
                )
                query = google(args.gsc_property)
            if args.html_host and cfg.get("html_host"):
                require(
                    cfg["html_host"] == args.html_host
                    and (cfg.get("auto_dates") is True or cfg["as_of"] == date.today().isoformat()),
                    "Revisa el host y la fecha de captura",
                )
                fetch = public_html(args.html_host)
            return query, fetch

        if args.schedule:
            schedule(args.source, args.output, args.schedule, flags)
            print("Programación preparada, sin instalar.")
        else:
            tests = run(args.source, args.output, connector)
            for i, t in enumerate(tests, 1):
                print(i, t.get("news", ""), t["advice"])
    except Exception as e:
        parser.exit(1, (str(e) if isinstance(e, ValidationError) else "No se pudo completar el corte.") + "\n")
