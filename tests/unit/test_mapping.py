"""M3 — mapping des colonnes : coalesce des variantes et rejet des colonnes inconnues."""
import pandas as pd
import pytest

from src.silver.transform import apply_mapping


def test_coalesce_des_variantes_vers_le_canonique():
    mapping = {"numero": "telephone", "telephone": "telephone", "tel": "telephone", "date": "date"}
    df = pd.DataFrame(
        {
            "Date": ["2024-01-01", "2024-01-02"],
            "Numero": ["691000001", None],   # rempli sur la 1re ligne
            "Tel": [None, "692000002"],       # rempli sur la 2e (autre fichier)
            "source_row": [2, 3],
        }
    )
    out = apply_mapping(df, mapping)
    assert list(out["telephone"]) == ["691000001", "692000002"]
    assert "source_row" in out.columns          # traçabilité conservée
    assert "Numero" not in out.columns          # variantes fusionnées


def test_colonne_inconnue_leve_une_erreur():
    with pytest.raises(ValueError, match="inconnues"):
        apply_mapping(pd.DataFrame({"ColonneMystere": [1]}), {"date": "date"})
