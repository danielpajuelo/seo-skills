"""Generate an offline dashboard from a directory of local experiment records."""

import argparse
import csv
import json
import math
import os
import statistics
import tempfile
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SCHEMA = "seo-experiment-watcher/1"
DAY = timedelta(days=1)


class ValidationError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def stamp(s):
    d = date.fromisoformat(s)
    require(d.isoformat() == s, "Usa fechas AAAA-MM-DD")
    return d


def read(path):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size <= 8000000, "Falta un JSON local válido")
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, text):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        f.write(text)
    os.replace(f.name, path)


def validate_plan(w):
    require(
        w.get("schema") == SCHEMA
        and w.get("metric") == "organic_clicks"
        and type(w.get("effect_pct")) in (int, float)
        and 0 < w["effect_pct"] <= 100
        and type(w.get("days")) == int
        and 0 < w["days"] <= 730
        and isinstance(w.get("pending", []), list),
        "Plan de clics incompleto o incompatible",
    )


def ingest(source, dest):
    """Import a draft, never an authorization or an assignment."""
    obj = read(source)
    w = obj.get("watcher", obj)
    require(
        w.get("schema") == SCHEMA and w.get("metric") == "organic_clicks",
        "Se necesita seo-experiment-watcher/1 de clics",
    )
    validate_plan(w)
    draft = dict(
        synthetic=obj.get("synthetic") is True or w.get("synthetic") is True,
        name="Nuevo experimento",
        mode="draft",
        watcher=w,
        target=w.get("effect_pct"),
        method=w.get("method"),
        start=None,
        end=None,
        baseline=None,
        as_of=None,
        final_through=None,
        owner=None,
        approved=False,
        events=[],
    )
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    write(dest / "experiment.json", json.dumps(draft, indent=2, ensure_ascii=False))
    write(dest / "pages.csv", "page,group,pair,title_before,title_expected,title_current,last_crawl,checked_on\n")
    write(dest / "daily.csv", "date,page,clicks,impressions\n")


def records(path, required):
    require(
        not path.is_symlink() and path.is_file() and path.stat().st_size <= 128 * 1024**2,
        "Se necesita un CSV local de hasta 128 MiB",
    )
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        headers = reader.fieldnames or []
        require(
            set(required) <= set(headers) and len(set(headers)) == len(headers), "Revisa las columnas de " + path.name
        )
        for row in reader:
            require(None not in row and None not in row.values(), "Fila CSV incompleta")
            yield row


def checks(row, launch, asof):
    changes, issues = [], []
    for field in ("title", "h1", "description", "canonical", "indexable"):
        old, expected, actual = [row.get(field + "_" + key, "") for key in ("before", "expected", "current")]
        if row["group"] == "control":
            expected = old
        if not any((old, expected, actual)):
            continue
        changes.append([field, old, expected, actual])
        if not expected or not actual:
            issues.append("Sin verificar")
        elif expected != actual:
            issues.append("Control alterado" if row["group"] == "control" else "Cambio inesperado")
    if row.get("http_status") and row["http_status"] != "200":
        issues.append("Error HTTP")
    if row.get("checked_on"):
        require(stamp(row["checked_on"]) <= asof, "Fecha de captura posterior al corte")
    crawl = row.get("last_crawl", "")
    if crawl:
        require(stamp(crawl) <= asof, "Rastreo posterior al corte")
        if row["group"] != "observed" and stamp(crawl) < launch:
            issues.append("Rastreo pendiente")
    return changes, list(dict.fromkeys(issues))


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


