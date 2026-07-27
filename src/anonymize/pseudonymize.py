"""Pseudonymisation déterministe (HMAC-SHA256) des données personnelles.

Déterministe : le même nom (aux variantes de casse et d'espaces près) donne
toujours le même code, ex. `CLI_a3f9c1b2e4` — indispensable pour rapprocher un
prospect de sa vente. La clé secrète vit dans .env (`PSEUDONYMIZATION_KEY`),
n'est jamais versionnée, et doit rester stable dans le temps.

Concerne les **clients** (noms, téléphones). PAS les **agents** : donnée
professionnelle interne (validation écrite de la direction requise avant de la
pseudonymiser — voir plan M2).
"""
from __future__ import annotations

import hashlib
import hmac
import re
import unicodedata

import pandas as pd

from src.config import get_settings

# Colonnes sensibles, par nom normalisé — variantes observées au profilage (M1).
NAME_COLUMNS = {"nom et prenom", "noms"}
PHONE_COLUMNS = {"numero", "telephone", "tel"}

_PREFIX = {"name": "CLI", "phone": "TEL"}


def _strip_accents_lower(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.strip().lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def normalize_column(name: str) -> str:
    """Nom de colonne normalisé (minuscule, sans accents, espaces réduits)."""
    return " ".join(_strip_accents_lower(str(name)).split())


def _normalize_name(value: str) -> str:
    return " ".join(_strip_accents_lower(value).split())


def _normalize_phone(value: str) -> str:
    return re.sub(r"\D", "", value)


def _is_empty(value) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    return str(value).strip() == ""


def pseudonymize(value, kind: str = "name", length: int = 12) -> str | None:
    """Code pseudonyme déterministe (ex. `CLI_a3f9c1b2e4`), ou None si valeur vide.

    `kind` : "name" (préfixe CLI) ou "phone" (préfixe TEL, chiffres seuls).
    `length` : longueur du hex tronqué (12 = 48 bits : collisions négligeables
    à l'échelle d'une agence).
    """
    if _is_empty(value):
        return None
    normalizer = _normalize_phone if kind == "phone" else _normalize_name
    normalized = normalizer(str(value))
    if not normalized:
        return None
    key = get_settings().pseudonymization_key.encode()
    digest = hmac.new(key, normalized.encode(), hashlib.sha256).hexdigest()[:length]
    return f"{_PREFIX[kind]}_{digest}"


def anonymize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Retourne une copie où les colonnes sensibles sont remplacées par leur pseudonyme.

    Les colonnes non sensibles (dont `Agent`) sont laissées intactes.
    """
    out = df.copy()
    for col in out.columns:
        norm = normalize_column(col)
        if norm in NAME_COLUMNS:
            out[col] = out[col].map(lambda v: pseudonymize(v, "name"))
        elif norm in PHONE_COLUMNS:
            out[col] = out[col].map(lambda v: pseudonymize(v, "phone"))
    return out
