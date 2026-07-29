"""Déduplication et retrait des lignes de total/sous-total (M3).

- `drop_total_rows` : écarte les lignes parasites `SOUS TOTAL` (prospection) et
  `GRAND TOTAL XAF` (ventes). À appliquer AVANT l'anonymisation (sinon le marqueur,
  situé dans la colonne des noms, serait pseudonymisé et deviendrait indétectable).
- `deduplicate` : sur une clé métier, garde la dernière occurrence (ex. un prospect
  réapparaissant avec un statut mis à jour vers « visa ok »).
"""
from __future__ import annotations

import pandas as pd

_TOTAL_MARKERS = {"sous total", "sous-total", "grand total", "grand total xaf", "total"}


def _is_total_row(row: pd.Series, columns) -> bool:
    for col in columns:
        value = row.get(col)
        if value is not None and str(value).strip().lower() in _TOTAL_MARKERS:
            return True
    return False


def drop_total_rows(df: pd.DataFrame, search_columns=None) -> tuple[pd.DataFrame, int]:
    """Retire les lignes de total/sous-total. Retourne (df nettoyé, nb retirées)."""
    if df.empty:
        return df.copy(), 0
    columns = list(search_columns) if search_columns is not None else list(df.columns)
    is_total = df.apply(lambda row: _is_total_row(row, columns), axis=1)
    return df[~is_total].copy(), int(is_total.sum())


def deduplicate(df: pd.DataFrame, business_key) -> tuple[pd.DataFrame, int]:
    """Déduplique sur la clé métier (garde la dernière). Retourne (df, nb doublons retirés)."""
    key = [k for k in business_key if k in df.columns]
    if not key or df.empty:
        return df.copy(), 0
    before = len(df)
    out = df.drop_duplicates(subset=key, keep="last").copy()
    return out, before - len(out)
