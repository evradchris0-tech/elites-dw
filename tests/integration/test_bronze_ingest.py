"""M1 — DoD Bronze : traçabilité complète et volumétrie cohérente (intégration).

Nécessite la base locale et les fichiers sources dans data/sources/{type}/.
Non exécuté en CI (qui ne lance que tests/unit).
"""
from sqlalchemy import text

from src.bronze.ingest import SOURCES, run
from src.db import get_engine

TRACE_COLS = ("source_file", "sheet_name", "source_row", "file_hash", "ingested_at")


def test_ingestion_tracabilite_et_volumetrie():
    summary = run()
    engine = get_engine()
    for source in SOURCES:
        table = f"{source}_raw"
        with engine.connect() as conn:
            n = conn.execute(text(f'SELECT count(*) FROM bronze."{table}"')).scalar()
            null_trace = conn.execute(
                text(
                    f'SELECT count(*) FROM bronze."{table}" WHERE '
                    + " OR ".join(f"{c} IS NULL" for c in TRACE_COLS)
                )
            ).scalar()
        assert n > 0, f"{table} vide"
        assert n == summary[source]["lignes"], f"{table} : base ≠ résumé d'ingestion"
        assert null_trace == 0, f"{table} : {null_trace} lignes à traçabilité nulle"


def test_nombre_de_fichiers_par_source():
    summary = run()
    assert summary["prospection"]["fichiers"] == 4
    assert summary["ventes"]["fichiers"] == 2
    assert summary["caisse"]["fichiers"] == 2
