"""Generate an offline dashboard from a directory of local experiment records."""

import argparse
import csv
import json
import base64
import hashlib
from inputs import SCHEMA, DAY, ValidationError, ingest, read, records, require, stamp, validate_plan, write
from experiment import build
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"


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
    def assets(names):
        return "\n".join((ASSETS / file).read_text(encoding="utf-8") for file in names.split())
    js = assets("state.js overview.js summary.js chart.js pages.js review.js controls.js")
    digest = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    css = assets("style.css results.css theme.css layout.css")
    page = assets("panel.html").replace("/*CSS*/", css).replace("/*HASH*/", digest).replace("/*JS*/", js).replace("/*DATA*/", payload)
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
