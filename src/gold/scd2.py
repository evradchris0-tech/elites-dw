"""M5 — SCD Type 2 sur dim_agent : historise les changements d'agence.

Quand un agent change d'agence, on **ferme** sa ligne active (date_fin, actif=FALSE)
et on en **ouvre** une nouvelle, plutôt que d'écraser. L'historique reste juste : une
vente de mars reste attribuée à l'agence de l'agent à cette date. Limité à dim_agent.
"""
from __future__ import annotations

import datetime

from sqlalchemy import text

from src.db import get_engine

_ACTIVE = text("SELECT agent_id, agence FROM gold.dim_agent WHERE nom_agent = :n AND actif = TRUE")
_CLOSE = text("UPDATE gold.dim_agent SET date_fin = :d, actif = FALSE WHERE agent_id = :id")
_OPEN = text(
    "INSERT INTO gold.dim_agent (nom_agent, agence, date_debut, actif) "
    "VALUES (:n, :a, :d, TRUE)"
)


def apply_agence_change(
    engine, nom_agent: str, nouvelle_agence: str, date_effet: datetime.date
) -> str:
    """Applique un changement d'agence en SCD2. Retourne l'action réalisée."""
    with engine.begin() as conn:
        active = conn.execute(_ACTIVE, {"n": nom_agent}).fetchone()
        if active is None:
            conn.execute(_OPEN, {"n": nom_agent, "a": nouvelle_agence, "d": date_effet})
            return "cree"
        if active.agence == nouvelle_agence:
            return "inchange"
        conn.execute(_CLOSE, {"d": date_effet, "id": active.agent_id})
        conn.execute(_OPEN, {"n": nom_agent, "a": nouvelle_agence, "d": date_effet})
        return "historise"


if __name__ == "__main__":
    print(apply_agence_change(get_engine(), "Agent A", "Agence Yaoundé", datetime.date(2025, 1, 1)))
