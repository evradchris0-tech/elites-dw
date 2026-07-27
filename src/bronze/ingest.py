"""Ingestion Bronze : fichiers sources -> bronze.{source}_raw.

Idempotent : chaque exécution reconstruit les tables (if_exists='replace') —
rejouer ne crée pas de doublons. Traçabilité ajoutée à chaque ligne :
source_file, sheet_name, source_row, file_hash, ingested_at.
"""
from __future__ import annotations

import datetime
import glob
import hashlib
import os

import openpyxl
import pandas as pd
from loguru import logger

from src.db import get_engine

from .reader import read_sheet

# une sous-famille = un sous-dossier de data/sources/, et le nom de la table bronze
SOURCES = ("prospection", "ventes", "caisse")

DEFAULT_DATA_DIR = os.path.join("data", "sources")


def _file_hash(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_file(path: str) -> pd.DataFrame:
    """Lit toutes les feuilles d'un classeur, concatène, ajoute la traçabilité fichier."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    file_hash = _file_hash(path)
    fname = os.path.basename(path)
    frames = []
    for ws in wb.worksheets:
        try:
            df = read_sheet(ws)
        except ValueError as exc:
            logger.warning(
                "{} / {} : en-tête introuvable ({}) — feuille ignorée", fname, ws.title, exc
            )
            continue
        if df.empty:
            continue
        df.insert(0, "sheet_name", ws.title)
        df.insert(0, "source_file", fname)
        df["file_hash"] = file_hash
        frames.append(df)
    wb.close()
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def ingest_source(engine, source: str, data_dir: str) -> dict:
    files = sorted(glob.glob(os.path.join(data_dir, source, "*.xlsx")))
    if not files:
        logger.warning("Aucun fichier dans {}/{}/", data_dir, source)
        return {"fichiers": 0, "lignes": 0}
    frames = [read_file(f) for f in files]
    frames = [f for f in frames if not f.empty]
    if not frames:
        logger.warning("{} : aucune feuille exploitable dans {} fichier(s)", source, len(files))
        return {"fichiers": len(files), "lignes": 0}
    combined = pd.concat(frames, ignore_index=True)
    combined["ingested_at"] = datetime.datetime.now()
    table = f"{source}_raw"
    combined.to_sql(table, engine, schema="bronze", if_exists="replace", index=False)
    logger.info("bronze.{} : {} lignes depuis {} fichier(s)", table, len(combined), len(files))
    return {"fichiers": len(files), "lignes": int(len(combined))}


def run(data_dir: str = DEFAULT_DATA_DIR) -> dict:
    """Ingère les trois familles de sources. Retourne un résumé {source: {...}}."""
    engine = get_engine()
    return {source: ingest_source(engine, source, data_dir) for source in SOURCES}


if __name__ == "__main__":
    print(run())
