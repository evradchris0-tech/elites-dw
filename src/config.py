"""Configuration typée du projet, chargée depuis .env via pydantic-settings.

Point d'accès unique : `get_settings()`. La validation a lieu au chargement —
si une variable obligatoire (DATABASE_URL, PSEUDONYMIZATION_KEY) manque, une
`ValidationError` explicite est levée plutôt qu'un `KeyError` tardif au runtime.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Variables d'environnement du projet, mappées depuis .env (insensible à la casse)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Obligatoires
    database_url: str
    pseudonymization_key: str

    # Optionnelles à ce stade (requises plus tard : M9 / M6)
    anthropic_api_key: str = ""
    gemini_api_key: str = ""        # fournisseur LLM retenu pour la phase de test (M9)
    readonly_database_url: str = ""


@lru_cache
def get_settings() -> Settings:
    """Retourne la configuration validée (mise en cache pour tout le process)."""
    return Settings()  # type: ignore[call-arg]  # valeurs fournies par l'environnement
