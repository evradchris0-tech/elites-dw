"""M9 — exécution des requêtes de l'agent, sous le rôle **lecture seule** + timeout.

L'agent n'exécute jamais sous le compte applicatif : il utilise `elites_readonly`
(SELECT-only sur gold, voir sql/roles/readonly.sql) avec un `statement_timeout` —
une requête trop lourde est tuée par la base. Double sécurité avec les garde-fous.
"""
from __future__ import annotations

from functools import lru_cache

import pandas as pd
from sqlalchemy import Engine, create_engine, text

from src.config import get_settings

_TIMEOUT_MS = 5000  # une requête qui dépasse 5 s est interrompue par PostgreSQL


@lru_cache
def _readonly_engine() -> Engine:
    return create_engine(
        get_settings().readonly_database_url,
        connect_args={"options": f"-c statement_timeout={_TIMEOUT_MS}"},
    )


def execute(sql: str) -> pd.DataFrame:
    """Exécute une requête sous le rôle lecture seule. Lève en cas d'erreur SQL."""
    with _readonly_engine().connect() as conn:
        return pd.read_sql(text(sql), conn)
