"""M5 — construction des tables de faits, jointes aux dimensions par surrogate key.

Grains : fact_prospection = un contact ; fact_vente = un billet ; fact_sortie_caisse
= un décaissement. Chaque valeur métier est traduite en identifiant technique via les
tables de correspondance produites par dimensions.build_all_dimensions.
"""
from __future__ import annotations

import pandas as pd
from loguru import logger
from sqlalchemy import text

from src.db import get_engine

from .dimensions import agent_from_file, build_all_dimensions

_FACTS = ("fact_prospection", "fact_vente", "fact_sortie_caisse")
_ID_COLS = {
    "fact_prospection": ["date_id", "client_id", "agent_id", "canal_id",
                         "type_visa_id", "destination_id", "nombre_relances"],
    "fact_vente": ["date_id", "client_id", "agent_id", "compagnie_id", "demarcheur_id"],
    "fact_sortie_caisse": ["date_id", "categorie_sortie_id"],
}


def _date_id(value):
    ts = pd.to_datetime(value, errors="coerce")
    return None if pd.isna(ts) else int(ts.strftime("%Y%m%d"))


def _lookup(mapping: dict):
    def inner(value):
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return None
        return mapping.get(str(value).strip())
    return inner


def _write_fact(engine, table: str, rows: pd.DataFrame) -> int:
    for col in _ID_COLS[table]:
        if col in rows.columns:
            rows[col] = rows[col].astype("Int64")
    rows.to_sql(table, engine, schema="gold", if_exists="append", index=False)
    logger.info("gold.{} : {} lignes", table, len(rows))
    return len(rows)


def build_fact_prospection(engine, maps: dict) -> int:
    df = pd.read_sql_table("prospection", engine, schema="silver")
    rows = pd.DataFrame({
        "date_id": df["date"].map(_date_id),
        "client_id": df["nom_prenom"].map(_lookup(maps["client"])),
        "agent_id": df["source_file"].map(lambda sf: maps["agent"].get(agent_from_file(sf))),
        "canal_id": df["lieu_prospection"].map(_lookup(maps["canal"])),
        "type_visa_id": df["type_visa"].map(_lookup(maps["type_visa"])),
        "destination_id": df["destination"].map(_lookup(maps["destination"])),
        "statut_prospect": df.get("statut_prospect"),
        "statut_dossier": df.get("statut_dossier"),
        "nombre_relances": pd.to_numeric(df.get("nombre_relances"), errors="coerce"),
        "dv": pd.to_numeric(df.get("dv"), errors="coerce"),
    })
    return _write_fact(engine, "fact_prospection", rows)


def build_fact_vente(engine, maps: dict) -> int:
    df = pd.read_sql_table("ventes", engine, schema="silver")
    rows = pd.DataFrame({
        "date_id": df["date"].map(_date_id),
        "client_id": df["nom_prenom"].map(_lookup(maps["client"])),
        "agent_id": df["agent"].map(_lookup(maps["agent"])),
        "compagnie_id": df["compagnie"].map(_lookup(maps["compagnie"])),
        "demarcheur_id": df["demarcheur"].map(_lookup(maps["demarcheur"])),
        "numero_billet": df.get("numero_billet"),
        "tarif_sans_dv": df.get("tarif_sans_dv"),
        "tarif_avec_dv": df.get("tarif_avec_dv"),
        "dv": df.get("tarif_avec_dv") - df.get("tarif_sans_dv"),
        "commission": df.get("commission"),
        "commission_iata": df.get("commission_iata"),
        "frais_emission": df.get("frais_emission"),
        "ca_de_ventes": df.get("ca_de_ventes"),
    })
    return _write_fact(engine, "fact_vente", rows)


def build_fact_caisse(engine, maps: dict) -> int:
    df = pd.read_sql_table("caisse", engine, schema="silver")
    rows = pd.DataFrame({
        "date_id": df["date"].map(_date_id),
        "categorie_sortie_id": df["categorie_sortie"].map(_lookup(maps["categorie_sortie"])),
        "motif": df.get("motif"),
        "montant": df.get("montant"),
    })
    return _write_fact(engine, "fact_sortie_caisse", rows)


def _truncate_facts(engine) -> None:
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {', '.join('gold.' + f for f in _FACTS)} RESTART IDENTITY"))


def run() -> dict:
    engine = get_engine()
    maps = build_all_dimensions(engine)   # idempotent : ne réinsère pas l'existant
    _truncate_facts(engine)
    return {
        "fact_prospection": build_fact_prospection(engine, maps),
        "fact_vente": build_fact_vente(engine, maps),
        "fact_sortie_caisse": build_fact_caisse(engine, maps),
    }


if __name__ == "__main__":
    print(run())
