"""Command-line interface for a paired statistical simulation.

Inputs are synthetic observations or a stream of daily click counts.
Only aggregate estimates are reported. Reproducibility metadata is optional.
"""
import argparse
import csv
import hashlib
import json
import platform
import sys
from datetime import date, timedelta

import numpy as np

from daily import read_daily
from design import plan, SEED, audit, compare


def input_rows(stream, digest):
    for line in stream:
        if len(line) > 4096:
            raise ValueError("Fila de más de 4096 caracteres")
        if digest is not None:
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
    parser = argparse.ArgumentParser(description="Simula un test SEO por pares de páginas.", allow_abbrev=False)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--audit", action="store_true", help="Solo cobertura y viabilidad")
    modes.add_argument("--compare", nargs="+", type=int, help="Otras mejoras relativas en porcentaje")
    parser.add_argument("--demo", action="store_true", help="Usa una cohorte ficticia reproducible")
    parser.add_argument("csv", nargs="?", choices=["-"], help="Usa - para leer el CSV por entrada estándar")
    parser.add_argument("--start", required=True, help="Primer día del histórico, AAAA-MM-DD")
    parser.add_argument("--blocks", type=int, choices=[1, 2], default=2)
    parser.add_argument("--effect", type=int, default=5, help="Aumento relativo de clics en porcentaje")
    parser.add_argument("--delay", type=int, default=0, help="Días iniciales sin efecto")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--explore-missing", action="store_true",
                        help="Sensibilidad exploratoria con ceros en los días posteriores ausentes")
    parser.add_argument("--provenance", action="store_true",
                        help="Incluye inicio y huella del CSV normalizado en el informe privado")
    args = parser.parse_args()
    if args.demo == bool(args.csv):
        parser.error("Indica un CSV o --demo")
    if args.demo and (args.start != "2024-01-01" or args.blocks != 2):
        parser.error("El ejemplo requiere --start 2024-01-01 y dos bloques")
    digest = hashlib.sha256() if args.provenance else None
    try:
        try:
            start = date.fromisoformat(args.start)
            if args.start != start.isoformat():
                raise ValueError
        except ValueError:
            raise ValueError("Inicio inválido, usa AAAA-MM-DD") from None
        if args.demo:
            matrix = read_daily(input_rows(demo_rows(), digest), start, args.blocks)
        else:
            lines = iter(lambda: sys.stdin.readline(4097), "")
            matrix = read_daily(input_rows(lines, digest), start, args.blocks)
        if args.explore_missing and (args.audit or args.compare):
            parser.error("Separa la sensibilidad exploratoria del diagnóstico y la comparación")
        if args.audit:
            result = audit(matrix)
        elif args.compare:
            result = compare(matrix, args.effect, args.compare, args.delay, args.seed)
        else:
            result = plan(matrix, args.effect, args.delay, args.seed, args.explore_missing)
    except (OSError, UnicodeError, csv.Error):
        parser.error("No se pudo leer el CSV local en UTF-8")
    except ValueError as exc:
        parser.error(str(exc))
    result["synthetic"] = args.demo
    result["python"] = platform.python_version()
    if digest is not None:
        result.update(start=start.isoformat(), csv_utf8_sha256=digest.hexdigest())
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
