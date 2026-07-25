"""M0 — DoD : on se connecte à elites_dw et un SELECT 1 répond ; les schémas existent.

Test d'intégration : nécessite une base PostgreSQL locale accessible via DATABASE_URL
(fichier .env). Non exécuté en CI (voir .github/workflows/ci.yml, qui ne lance que
tests/unit).
"""

from sqlalchemy import create_engine, text

from src.config import get_settings


def test_connexion_select_1():
    engine = create_engine(get_settings().database_url)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT 1")).scalar() == 1


def test_schemas_medaillon_presents():
    engine = create_engine(get_settings().database_url)
    with engine.connect() as conn:
        schemas = (
            conn.execute(
                text(
                    "SELECT schema_name FROM information_schema.schemata "
                    "WHERE schema_name IN ('bronze', 'silver', 'gold')"
                )
            )
            .scalars()
            .all()
        )
    assert set(schemas) == {"bronze", "silver", "gold"}
