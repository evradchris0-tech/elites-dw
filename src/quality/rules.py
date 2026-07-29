"""Règles métier de qualité au-delà des schémas : taux d'intégration (mesure de H1)."""

from __future__ import annotations

from sqlalchemy import text


def integration_stats(engine, source: str) -> dict:
    """Lignes lues (bronze) vs intégrées (silver) et taux d'intégration."""
    with engine.connect() as conn:
        lues = conn.execute(text(f'SELECT count(*) FROM bronze."{source}_raw"')).scalar()
        integrees = conn.execute(text(f'SELECT count(*) FROM silver."{source}"')).scalar()
    lues, integrees = int(lues or 0), int(integrees or 0)
    taux = round(integrees / lues, 4) if lues else 0.0
    return {"lues": lues, "integrees": integrees, "taux": taux}
