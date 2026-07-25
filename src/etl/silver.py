"""Couche Silver : harmonisation et nettoyage.

IMPORTANT : les dictionnaires de mapping ci-dessous ne contiennent que les
variantes déjà connues d'après le brief projet. Ils sont volontairement
incomplets — à compléter après le profilage réel des fichiers (étape 6,
notebooks/profilage.ipynb). Ne pas deviner un mapping de colonne non observé.
"""

import logging
import os
import re
import sys

import pandas as pd
from sqlalchemy import text

sys.path.append(os.path.dirname(__file__))
from db import get_engine  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("silver")

# --- Mapping de colonnes : connu -> canonique -------------------------------
# TODO (étape 6) : compléter après profilage de tous les fichiers agents/années.
COLONNES_PROSPECTION = {
    "Numero": "telephone",
    "Telephone": "telephone",
    "MAJ": "mise_a_jour",
    "M.A.J": "mise_a_jour",
    "Mise a jour": "mise_a_jour",
    "Date de RDV": "date_rdv",
    "Date de rendez-vous": "date_rdv",
}

COLONNES_VENTES = {
    # TODO (étape 6) : à compléter après profilage des fichiers de ventes.
}

COLONNES_CAISSE = {
    # TODO (étape 6) : à compléter — dépend du parsing du formulaire à deux blocs.
}


def apply_column_mapping(df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    """Renomme les colonnes connues vers leur nom canonique. Les colonnes
    absentes du mapping sont conservées telles quelles (pas d'invention)."""
    return df.rename(columns=mapping)


# --- Nettoyage des montants --------------------------------------------------
_MONTANT_RE = re.compile(r"^(\d+(?:[.,]\d+)?)\s*K?$")
_PLACEHOLDERS = {"", "!!!!", "N/A", "NA", "-", "NAN"}


def clean_amount(value):
    """Nettoie un montant textuel vers un float, ou None si irrécupérable.
    Gère : '20k'/'20K', additions '20K+10K', placeholders, valeurs pleines ('95300').
    """
    if pd.isna(value):
        return None
    text_value = str(value).strip().upper()
    if text_value in _PLACEHOLDERS:
        return None
    tokens = [t.strip() for t in text_value.split("+") if t.strip()]
    total = 0.0
    valid = False
    for token in tokens:
        match = _MONTANT_RE.match(token)
        if not match:
            continue
        num = float(match.group(1).replace(",", "."))
        if token.endswith("K"):
            num *= 1000
        total += num
        valid = True
    return total if valid else None


# --- Nettoyage des dates -----------------------------------------------------
def normalize_date(series: pd.Series) -> pd.Series:
    """Parse une colonne de dates hétérogènes (jour/mois/année par défaut,
    rattrape les formats US MM/DD restés invalides)."""
    parsed = pd.to_datetime(series, dayfirst=True, errors="coerce")
    still_null = parsed.isna() & series.notna()
    if still_null.any():
        fallback = pd.to_datetime(series[still_null], dayfirst=False, errors="coerce")
        parsed.loc[still_null] = fallback
    return parsed


# --- Rejets -------------------------------------------------------------------
def route_reject(engine, source_table: str, raw_row: dict, motif: str) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO silver.rejets (source_table, raw_data, motif_rejet) "
                "VALUES (:source_table, :raw_data, :motif)"
            ),
            {"source_table": source_table, "raw_data": pd.io.json.dumps(raw_row), "motif": motif},
        )


def _load_bronze(engine, table_name: str) -> pd.DataFrame:
    return pd.read_sql_table(table_name, engine, schema="bronze")


def run_prospection(engine) -> dict:
    df = _load_bronze(engine, "prospection_raw")
    if df.empty:
        logger.warning("bronze.prospection_raw est vide — rien à traiter.")
        return {"lignes_entrantes": 0, "lignes_valides": 0, "lignes_rejetees": 0}

    df = apply_column_mapping(df, COLONNES_PROSPECTION)
    n_in = len(df)

    df = df.drop_duplicates()
    df = df.dropna(how="all")

    if "date" in df.columns:
        df["date"] = normalize_date(df["date"])
    if "date_rdv" in df.columns:
        df["date_rdv"] = normalize_date(df["date_rdv"])

    # TODO (étape 6) : standardiser statuts/destinations/aéroports via tables
    # de correspondance, une fois les valeurs réelles connues.

    df.to_sql("prospection", engine, schema="silver", if_exists="append", index=False)
    n_out = len(df)
    logger.info("Silver prospection : %d lignes entrantes, %d retenues", n_in, n_out)
    return {"lignes_entrantes": n_in, "lignes_valides": n_out, "lignes_rejetees": n_in - n_out}


def run_ventes(engine) -> dict:
    df = _load_bronze(engine, "ventes_raw")
    if df.empty:
        logger.warning("bronze.ventes_raw est vide — rien à traiter.")
        return {"lignes_entrantes": 0, "lignes_valides": 0, "lignes_rejetees": 0}

    df = apply_column_mapping(df, COLONNES_VENTES)
    n_in = len(df)

    df = df.drop_duplicates()
    df = df.dropna(how="all")

    for col in (
        "tarif_sans_dv",
        "tarif_avec_dv",
        "commission",
        "commission_iata",
        "frais_emission",
    ):
        if col in df.columns:
            df[col] = df[col].apply(clean_amount)

    if "date" in df.columns:
        df["date"] = normalize_date(df["date"])

    df.to_sql("ventes", engine, schema="silver", if_exists="append", index=False)
    n_out = len(df)
    logger.info("Silver ventes : %d lignes entrantes, %d retenues", n_in, n_out)
    return {"lignes_entrantes": n_in, "lignes_valides": n_out, "lignes_rejetees": n_in - n_out}


def run_caisse(engine) -> dict:
    # NOTE : à n'exécuter qu'après validation de silver.ventes et silver.prospection
    # (formulaire à deux blocs, cellules fusionnées — parsing traité en dernier).
    df = _load_bronze(engine, "caisse_raw")
    if df.empty:
        logger.warning("bronze.caisse_raw est vide — rien à traiter.")
        return {"lignes_entrantes": 0, "lignes_valides": 0, "lignes_rejetees": 0}

    df = apply_column_mapping(df, COLONNES_CAISSE)
    n_in = len(df)
    df = df.drop_duplicates()
    df = df.dropna(how="all")

    for col in ("montant", "solde_initial", "solde_final"):
        if col in df.columns:
            df[col] = df[col].apply(clean_amount)

    df.to_sql("caisse", engine, schema="silver", if_exists="append", index=False)
    n_out = len(df)
    logger.info("Silver caisse : %d lignes entrantes, %d retenues", n_in, n_out)
    return {"lignes_entrantes": n_in, "lignes_valides": n_out, "lignes_rejetees": n_in - n_out}


def run() -> dict:
    engine = get_engine()
    return {
        "prospection": run_prospection(engine),
        "ventes": run_ventes(engine),
        "caisse": run_caisse(engine),
    }


if __name__ == "__main__":
    print(run())
