"""M1 — détection d'en-tête sur dispositions variées (le cœur testable de Bronze)."""
import pytest

from src.bronze.header_detection import detect_header, normalize_label


def test_normalize_label_casse_et_accents():
    assert normalize_label("  DÉPENSES ") == "depenses"
    assert normalize_label("Statut Prospect") == "statut prospect"
    assert normalize_label(None) == ""


def test_entete_en_premiere_ligne():
    rows = [
        ["Date", "Nom et prenom", "DV"],
        ["2024-01-01", "Nkeng Paul", "10K"],
    ]
    assert detect_header(rows) == (1, 1)


def test_entete_apres_titre_et_ligne_vide():
    # cas Prospection_AGENT-B_2024 : L1 titre, L2 vide, L3 en-tête
    rows = [
        ["FICHE DE PROSPECTION - AGENT B 2024", None, None],
        [None, None, None],
        ["Date", "Telephone", "M.A.J"],
        ["19/01/2024", "699...", "02/02/2024"],
    ]
    assert detect_header(rows) == (3, 1)


def test_entete_colonne_depart_variable():
    # cas Sorties de caisse : en-tête plus bas, départ en colonne B
    rows = [
        [None, None, None, None],
        [None, "DATE", "MOTIF", "DEPENSES"],
        [None, "2024-01-01", "ACHAT", "255000"],
    ]
    assert detect_header(rows) == (2, 2)


def test_entete_majuscules():
    rows = [["DATE", "NOM ET PRENOM", "STATUT PROSPECT", "DV"]]
    assert detect_header(rows) == (1, 1)


def test_echoue_si_aucun_libelle_connu():
    rows = [["foo", "bar"], ["1", "2"]]
    with pytest.raises(ValueError):
        detect_header(rows)
