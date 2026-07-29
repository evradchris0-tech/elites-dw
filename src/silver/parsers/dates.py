"""Normalisation des dates hétérogènes, avec inférence de convention par colonne.

Problème : `03/04/2025` est ambigu (3 avril ou 4 mars ?). Stratégie du plan :
pour une colonne de dates d'un fichier donné, on cherche d'abord les valeurs non
ambiguës (un champ > 12) pour **inférer la convention du fichier**, puis on
l'applique à toute la colonne. Si rien ne tranche, on applique la convention par
défaut et on **journalise un avertissement**. Le nombre de valeurs illisibles est
un indicateur du rapport qualité (M4).

Gère aussi : vraies dates Excel (`2024-01-04 00:00:00`), format US (`MM/JJ/AA`),
et les coquilles (année à 5 chiffres, ex. `29/04/20258`) → illisible.
"""
from __future__ import annotations

import re

import pandas as pd
from dateutil import parser as _dateutil
from loguru import logger

# jour/mois en 1-2 chiffres, année en 2-4 chiffres (une année à 5 chiffres = coquille)
_DMY_RE = re.compile(r"^\s*(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})\s*$")
# date ISO / vraie date Excel (AAAA-MM-JJ…) : non ambiguë, à ne PAS soumettre à dayfirst
_ISO_PREFIX_RE = re.compile(r"^\d{4}-\d{1,2}-\d{1,2}")


def _first_two_fields(text: str) -> tuple[int, int] | None:
    match = _DMY_RE.match(text)
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2))


def infer_dayfirst(values, default: bool = True) -> tuple[bool, str]:
    """Infère l'ordre jour/mois à partir des valeurs non ambiguës (un champ > 12)."""
    day_first = month_first = 0
    for value in values:
        if value is None:
            continue
        parts = _first_two_fields(str(value))
        if parts is None:
            continue
        first, second = parts
        if first > 12 and second <= 12:
            day_first += 1          # 1er champ = jour → JJ/MM
        elif second > 12 and first <= 12:
            month_first += 1        # 2e champ = jour → MM/JJ (US)
    if day_first and not month_first:
        return True, "jour/mois (inféré)"
    if month_first and not day_first:
        return False, "mois/jour (inféré)"
    if day_first and month_first:
        return default, "conflit → défaut"
    return default, "indéterminé → défaut"


def _parse_one(value, dayfirst: bool):
    """Parse une valeur en datetime, ou None si illisible (coquille, texte, vide)."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    # une date ISO (2024-01-04) ne doit pas être soumise à dayfirst, sinon
    # 2024-01-04 serait lu comme le 1er avril. On force alors yearfirst.
    iso = bool(_ISO_PREFIX_RE.match(text))
    try:
        return _dateutil.parse(text, dayfirst=(False if iso else dayfirst), yearfirst=iso)
    except (ValueError, OverflowError, TypeError):
        return None  # année hors bornes (ex. 20258), texte libre, etc.


def parse_dates(values, default_dayfirst: bool = True, column: str = "") -> tuple[pd.Series, dict]:
    """Parse une colonne de dates ; retourne (série datetime, rapport qualité).

    rapport : {convention, n_total (non vides), n_valides, n_illisibles}.
    """
    # préserver l'index d'entrée (essentiel quand transform.py parse par groupe/fichier)
    if isinstance(values, pd.Series):
        series = values.astype("object")
    else:
        series = pd.Series(list(values), dtype="object")
    dayfirst, convention = infer_dayfirst(series, default_dayfirst)
    # parsing élément par élément (robuste aux formats mélangés), puis coercition finale
    # en datetime64 (met à NaT ce qui dépasse les bornes de pandas)
    parsed = pd.to_datetime(
        [_parse_one(v, dayfirst) for v in series], errors="coerce"
    )
    parsed = pd.Series(parsed, index=series.index)

    non_vide = series.notna() & (series.astype(str).str.strip() != "")
    n_illisibles = int((parsed.isna() & non_vide).sum())
    if "défaut" in convention:
        logger.warning(
            "Dates colonne {!r} : {} — {} valeur(s) illisible(s)", column, convention, n_illisibles
        )
    rapport = {
        "convention": convention,
        "n_total": int(non_vide.sum()),
        "n_valides": int(parsed.notna().sum()),
        "n_illisibles": n_illisibles,
    }
    return parsed, rapport
