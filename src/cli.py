"""M7 — orchestration : rejouer toute la chaîne d'une seule commande (CLI Typer).

    python -m src.cli all         # reconstruit tout l'entrepôt de zéro
    python -m src.cli ingest      # étape par étape : ingest / transform / load / quality

Pas d'Airflow : une CLI + un Makefile démontrent la même maîtrise, en proportion du projet.
"""
from __future__ import annotations

import os

import typer
from loguru import logger

from src.db import get_engine

app = typer.Typer(add_completion=False, help="Pipeline décisionnel Élites Voyages")

_SQL_ROOT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sql")
_SQL_FILES = [
    os.path.join(_SQL_ROOT, "01_tables.sql"),        # schémas + silver.rejets
    os.path.join(_SQL_ROOT, "ddl", "gold.sql"),      # modèle dimensionnel
    os.path.join(_SQL_ROOT, "roles", "readonly.sql"),  # rôle lecture seule
]


def _run_sql_file(engine, path: str) -> None:
    with open(path, encoding="utf-8") as handle:
        sql = handle.read()
    with engine.connect() as conn:
        conn.execution_options(isolation_level="AUTOCOMMIT").exec_driver_sql(sql)
    logger.info("SQL appliqué : {}", os.path.basename(path))


@app.command("init-db")
def init_db() -> None:
    """Crée les schémas médaillon, le modèle gold et le rôle lecture seule."""
    engine = get_engine()
    for path in _SQL_FILES:
        _run_sql_file(engine, path)


@app.command()
def ingest() -> None:
    """Bronze : ingestion brute et tracée des fichiers sources."""
    from src.bronze.ingest import run

    logger.info("Bronze terminé : {}", run())


@app.command()
def transform() -> None:
    """Silver : normalisation (dates, montants, mapping, dédup, anonymisation)."""
    from src.silver.transform import run

    logger.info("Silver terminé : {}", run())


@app.command()
def load() -> None:
    """Gold : chargement dimensionnel idempotent + réconciliation."""
    from src.load.loader import run

    logger.info("Gold terminé : {}", run())


@app.command()
def quality() -> None:
    """Produit le rapport de qualité horodaté (mesure de H1)."""
    from src.quality.report import generate_report

    logger.info("Rapport de qualité : {}", generate_report(rebuild=False)["rapport"])


@app.command("all")
def run_all() -> None:
    """Reconstruit tout l'entrepôt de zéro : init-db → ingest → transform → load → quality."""
    init_db()
    ingest()
    transform()
    load()
    quality()
    logger.info("=== Pipeline complet terminé ===")


if __name__ == "__main__":
    app()
