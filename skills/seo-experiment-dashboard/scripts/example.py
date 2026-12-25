"""Generate fictional data in a new directory. No network or credentials."""

import argparse
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path
from dashboard import generate, write


def example(root):
    root.mkdir(exist_ok=False, parents=True, mode=0o700)
    for j, name in enumerate(("Titles de las categorías", "Titles de producto", "Titles del blog")):
        rng = random.Random(72 + j)
        d = root / str(j)
        d.mkdir()
        start = date(2026, 6, 1) - timedelta(days=j * 35)
        day = lambda i: (start + timedelta(days=i)).isoformat()
        stop = 13 if not j else 27
        cfg = dict(
            name=name,
            synthetic=True,
            mode="paired",
            method="paired_did",
            target=5,
            baseline=day(-42),
            start=day(0),
            end=day(27),
            as_of=day(15 if not j else 29),
            final_through=day(stop),
            frozen_on=day(-1),
            owner="Demo",
            approved=True,
            aa_checked=True,
            harm_reviewed_through=day(stop),
            independent=True,
            verified=True,
            randomized=True,
            fixed_end=True,
            rollback="Restaurar el original",
            harm_thresholds="Revisar si hay caídas del 20 %",
            events=[[day(-1), "Se registra el reparto de páginas"]],
        )
        if not j:
            cfg["events"].append([day(11), "Se modifica un title en el control"])
        write(d / "experiment.json", json.dumps(cfg, ensure_ascii=False))
        with (d / "pages.csv").open("w", newline="") as pages, (d / "daily.csv").open("w", newline="") as daily:
            p, r = csv.writer(pages), csv.writer(daily)
            p.writerow(
                ["page", "group", "pair", "title_before", "title_expected", "title_current", "last_crawl", "checked_on"]
            )
            r.writerow(["date", "page", "clicks", "impressions"])
            for k in range(80):
                page = "/categoria/" + str(k + 1)
                old = "Categoría " + str(k + 1)
                title = old + " · Colección" if not k % 2 else old
                observed = title + " en oferta" if k == 1 and not j else title
                p.writerow(
                    [
                        page,
                        "control" if k % 2 else "treatment",
                        k // 2 + 1,
                        old,
                        title,
                        observed,
                        day(-1 if not j and k >= 68 and k % 2 == 0 else 6),
                        day(stop),
                    ]
                )
                for i in range(-42, stop + 1):
                    avg = 45 + (k // 2) % 12 + (-8 if i % 7 > 4 else 3)
                    lift = [0.04, 0.086, 0.005][j] if i >= 0 and not k % 2 else 0
                    clicks = max(0, round(rng.gauss(avg * (1 + lift), 7)))
                    r.writerow([day(i), page, clicks, round(avg * 25 + rng.random() * 150)])
    generate(root, root / "demo.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    example(parser.parse_args().destination)
