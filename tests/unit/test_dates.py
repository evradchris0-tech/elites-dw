"""M3 — parser de dates : inférence de convention (FR/US) et coquilles."""
import pandas as pd

from src.silver.parsers.dates import infer_dayfirst, parse_dates


def test_infere_jour_premier_quand_un_champ_depasse_12():
    dayfirst, conv = infer_dayfirst(["19/01/2024", "27/01/2024", "05/03/2024"])
    assert dayfirst is True
    assert conv.startswith("jour/mois")


def test_infere_mois_premier_pour_format_us():
    dayfirst, conv = infer_dayfirst(["01/31/2025", "02/15/2025"])
    assert dayfirst is False
    assert conv.startswith("mois/jour")


def test_defaut_quand_tout_est_ambigu():
    dayfirst, conv = infer_dayfirst(["05/01/2024", "03/04/2024"], default=True)
    assert dayfirst is True
    assert "défaut" in conv


def test_parse_applique_la_convention_jour_mois():
    parsed, rapport = parse_dates(["19/01/2024", "27/01/2024"])
    assert parsed[0] == pd.Timestamp(2024, 1, 19)
    assert rapport["n_illisibles"] == 0
    assert rapport["n_total"] == 2


def test_parse_format_us():
    parsed, rapport = parse_dates(["01/31/2025", "02/15/2025"])
    assert parsed[0] == pd.Timestamp(2025, 1, 31)
    assert rapport["convention"].startswith("mois/jour")


def test_parse_date_iso_vide_et_coquille():
    parsed, rapport = parse_dates(["2024-01-04 00:00:00", "29/04/20258", ""])
    assert parsed[0] == pd.Timestamp(2024, 1, 4)   # vraie date Excel
    assert pd.isna(parsed[1])                       # année 5 chiffres → illisible
    assert rapport["n_total"] == 2                  # la cellule vide ne compte pas
    assert rapport["n_illisibles"] == 1
