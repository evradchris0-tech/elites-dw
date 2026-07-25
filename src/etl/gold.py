"""Couche Gold : dimensions conformes + faits (Prospection, Vente, Caisse).

La formule du CA n'est pas confirmée par l'agence — voir compute_ca() ci-dessous
et le TODO dans README.md. Ne pas la considérer comme définitive.
"""

import logging
import os
import sys

import pandas as pd

sys.path.append(os.path.dirname(__file__))
from db import get_engine  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("gold")


def compute_ca(row: pd.Series) -> float:
    """TODO : formule non confirmée par l'agence. Hypothèse de travail :
    CA = tarif + DV + commission + commission IATA + frais d'émission.
    Éditer cette fonction une fois la règle validée — ne pas deviner ailleurs."""
    fields = ["tarif_avec_dv", "commission", "commission_iata", "frais_emission"]
    return sum(row.get(f) or 0 for f in fields)


def _upsert_dimension(engine, table: str, id_col: str, values: list[str], value_col: str) -> None:
    """Insère les valeurs distinctes non encore présentes dans une dimension simple."""
    if not values:
        return
    df = pd.DataFrame({value_col: sorted(set(v for v in values if v))})
    if df.empty:
        return
    existing = pd.read_sql_table(table, engine, schema="gold")[value_col].tolist()
    new_values = df[~df[value_col].isin(existing)]
    if not new_values.empty:
        new_values.to_sql(table, engine, schema="gold", if_exists="append", index=False)
        logger.info("Dimension gold.%s : %d nouvelles valeurs", table, len(new_values))


def build_dim_date(engine, dates: pd.Series) -> None:
    dates = pd.to_datetime(dates.dropna().unique())
    if len(dates) == 0:
        return
    rows = []
    for d in dates:
        rows.append(
            {
                "date_id": int(d.strftime("%Y%m%d")),
                "date_complete": d.date(),
                "annee": d.year,
                "mois": d.month,
                "mois_nom": d.strftime("%B"),
                "trimestre": (d.month - 1) // 3 + 1,
                "jour": d.day,
                "jour_semaine": d.strftime("%A"),
            }
        )
    df = pd.DataFrame(rows)
    existing_ids = pd.read_sql_table("dim_date", engine, schema="gold")["date_id"].tolist()
    df = df[~df["date_id"].isin(existing_ids)]
    if not df.empty:
        df.to_sql("dim_date", engine, schema="gold", if_exists="append", index=False)
        logger.info("dim_date : %d nouvelles dates", len(df))


def run() -> dict:
    engine = get_engine()
    summary = {}

    ventes = (
        pd.read_sql_table("ventes", engine, schema="silver")
        if _table_exists(engine, "silver", "ventes")
        else pd.DataFrame()
    )
    prospection = (
        pd.read_sql_table("prospection", engine, schema="silver")
        if _table_exists(engine, "silver", "prospection")
        else pd.DataFrame()
    )
    caisse = (
        pd.read_sql_table("caisse", engine, schema="silver")
        if _table_exists(engine, "silver", "caisse")
        else pd.DataFrame()
    )

    if ventes.empty and prospection.empty and caisse.empty:
        logger.warning(
            "Aucune donnée silver disponible — gold non alimenté "
            "(pipeline pas encore exécuté sur données réelles)."
        )
        return {"dimensions": 0, "fact_vente": 0, "fact_prospection": 0, "fact_caisse": 0}

    # TODO : construire les dimensions (dim_client, dim_agent, dim_agence, dim_compagnie,
    # dim_destination, dim_canal, dim_type_visa, dim_demarcheur) à partir des colonnes
    # réelles de silver.*, une fois celles-ci non vides et le mapping de colonnes stabilisé
    # (étape 9). Squelette volontairement minimal tant que la structure silver réelle
    # n'est pas connue, pour ne pas figer un schéma sur des hypothèses.

    if not ventes.empty and "date" in ventes.columns:
        build_dim_date(engine, ventes["date"])
        ventes["ca"] = ventes.apply(compute_ca, axis=1)
        # TODO : joindre aux dimensions (client, agent, agence, compagnie, destination,
        # démarcheur) avant d'insérer dans gold.fact_vente. Non fait ici tant que le
        # mapping de colonnes silver.ventes n'est pas stabilisé (étape 9).

    summary["dimensions"] = "à compléter après stabilisation du mapping silver (étape 9)"
    return summary


def _table_exists(engine, schema: str, table: str) -> bool:
    from sqlalchemy import inspect

    return table in inspect(engine).get_table_names(schema=schema)


if __name__ == "__main__":
    print(run())
