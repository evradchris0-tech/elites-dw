"""M2 — pseudonymisation : déterminisme, distinction, format, invariance, aucun nom en clair."""
import re

import pandas as pd
import pytest

from src.anonymize.pseudonymize import anonymize_dataframe, pseudonymize
from src.config import get_settings


@pytest.fixture(autouse=True)
def _cle_de_test(monkeypatch):
    # Tests hermétiques : indépendants du .env réel (donc valides aussi en CI).
    monkeypatch.setenv("PSEUDONYMIZATION_KEY", "cle-de-test-deterministe")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:@localhost/db")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_deterministe_meme_entree_meme_code():
    assert pseudonymize("Nkeng Paul") == pseudonymize("Nkeng Paul")


def test_invariance_casse_et_espaces():
    assert pseudonymize("Jean DUPONT") == pseudonymize("  jean   dupont ")


def test_entrees_differentes_codes_differents():
    assert pseudonymize("Nkeng Paul") != pseudonymize("Biya Diane")


def test_format_du_code_nom():
    assert re.fullmatch(r"CLI_[0-9a-f]{12}", pseudonymize("Nkeng Paul"))


def test_telephone_espaces_ignores_et_format():
    assert pseudonymize("6 52 13 12 44", kind="phone") == pseudonymize("652131244", kind="phone")
    assert re.fullmatch(r"TEL_[0-9a-f]{12}", pseudonymize("652131244", kind="phone"))


def test_valeur_vide_retourne_none():
    assert pseudonymize("") is None
    assert pseudonymize(None) is None
    assert pseudonymize("   ") is None


def test_anonymize_dataframe_cible_les_bonnes_colonnes():
    df = pd.DataFrame(
        {
            "Nom et prenom": ["Nkeng Paul"],
            "Numero": ["6 52 13 12 44"],
            "Statut": ["visa ok"],
            "Agent": ["Alain B."],
        }
    )
    out = anonymize_dataframe(df)
    assert out["Nom et prenom"][0].startswith("CLI_")
    assert out["Numero"][0].startswith("TEL_")
    assert out["Statut"][0] == "visa ok"      # non sensible : inchangé
    assert out["Agent"][0] == "Alain B."      # agent : NON anonymisé (donnée pro)


def test_aucun_nom_en_clair_dans_la_sortie():
    df = pd.DataFrame({"Noms": ["Nkeng Paul", "Biya Diane"], "Tel": ["699403445", "660938150"]})
    out = anonymize_dataframe(df)
    blob = " ".join(out["Noms"].tolist() + out["Tel"].tolist())
    for interdit in ("Nkeng", "Paul", "Biya", "Diane", "699403445", "660938150"):
        assert interdit not in blob
