"""M5 — intégrité du modèle gold : continuité de dim_date, FK, grains, SCD2.

Intégration : nécessite la base locale avec gold peuplé (dimensions + faits).
Non exécuté en CI (qui ne lance que tests/unit).
"""
import datetime

import pandas as pd
from sqlalchemy import text

from src.db import get_engine
from src.gold.scd2 import apply_agence_change


def test_dim_date_continue_sans_trou():
    dates = pd.read_sql_table("dim_date", get_engine(), schema="gold")["date_complete"]
    dates = pd.to_datetime(dates).sort_values()
    attendu = pd.date_range(dates.min(), dates.max(), freq="D")
    assert len(dates) == len(attendu)          # aucune date manquante entre min et max


def test_aucune_fk_orpheline_fact_vente():
    with get_engine().connect() as conn:
        orphelins = conn.execute(
            text(
                "SELECT count(*) FROM gold.fact_vente v "
                "LEFT JOIN gold.dim_client c ON c.client_id = v.client_id "
                "WHERE v.client_id IS NOT NULL AND c.client_id IS NULL"
            )
        ).scalar()
    assert orphelins == 0


def test_grain_vente_numero_billet_unique():
    with get_engine().connect() as conn:
        n, distincts = conn.execute(
            text("SELECT count(numero_billet), count(DISTINCT numero_billet) FROM gold.fact_vente")
        ).fetchone()
    assert n == distincts


def test_scd2_changement_agence_produit_deux_lignes():
    engine = get_engine()
    nom = "Agent TEST SCD2"
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM gold.dim_agent WHERE nom_agent = :n"), {"n": nom})
    try:
        apply_agence_change(engine, nom, "Agence 1", datetime.date(2024, 1, 1))
        apply_agence_change(engine, nom, "Agence 2", datetime.date(2025, 1, 1))
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT agence, actif, date_fin FROM gold.dim_agent "
                    "WHERE nom_agent = :n ORDER BY date_debut"
                ),
                {"n": nom},
            ).fetchall()
        assert len(rows) == 2
        assert not rows[0].actif and rows[0].date_fin is not None   # ancienne ligne fermée
        assert rows[1].actif and rows[1].date_fin is None           # nouvelle ligne active
        assert [r.agence for r in rows] == ["Agence 1", "Agence 2"]
    finally:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM gold.dim_agent WHERE nom_agent = :n"), {"n": nom})
