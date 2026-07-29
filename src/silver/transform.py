"""M3 — transform : bronze.*_raw → silver.* (mapping + parse + anonymisation + dédup).

Chaîne, par source :
  1. mapping des colonnes vers les noms canoniques + **coalesce** des variantes
     (Numero/NUMERO/Telephone/Tel → une seule colonne telephone) ;
  2. retrait des lignes de total (avant anonymisation) ;
  3. parsing des dates (convention inférée par fichier) et des montants ;
  4. anonymisation (pseudonymisation des noms/téléphones clients) ;
  5. déduplication sur clé métier ;
  6. (caisse) dépivotage : la catégorie est déduite de la colonne du montant.
Idempotent : silver.* est reconstruit (if_exists='replace').
"""
from __future__ import annotations

import os

import pandas as pd
import yaml
from loguru import logger

from src.anonymize.pseudonymize import normalize_column, pseudonymize
from src.db import get_engine

from .dedup import deduplicate, drop_total_rows
from .parsers.amounts import parse_montant
from .parsers.dates import parse_dates
from .parsers.phones import normalize_phone

_MAPPING_PATH = os.path.join(os.path.dirname(__file__), "column_mapping.yaml")
_TRACE = ["source_file", "sheet_name", "source_row", "file_hash", "ingested_at"]

DATE_COLS = {
    "prospection": ["date", "dates_voyage", "date_rdv", "maj"],
    "ventes": ["date"],
    "caisse": ["date"],
}
AMOUNT_COLS = {
    "prospection": ["dv"],
    "ventes": ["tarif_sans_dv", "tarif_avec_dv", "commission",
               "commission_iata", "frais_emission", "ca_de_ventes"],
}
CAISSE_CATEGORIES = ["depenses", "versement_bancaire", "virement_iata",
                     "salaire", "sorties_promoteurs", "approvisionnement_caisse"]
TEXT_TOTAL_COLS = ["nom_prenom", "motif"]
BUSINESS_KEY = {
    "prospection": ["date", "nom_prenom", "destination", "dv"],
    "ventes": ["numero_billet"],
    "caisse": ["date", "motif", "categorie_sortie", "montant"],
}


def _load_mapping() -> dict:
    with open(_MAPPING_PATH, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _coalesce(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    """Première valeur non vide parmi des colonnes-variantes, ligne par ligne."""
    result = pd.Series([None] * len(df), index=df.index, dtype="object")
    for col in cols:
        empty = result.isna() | (result.astype(str).str.strip() == "")
        result = result.mask(empty, df[col])
    return result


def apply_mapping(df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    """Renomme vers les noms canoniques en fusionnant les variantes d'une même colonne.

    Une colonne inconnue (hors traçabilité) déclenche une erreur explicite — on veut
    être prévenu d'une nouveauté de schéma, pas l'ignorer silencieusement.
    """
    groups: dict[str, list[str]] = {}
    unknown = []
    for col in df.columns:
        if col in _TRACE:
            continue
        canonical = mapping.get(normalize_column(col))
        if canonical is None:
            unknown.append(col)
        else:
            groups.setdefault(canonical, []).append(col)
    if unknown:
        raise ValueError(f"Colonnes inconnues (non mappées) : {sorted(unknown)}")

    out = pd.DataFrame(index=df.index)
    for canonical, cols in groups.items():
        out[canonical] = _coalesce(df, cols) if len(cols) > 1 else df[cols[0]].to_numpy()
    for trace in _TRACE:
        if trace in df.columns:
            out[trace] = df[trace].to_numpy()
    return out


def _parse_date_columns(df: pd.DataFrame, source: str, report: dict) -> pd.DataFrame:
    for col in DATE_COLS.get(source, []):
        if col not in df.columns:
            continue
        pieces, illisibles, total = [], 0, 0
        for source_file, group in df.groupby("source_file", sort=False):
            parsed, rap = parse_dates(group[col], column=f"{source_file}:{col}")
            pieces.append(parsed)
            illisibles += rap["n_illisibles"]
            total += rap["n_total"]
        df[col] = pd.concat(pieces).sort_index()
        report["dates"][col] = {"n_illisibles": illisibles, "n_total": total}
    return df


def _parse_amount_columns(df: pd.DataFrame, cols: list[str], report: dict) -> pd.DataFrame:
    for col in cols:
        if col not in df.columns:
            continue
        parsed = df[col].map(parse_montant)
        non_vide = df[col].notna() & (df[col].astype(str).str.strip() != "")
        report["montants"][col] = int((parsed.isna() & non_vide).sum())
        df[col] = parsed
    return df


def _anonymize(df: pd.DataFrame) -> pd.DataFrame:
    if "nom_prenom" in df.columns:
        df["nom_prenom"] = df["nom_prenom"].map(lambda v: pseudonymize(v, "name"))
    if "telephone" in df.columns:
        df["telephone"] = df["telephone"].map(lambda v: pseudonymize(normalize_phone(v), "phone"))
    return df


def _transform_generic(df: pd.DataFrame, source: str, report: dict) -> pd.DataFrame:
    df, report["totaux_retires"] = drop_total_rows(
        df, [c for c in TEXT_TOTAL_COLS if c in df.columns]
    )
    df = _parse_date_columns(df, source, report)
    df = _parse_amount_columns(df, AMOUNT_COLS.get(source, []), report)
    df = _anonymize(df)
    df, report["doublons_retires"] = deduplicate(df, BUSINESS_KEY.get(source, []))
    return df


def _transform_caisse(df: pd.DataFrame, report: dict) -> pd.DataFrame:
    df, report["totaux_retires"] = drop_total_rows(
        df, [c for c in TEXT_TOTAL_COLS if c in df.columns]
    )
    id_cols = [c for c in (["date", "motif"] + _TRACE) if c in df.columns]
    value_cols = [c for c in CAISSE_CATEGORIES if c in df.columns]
    melted = df.melt(
        id_vars=id_cols, value_vars=value_cols,
        var_name="categorie_sortie", value_name="montant",
    )
    non_vide = melted["montant"].notna() & (melted["montant"].astype(str).str.strip() != "")
    melted = melted[non_vide].reset_index(drop=True)

    melted = _parse_date_columns(melted, "caisse", report)
    parsed = melted["montant"].map(parse_montant)
    report["montants"]["montant"] = int(parsed.isna().sum())
    melted["montant"] = parsed
    melted, report["doublons_retires"] = deduplicate(melted, BUSINESS_KEY["caisse"])
    return melted


def transform_source(engine, source: str) -> dict:
    df = pd.read_sql_table(f"{source}_raw", engine, schema="bronze")
    report = {
        "source": source, "lignes_entrantes": int(len(df)),
        "totaux_retires": 0, "doublons_retires": 0, "dates": {}, "montants": {},
    }
    df = apply_mapping(df, _load_mapping()[source])
    if source == "caisse":
        df = _transform_caisse(df, report)
    else:
        df = _transform_generic(df, source, report)

    df.to_sql(source, engine, schema="silver", if_exists="replace", index=False)
    report["lignes_valides"] = int(len(df))
    report["lignes_rejetees"] = report["lignes_entrantes"] - report["lignes_valides"]
    logger.info(
        "silver.{} : {} → {} lignes (−{} totaux, −{} doublons)",
        source, report["lignes_entrantes"], report["lignes_valides"],
        report["totaux_retires"], report["doublons_retires"],
    )
    return report


def run() -> dict:
    engine = get_engine()
    sources = ("prospection", "ventes", "caisse")
    return {source: transform_source(engine, source) for source in sources}


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2, default=str, ensure_ascii=False))
