"""M0 — la configuration se charge, et échoue explicitement si une variable manque."""

import pytest
from pydantic import ValidationError

from src.config import Settings


def test_config_se_charge_avec_les_variables_obligatoires(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://postgres:@localhost:5432/elites_dw")
    monkeypatch.setenv("PSEUDONYMIZATION_KEY", "x" * 32)

    settings = Settings(_env_file=None)  # on ignore le .env réel : test isolé

    assert settings.database_url.startswith("postgresql")
    assert settings.pseudonymization_key


def test_config_leve_une_erreur_si_variable_obligatoire_absente(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("PSEUDONYMIZATION_KEY", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
