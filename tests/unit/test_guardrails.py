"""M9 — garde-fous testés isolément, sans appeler le LLM (rapides, déterministes)."""
from src.agent.guardrails import check_sql
from src.agent.schema_context import ALLOWED_TABLES


def test_select_valide_recoit_un_limit():
    resultat = check_sql("SELECT nom_compagnie FROM gold.dim_compagnie", ALLOWED_TABLES)
    assert resultat.ok
    assert "LIMIT" in resultat.sql.upper()


def test_limit_existant_est_conserve():
    resultat = check_sql("SELECT * FROM gold.fact_vente LIMIT 5", ALLOWED_TABLES)
    assert resultat.ok
    assert "LIMIT 5" in resultat.sql.upper()


def test_drop_table_rejete():
    assert not check_sql("DROP TABLE gold.fact_vente", ALLOWED_TABLES).ok


def test_insert_update_delete_rejetes():
    for sql in (
        "INSERT INTO gold.dim_client (pseudonyme) VALUES ('x')",
        "UPDATE gold.fact_vente SET ca_de_ventes = 0",
        "DELETE FROM gold.fact_vente",
    ):
        assert not check_sql(sql, ALLOWED_TABLES).ok, sql


def test_instructions_multiples_rejetees():
    sql = "SELECT 1 FROM gold.dim_date; DROP TABLE gold.fact_vente"
    assert not check_sql(sql, ALLOWED_TABLES).ok


def test_table_hors_perimetre_rejetee():
    assert not check_sql("SELECT * FROM bronze.ventes_raw", ALLOWED_TABLES).ok
    assert not check_sql("SELECT * FROM silver.prospection", ALLOWED_TABLES).ok
    assert not check_sql("SELECT * FROM pg_user", ALLOWED_TABLES).ok
    assert not check_sql("SELECT * FROM gold.table_inexistante", ALLOWED_TABLES).ok


def test_cte_sur_gold_autorisee():
    sql = (
        "WITH v AS (SELECT ca_de_ventes FROM gold.fact_vente) "
        "SELECT sum(ca_de_ventes) AS total FROM v"
    )
    assert check_sql(sql, ALLOWED_TABLES).ok


def test_jointure_sur_gold_autorisee():
    sql = (
        "SELECT c.nom_compagnie, sum(v.ca_de_ventes) "
        "FROM gold.fact_vente v JOIN gold.dim_compagnie c ON c.compagnie_id = v.compagnie_id "
        "GROUP BY c.nom_compagnie"
    )
    resultat = check_sql(sql, ALLOWED_TABLES)
    assert resultat.ok
    assert "LIMIT" in resultat.sql.upper()
