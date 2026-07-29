"""M9 — contexte de schéma : périmètre de tables autorisé + DDL de gold pour le prompt.

`ALLOWED_TABLES` est la liste blanche des tables interrogeables par l'agent ; elle est
utilisée par les garde-fous (guardrails). Le DDL enrichi (get_schema_ddl) alimente le
prompt. L'agent ne « voit » que le schéma gold — jamais bronze/silver.
"""
from __future__ import annotations

import pandas as pd
from sqlalchemy import text

# Périmètre déclaré : uniquement le schéma gold (dimensions + faits). Rien d'autre.
ALLOWED_TABLES = frozenset(
    {
        "dim_date", "dim_client", "dim_agent", "dim_compagnie", "dim_canal",
        "dim_type_visa", "dim_destination", "dim_demarcheur", "dim_categorie_sortie",
        "fact_prospection", "fact_vente", "fact_sortie_caisse",
    }
)

# Descriptions métier (injectées dans le prompt pour guider la génération).
TABLE_DESCRIPTIONS = {
    "fact_vente": "un billet vendu (mesures : tarif_sans_dv, tarif_avec_dv, dv, commission, "
    "commission_iata, frais_emission, ca_de_ventes)",
    "fact_prospection": "un contact prospecté (mesures : dv, nombre_relances ; statut_dossier)",
    "fact_sortie_caisse": "un décaissement (mesure : montant ; motif)",
    "dim_date": "calendrier (date_id AAAAMMJJ, annee, mois, mois_nom, trimestre, jour_semaine)",
    "dim_client": "client pseudonymisé (pseudonyme, telephone)",
    "dim_agent": "agent commercial (SCD2 : nom_agent, agence, date_debut, date_fin, actif)",
    "dim_compagnie": "compagnie aérienne (nom_compagnie)",
    "dim_canal": "canal / lieu de prospection (nom_canal)",
    "dim_type_visa": "type de visa (nom_type_visa)",
    "dim_destination": "destination (nom_destination)",
    "dim_demarcheur": "démarcheur / apporteur d'affaire (nom_demarcheur)",
    "dim_categorie_sortie": "catégorie de sortie de caisse (nom_categorie)",
}


def get_schema_ddl(engine) -> str:
    """Décrit les tables gold (colonnes + types) depuis information_schema, pour le prompt."""
    colonnes = pd.read_sql(
        text(
            "SELECT table_name, column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = 'gold' ORDER BY table_name, ordinal_position"
        ),
        engine,
    )
    lignes = []
    for table, groupe in colonnes.groupby("table_name"):
        cols = ", ".join(f"{r.column_name} {r.data_type}" for r in groupe.itertuples())
        desc = TABLE_DESCRIPTIONS.get(table, "")
        lignes.append(f"- gold.{table} — {desc}\n    ({cols})")
    return "\n".join(lignes)
