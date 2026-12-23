"""Adapter for an already authorized, read-only Search Analytics query function."""
import csv
from datetime import timedelta
import math


def collect(query, start, blocks, output, filters=()):
    """Call query(body) for one fixed property. Discard partial files on any error."""
    if blocks not in (1, 2):
        raise ValueError("Se necesita uno o dos bloques")
    writer = csv.writer(output)
    writer.writerow(["date", "page", "clicks"])
    for offset in range(84 * blocks):
        day = (start + timedelta(days=offset)).isoformat()
        seen = set()
        for cursor in (0, 25000):
            body = dict(startDate=day, endDate=day, dimensions=["date", "page"],
                        type="web", dataState="final", aggregationType="byPage",
                        rowLimit=25000, startRow=cursor)
            if filters:
                body["dimensionFilterGroups"] = [dict(filters=list(filters))]
            response = query(body)
            if not isinstance(response, dict) or "error" in response:
                raise ValueError("Error de Search Console")
            rows = response.get("rows", [])
            if not isinstance(rows, list) or len(rows) > 25000:
                raise ValueError("Respuesta inválida")
            for row in rows:
                keys = row.get("keys") if isinstance(row, dict) else None
                if not isinstance(keys, list) or len(keys) != 2 or keys[0] != day:
                    raise ValueError("Revisa las dimensiones y la fecha")
                page, clicks = keys[1], row.get("clicks")
                if (not isinstance(page, str) or not page.startswith(("https://", "http://"))
                        or page in seen or type(clicks) not in (int, float)
                        or not 0 <= clicks < 10**9 or math.floor(clicks) != clicks):
                    raise ValueError("Revisa duplicados, páginas y clics")
                seen.add(page)
                writer.writerow([day, page, int(clicks)])
            if len(rows) < 25000:
                break
        else:
            raise ValueError("Posible recorte al alcanzar el límite diario")
        if not seen:
            raise ValueError("Falta un día completo")
