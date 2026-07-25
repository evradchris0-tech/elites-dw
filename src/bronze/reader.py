"""Lecture d'une feuille en table Bronze, à partir de l'en-tête détecté.

Principe Bronze : aucune correction, tout ramené en texte, noms de colonnes
d'origine conservés (la dérive de schéma est résolue plus tard, en Silver).
Chaque ligne garde son `source_row` (numéro de ligne Excel d'origine).
"""
from __future__ import annotations

import pandas as pd

from .header_detection import detect_header


def _sheet_rows(ws) -> list[list]:
    return [list(row) for row in ws.iter_rows(values_only=True)]


def _header_width(header: list, start_idx: int) -> int:
    """Nombre de colonnes d'en-tête contiguës non vides à partir de start_idx (0-based)."""
    width = 0
    for j in range(start_idx, len(header)):
        if str(header[j] or "").strip() == "":
            break
        width += 1
    return width


def read_sheet(ws) -> pd.DataFrame:
    """Lit une feuille en DataFrame texte : colonnes d'origine + `source_row`.

    Les lignes entièrement vides dans la plage de données sont ignorées (ce ne
    sont pas des enregistrements) ; les lignes de total/sous-total sont, elles,
    conservées telles quelles (Bronze est fidèle ; leur retrait est un choix Silver).
    """
    rows = _sheet_rows(ws)
    if not rows:
        return pd.DataFrame()
    header_row, start_col = detect_header(rows)          # base 1
    hi, si = header_row - 1, start_col - 1               # base 0
    header = rows[hi]
    width = _header_width(header, si)
    columns = [str(header[si + k]).strip() for k in range(width)]

    records = []
    for r in range(hi + 1, len(rows)):
        raw = rows[r][si:si + width]
        cells = (list(raw) + [None] * width)[:width]     # pad si ligne plus courte
        if all(c is None or str(c).strip() == "" for c in cells):
            continue
        values = [None if c is None else str(c) for c in cells]
        record = dict(zip(columns, values, strict=True))
        record["source_row"] = r + 1                     # base 1 (Excel)
        records.append(record)
    return pd.DataFrame.from_records(records, columns=columns + ["source_row"])
