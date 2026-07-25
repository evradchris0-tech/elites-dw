"""Moteur SQLAlchemy partagé, construit à partir de la configuration validée."""
from functools import lru_cache

from sqlalchemy import Engine, create_engine

from src.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Moteur unique (mis en cache) vers l'entrepôt, via DATABASE_URL."""
    return create_engine(get_settings().database_url)
