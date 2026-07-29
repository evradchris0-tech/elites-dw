"""M6 — chargement : idempotence, réconciliation, et rôle lecture seule (garde-fou).

Intégration : base locale + gold peuplé + rôle elites_readonly créé
(sql/roles/readonly.sql) et READONLY_DATABASE_URL renseigné dans .env.
"""
import pytest
from sqlalchemy import create_engine, text

from src.config import get_settings
from src.db import get_engine
from src.load.loader import load, reconciliation_ventes


def test_idempotence_du_chargement():
    premier = load()
    second = load()
    assert premier == second   # rejouer donne les mêmes comptes


def test_reconciliation_ca_egale_grand_total():
    rec = reconciliation_ventes(get_engine())
    assert rec["calcule_fact_vente"] > 0
    assert rec["ecart"] == 0.0   # au centime près


def test_role_lecture_seule_peut_lire_gold():
    ro = create_engine(get_settings().readonly_database_url)
    with ro.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM gold.fact_vente")).scalar() > 0


def test_role_lecture_seule_ne_peut_pas_ecrire():
    ro = create_engine(get_settings().readonly_database_url)
    with pytest.raises(Exception):  # noqa: B017 - permission refusée, peu importe le type exact
        with ro.begin() as conn:
            conn.execute(text("INSERT INTO gold.dim_canal (nom_canal) VALUES ('INTRUSION')"))


def test_role_lecture_seule_ne_voit_pas_bronze():
    ro = create_engine(get_settings().readonly_database_url)
    with pytest.raises(Exception):  # noqa: B017 - pas d'accès aux données brutes
        with ro.connect() as conn:
            conn.execute(text("SELECT count(*) FROM bronze.ventes_raw")).scalar()
