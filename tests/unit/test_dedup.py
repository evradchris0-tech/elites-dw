"""M3 — retrait des lignes de total et déduplication par clé métier."""
import pandas as pd

from src.silver.dedup import deduplicate, drop_total_rows


def test_retire_sous_total_et_grand_total():
    df = pd.DataFrame(
        {
            "nom_prenom": ["Nkeng Paul", "SOUS TOTAL", "Biya Diane", "GRAND TOTAL XAF"],
            "dv": ["1000", "5000", "2000", "80000"],
        }
    )
    out, n = drop_total_rows(df, ["nom_prenom"])
    assert n == 2
    assert list(out["nom_prenom"]) == ["Nkeng Paul", "Biya Diane"]


def test_deduplication_garde_la_derniere_maj():
    df = pd.DataFrame(
        {
            "date": ["2024-01-01", "2024-01-01"],
            "nom_prenom": ["CLI_abc", "CLI_abc"],
            "statut_dossier": ["en attente", "visa ok"],
        }
    )
    out, n = deduplicate(df, ["date", "nom_prenom"])
    assert n == 1
    assert list(out["statut_dossier"]) == ["visa ok"]
