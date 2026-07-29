"""Normalisation des noms (casse et espaces) avant pseudonymisation M2."""
from __future__ import annotations


def normalize_name(value) -> str | None:
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text or None