def build(folder):
    require(not folder.is_symlink(), "Directorio no admitido")
    cfg = read(folder / "experiment.json")
    thresholds = cfg.get("thresholds", {})
    require(
        isinstance(thresholds, dict) and all(type(n) == int and 1 <= n <= 50000 for n in thresholds.values()),
        "Umbral inválido",
    )
    mode = cfg["mode"]
    require(mode in ("draft", "paired", "groups", "pilot", "history"), "Modo desconocido")
    name = cfg["name"]
    require(isinstance(name, str) and 0 < len(name) <= 150, "Nombre de experimento inválido")
    w = cfg.get("watcher") or {}
    if w or mode == "draft":
        validate_plan(w)
    if mode == "draft":
        return dict(
            name=name,
            synthetic=cfg.get("synthetic") is True,
            mode=mode,
            phase="Borrador",
            pending=w.get("pending", []),
            method=w.get("method"),
            duration=w.get("days"),
            target=w.get("effect_pct"),
        )
    start, end, first, asof, final = [stamp(cfg[k]) for k in ("start", "end", "baseline", "as_of", "final_through")]
    launch = stamp(cfg.get("launch") or cfg["start"])
    require(
        first < launch <= start <= end and final <= asof and final >= first and (end - first).days <= 730,
        "Revisa los periodos y el corte definitivo",
    )
    target = cfg.get("target")
    require(target is None or type(target) in (float, int) and 0 < target <= 100, "Objetivo inválido")
    units = {}
    for row in records(folder / "pages.csv", ["page", "group"]):
        key = row["page"]
        require(
            key.strip() and key == key.strip() and key not in units and len(key) <= 4096, "Página vacía o duplicada"
        )
        require(row["group"] in ("treatment", "control", "observed"), "Grupo desconocido")
        changes, issues = checks(row, launch, asof)
        if mode in ("paired", "groups"):
            required = cfg.get("fields", ["title"])
            require(
                isinstance(required, list)
                and required
                and all(x in ("title", "description", "h1", "canonical", "indexable") for x in required),
                "Indica los campos a comprobar",
            )
            if not row.get("checked_on") or not launch <= stamp(row["checked_on"]) <= end:
                issues.append("Sin verificar")
            if not row.get("last_crawl") or stamp(row["last_crawl"]) > end:
                issues.append("Rastreo pendiente")
            if any(not row.get(f + "_" + k) for f in required for k in ("before", "current")) or (
                row["group"] == "treatment"
                and (
                    not all(row.get(f + "_expected") for f in required)
                    or not any(row.get(f + "_before") != row[f + "_expected"] for f in required)
                )
            ):
                issues.append("Sin verificar")
            issues = list(dict.fromkeys(issues))
        units[key] = dict(
            page=key,
            group=row["group"],
            pair=row.get("pair", ""),
            changes=changes,
            issues=issues,
            http=row.get("http_status", ""),
            checked=row.get("checked_on", ""),
            crawl=row.get("last_crawl", ""),
            missing=0,
        )
    require(0 < len(units) <= 50000, "Se necesitan entre 1 y 50.000 páginas")
    controlled = mode in ("groups", "paired")
    groups = ["treatment", "control"] if controlled else ["observed"]
    require(set(r["group"] for r in units.values()) == set(groups), "Los grupos no encajan con el diseño")
    if mode == "paired":
        c = Counter((r["pair"], r["group"]) for r in units.values())
        require(
            all(p and n == 1 and all(c[p, g] == 1 for g in groups) for (p, _), n in c.items()),
            "Se necesita un control y un tratamiento por pareja",
        )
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
    total = (end - start).days + 1
    phase = (
        "Histórico"
        if mode == "history"
        else "Pendiente"
        if asof < start
        else "En curso"
        if asof < end
        else "Esperando datos"
        if final < end
        else "Cerrado"
    )
    issues = Counter(reason for r in units.values() for reason in r["issues"])
    blockers = []
    if mode != "paired" or cfg.get("method") != "paired_did":
        blockers.append("Diseño descriptivo o método sin estimador compatible.")
    if phase != "Cerrado":
        blockers.append("No se ha completado el periodo de evaluación.")
    if issues:
        blockers.append("Hay huecos o incidencias pendientes.")
    if w and (
        w.get("delay_days") != (start - launch).days
        or cfg.get("plan_checked") is not True
        or w.get("method") != cfg.get("method")
        or w.get("days") != total
        or w.get("effect_pct") != target
        or series[0]["count"] > w["max_treated_pages"]
    ):
        blockers.append("El reparto o los parámetros difieren de la planificación.")
    if not all(
        cfg.get(k) is True for k in ("approved", "randomized", "verified", "independent", "fixed_end", "aa_checked")
    ):
        blockers.append("Falta validar el protocolo, las fuentes o la asignación.")
    if not cfg.get("owner") or not cfg.get("rollback") or not cfg.get("harm_thresholds"):
        blockers.append("Falta responsable, regla de daño o plan de reversión.")
    if not cfg.get("frozen_on") or stamp(cfg["frozen_on"]) >= launch:
        blockers.append("Sin registro del diseño anterior al despliegue.")
    harm = cfg.get("harm_thresholds")
    require(harm is None or isinstance(harm, str), "La regla de daño debe ser texto")
    if cfg.get("harm_reviewed_through") != str(end) or final < end:
        blockers.append("Revisión manual de daño pendiente al cierre.")
    result = None
    if not blockers:
        result = estimate(units, pre, post, days)
        if not result:
            blockers.append("Se requieren 30 parejas como mínimo, referencia positiva y variación.")
    events = cfg.get("events", [])
    require(
        isinstance(events, list)
        and all(isinstance(e, list) and len(e) == 2 and isinstance(e[1], str) and stamp(e[0]) <= asof for e in events),
        "Revisa los eventos",
    )
    return dict(
        name=name,
        harm=harm,
        harm_checked=cfg.get("harm_reviewed_through") == str(end) and final >= end,
        synthetic=cfg.get("synthetic") is True,
        thresholds=thresholds,
        mode=mode,
        phase=phase,
        method=cfg.get("method", mode),
        start=str(start),
        launch=str(launch),
        end=str(end),
        first=str(first),
        asof=str(asof),
        final=str(final),
        target=target,
        total=total,
        elapsed=max(0, min(total, (asof - start).days + 1)),
        dates=list(map(str, dates)),
        split=split,
        days=days,
        series=series,
        impressions=impressions,
        pages=list(units.values()),
        issues=issues,
        missing=missing,
        expected=len(units) * len(dates),
        events=sorted(events, reverse=True),
        result=result,
        blockers=blockers,
    )


