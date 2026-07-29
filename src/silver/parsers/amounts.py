"""Nettoyage des montants hétérogènes.

Gère les encodages réels observés (colonne DV de prospection, montants de ventes) :
entiers, notation `K`/`M` (73K, 2M), additions (`175K+5K` → 180000), séparateurs
de milliers (`1.500.000`, `20 000`), et placeholders (`!!!!`, `-`, vide).

Principe (plan M3) : on tokenise, on applique les multiplicateurs, on somme. Toute
valeur non interprétable renvoie None — à **compter**, jamais à deviner silencieusement.
"""
from __future__ import annotations

import math
import re

_PLACEHOLDERS = {"", "-", "—", "–", "!!!!", "N/A", "NA", "NAN", "RAS", "?", "NEANT", "NÉANT"}

# un nombre (avec séparateurs de milliers éventuels) suivi d'un multiplicateur K/M
_TOKEN_RE = re.compile(r"^(\d[\d .,]*)\s*([KM]?)$")


def _parse_token(token: str) -> float | None:
    match = _TOKEN_RE.match(token)
    if not match:
        return None
    number, suffix = match.group(1), match.group(2)
    digits = number.replace(" ", "").replace(".", "").replace(",", "")
    if not digits.isdigit():
        return None
    value = float(digits)
    if suffix == "K":
        value *= 1_000
    elif suffix == "M":
        value *= 1_000_000
    return value


def parse_montant(value) -> float | None:
    """Convertit un montant en float, ou None si non interprétable."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return None if (isinstance(value, float) and math.isnan(value)) else float(value)

    text = str(value).strip().upper()
    if text in _PLACEHOLDERS:
        return None

    tokens = [t.strip() for t in text.split("+") if t.strip()]
    if not tokens:
        return None

    total = 0.0
    for token in tokens:
        parsed = _parse_token(token)
        if parsed is None:
            return None  # une seule partie illisible => montant entier non interprétable
        total += parsed
    return total
