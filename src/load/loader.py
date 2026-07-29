"""M6 — chargement idempotent de l'entrepôt gold + réconciliation.

Idempotence : les dimensions sont insérées si absentes (clés de substitution stables),
les faits sont reconstruits (TRUNCATE + insert). Rejouer le chargement donne exactement
le même entrepôt (mêmes comptes) — c'est la différence entre un script et un pipeline.

Réconciliation : le CA total de fact_vente doit égaler, au centime près, la somme des
lignes `GRAND TOTAL XAF` des feuilles sources — la preuve d'exactitude du pipeline.
"""
from __future__ import annotations

import pandas as pd
from loguru import logger
from sqlalchemy import text

from src.db import get_engine
from src.gold.facts import run as build_gold
from src.silver.parsers.amounts import parse_montant


def load() -> dict:
    """(Re)charge gold de façon idempotente. Retourne les comptes de faits."""
    return build_gold()


def reconciliation_ventes(engine) -> dict:
    """CA total de fact_vente vs somme des `GRAND TOTAL XAF` des feuilles sources."""
    bronze = pd.read_sql_table("ventes_raw", engine, schema="bronze")
    totaux = bronze.loc[bronze["Noms"] == "GRAND TOTAL XAF", "CA de ventes"].map(parse_montant)
    reference = float(totaux.dropna().sum())
    with engine.connect() as conn:
        calcule = conn.execute(
            text("SELECT COALESCE(SUM(ca_de_ventes), 0) FROM gold.fact_vente")
        ).scalar()
    calcule = float(calcule)
    ecart = round(reference - calcule, 2)
    logger.info(
        "Réconciliation ventes : référence={} calculé={} écart={}", reference, calcule, ecart
    )
    return {"reference_grand_total": reference, "calcule_fact_vente": calcule, "ecart": ecart}


def run() -> dict:
    engine = get_engine()
    faits = load()
    return {"faits": faits, "reconciliation": reconciliation_ventes(engine)}


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2, ensure_ascii=False))
