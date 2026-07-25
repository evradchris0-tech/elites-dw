"""Couche Bronze : ingestion brute des fichiers Excel, sans transformation.

Chaque fichier de data/sources/{prospection,ventes,caisse}/ est chargé tel quel
dans bronze.{source}_raw, avec deux colonnes de traçabilité : source_file et
ingested_at. Aucune règle de nettoyage ici (voir silver.py).
"""

import datetime
import glob
import logging
import os
import sys

import pandas as pd

sys.path.append(os.path.dirname(__file__))
from db import get_engine  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("bronze")

SOURCES = {
    "prospection": "data/sources/prospection/*.xlsx",
    "ventes": "data/sources/ventes/*.xlsx",
    "caisse": "data/sources/caisse/*.xlsx",
}


def run() -> dict:
    """Ingère toutes les sources. Retourne un résumé {source: {fichiers, lignes}}."""
    engine = get_engine()
    summary = {}
    for source_name, pattern in SOURCES.items():
        files = sorted(glob.glob(pattern))
        total_rows = 0
        for f in files:
            df = pd.read_excel(f)
            df["source_file"] = f
            df["ingested_at"] = datetime.datetime.now()
            df.to_sql(
                f"{source_name}_raw", engine, schema="bronze", if_exists="append", index=False
            )
            total_rows += len(df)
            logger.info("Ingéré %s : %d lignes -> bronze.%s_raw", f, len(df), source_name)
        if not files:
            logger.warning("Aucun fichier trouvé pour %s (%s)", source_name, pattern)
        summary[source_name] = {"fichiers": len(files), "lignes": total_rows}
    return summary


if __name__ == "__main__":
    print(run())
