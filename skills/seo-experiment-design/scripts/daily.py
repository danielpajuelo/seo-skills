"""Convert a UTF-8 stream of anonymous unit-day counts into a dense panel."""
import csv
from datetime import date
import re

import numpy as np


def bounded_lines(lines):
    """Reject oversized records and input before parsing CSV fields."""
    remaining = 128 * 1024 * 1024
    for line in lines:
        remaining -= len(line)
        if remaining < 0 or len(line) > 256:
            raise ValueError("CSV demasiado grande o fila de más de 256 caracteres")
        yield line


def read_daily(source, start, blocks, block_size=84):
    """Preserve omitted unit-days as -1, even when other units report clicks."""
    reader = csv.reader(bounded_lines(source), strict=True)
    if next(reader, None) != ["date", "unit", "clicks"]:
        raise ValueError("Cabecera requerida: date,unit,clicks")
    panel = {}
    for number, row in enumerate(reader, 2):
        try:
            day, unit, value = row
            stamp = date.fromisoformat(day)
            if day != stamp.isoformat() or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", unit):
                raise ValueError
            if not re.fullmatch(r"[0-9]{1,9}", value):
                raise ValueError
        except ValueError:
            raise ValueError(f"Fecha, ID opaco o clics inválidos en fila {number}") from None
        index = (stamp - start).days
        if not 0 <= index < blocks * block_size:
            raise ValueError(f"Fecha fuera del intervalo en fila {number}")
        if unit not in panel:
            if len(panel) >= 50000:
                raise ValueError("Selecciona una cohorte de hasta 50000 unidades")
            panel[unit] = np.full(blocks * block_size, -1, dtype=np.int64)
        if panel[unit][index] != -1:
            raise ValueError(f"Unidad y fecha duplicadas en fila {number}")
        panel[unit][index] = int(value)
    if not panel:
        raise ValueError("CSV sin observaciones")
    return np.stack([panel[k] for k in sorted(panel)])
