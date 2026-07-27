"""Produit le jeu anonymisé (data/anonymized/) et un échantillon versionné (data/samples/).

Lit les tables Bronze, pseudonymise les colonnes sensibles, écrit un CSV par source.
data/anonymized/ est ignoré par Git ; data/samples/ est versionné (extrait de 30 lignes).
"""
from __future__ import annotations

import os

import pandas as pd
from loguru import logger

from src.db import get_engine

from .pseudonymize import anonymize_dataframe

SOURCES = ("prospection", "ventes", "caisse")
SAMPLE_FILE = "Prospection_AGENT-A_2024.xlsx"
SAMPLE_COLS = ["source_file", "source_row", "Date", "Nom et prenom", "Numero", "Statut"]


def export_anonymized(out_dir: str = "data") -> dict:
    engine = get_engine()
    anon_dir = os.path.join(out_dir, "anonymized")
    samples_dir = os.path.join(out_dir, "samples")
    os.makedirs(anon_dir, exist_ok=True)
    os.makedirs(samples_dir, exist_ok=True)

    summary = {}
    for source in SOURCES:
        df = pd.read_sql_table(f"{source}_raw", engine, schema="bronze")
        anon = anonymize_dataframe(df)
        path = os.path.join(anon_dir, f"{source}.csv")
        anon.to_csv(path, index=False)
        summary[source] = {"lignes": int(len(anon)), "fichier": path}
        logger.info("data/anonymized/{}.csv : {} lignes", source, len(anon))

    summary["echantillon"] = _write_sample(engine, samples_dir)
    return summary


def _write_sample(engine, samples_dir: str) -> str:
    df = pd.read_sql_table("prospection_raw", engine, schema="bronze")
    df = anonymize_dataframe(df[df["source_file"] == SAMPLE_FILE])
    cols = [c for c in SAMPLE_COLS if c in df.columns]
    path = os.path.join(samples_dir, "prospection_anonymise_echantillon.csv")
    df[cols].head(30).to_csv(path, index=False)
    logger.info("data/samples/prospection_anonymise_echantillon.csv : 30 lignes")
    return path


if __name__ == "__main__":
    print(export_anonymized())
