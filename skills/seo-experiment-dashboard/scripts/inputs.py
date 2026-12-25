import csv
import json
import os
import tempfile
from collections import Counter
from datetime import date, timedelta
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



def cohort(folder, cfg, mode, launch, asof, end):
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
    return units, groups
