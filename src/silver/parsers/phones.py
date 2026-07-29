"""Normalisation des numéros de téléphone (avant pseudonymisation M2).

Les numéros arrivent avec ou sans espaces (`6 52 13 12 44` / `652131244`) :
on ne garde que les chiffres, pour qu'un même numéro donne toujours la même valeur.
"""
from __future__ import annotations

import re


def normalize_phone(value) -> str | None:
    if value is None:
        return None
    digits = re.sub(r"\D", "", str(value))
    return digits or None
