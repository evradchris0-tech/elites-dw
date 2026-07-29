"""M4 — un jeu propre passe intégralement ; un jeu corrompu est rejeté par la bonne règle."""

import pandas as pd

from src.quality.schemas import SCHEMAS, validate


def test_jeu_caisse_propre_passe():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-05-01", "2024-06-02"]),
            "categorie_sortie": ["depenses", "salaire"],
            "montant": [1000.0, 2000.0],
        }
    )
    SCHEMAS["caisse"].validate(df, lazy=True)  # ne lève pas
    assert validate("caisse", df)["statut"] == "OK"


def test_montant_negatif_rejete():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-05-01"]),
            "categorie_sortie": ["depenses"],
            "montant": [-5.0],
        }
    )
    resultat = validate("caisse", df)
    assert resultat["statut"] == "ECHEC"
    assert resultat["violations"] >= 1


def test_categorie_caisse_inconnue_rejetee():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-05-01"]),
            "categorie_sortie": ["categorie_bidon"],
            "montant": [5.0],
        }
    )
    assert validate("caisse", df)["statut"] == "ECHEC"


def test_ca_incoherent_rejete():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-05-01"]),
            "numero_billet": ["001-1"],
            "tarif_sans_dv": [100000.0],
            "tarif_avec_dv": [110000.0],
            "commission": [5000.0],
            "commission_iata": [0.0],
            "frais_emission": [10000.0],
            "ca_de_ventes": [999.0],  # attendu : 10000 (DV) + 5000 + 0 + 10000 = 25000
        }
    )
    assert validate("ventes", df)["statut"] == "ECHEC"


def test_ca_coherent_passe():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-05-01"]),
            "numero_billet": ["001-1"],
            "tarif_sans_dv": [100000.0],
            "tarif_avec_dv": [110000.0],
            "commission": [5000.0],
            "commission_iata": [0.0],
            "frais_emission": [10000.0],
            "ca_de_ventes": [25000.0],
        }
    )
    assert validate("ventes", df)["statut"] == "OK"