def decide(t):
    if t["mode"] == "draft":
        return "Completa el reparto y confirma el protocolo antes de empezar."
    if t["mode"] == "history":
        return "Usa esta serie como referencia descriptiva. No permite atribuir cambios."
    if t["issues"]:
        return "Revisa las incidencias sin eliminar páginas. Deja en pausa la decisión de ampliar."
    if t["phase"] != "Cerrado":
        return "Mantén el reparto y espera a tener datos definitivos hasta el cierre."
    r = t["result"]
    if not r:
        return "No amplíes basándote en esta comparación. Revisa las condiciones del diseño."
    if r["upper"] < 0:
        return "Investiga la caída y revisa el plan de reversión con el responsable."
    if r["lower"] <= 0:
        return "Resultado inconcluso. Conserva el control y replantea la siguiente prueba."
    if t["target"] and r["lower"] > t["target"]:
        return "Valora ampliar por fases tras revisar las métricas de negocio."
    return "Hay señal positiva. Confirma su relevancia para el negocio antes de ampliar."


def generate(root, out, notes=None):
    tests = [
        dict(build(f), news=(notes or {}).get(f.name, ""))
        for f in sorted(root.iterdir())
        if (f / "experiment.json").is_file()
    ]
    require(tests, "No se han encontrado experimentos")
    for test in tests:
        test["advice"] = decide(test)
    payload = json.dumps(tests, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    template = (ASSETS / "panel.html").read_text(encoding="utf-8")
    page = template.replace("/*CSS*/", (ASSETS / "style.css").read_text()).replace("/*DATA*/", payload)
    require(out.suffix == ".html", "Elige un destino .html")
    write(out, page)
    return tests


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Panel de experimentos SEO")
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--check", action="store_true", help="Código 2 si se activa una alerta de páginas")
    parser.add_argument("--import-plan", action="store_true")
    args = parser.parse_args()
    try:
        if args.import_plan:
            ingest(args.source, args.destination)
        else:
            tests = generate(args.source, args.destination)
            alerts = sum(
                any(count >= x["thresholds"].get(key, 1) for key, count in x.get("issues", {}).items()) for x in tests
            )
            print("Experimentos:", len(tests), "Con avisos:", alerts)
            if args.check and alerts:
                raise SystemExit(2)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, csv.Error, OverflowError) as err:
        parser.exit(
            1, "Revisa los ficheros locales. " + (str(err) if isinstance(err, ValidationError) else type(err).__name__)
        )
