"""M1 — lecture Bronze : en-tête détecté, colonnes d'origine, fidélité (sans base)."""
import openpyxl

from src.bronze.reader import read_sheet


def _ws(rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row, start=1):
            if val is not None:
                ws.cell(row=r, column=c, value=val)
    return ws


def test_read_sheet_titre_entete_ligne_vide_et_total():
    ws = _ws(
        [
            ["FICHE DE PROSPECTION - AGENT B 2024", None, None],  # L1 titre
            [None, None, None],                                   # L2 vide
            ["Date", "Telephone", "DV"],                          # L3 en-tête (renommé)
            ["19/01/2024", "699000111", "73K"],                   # L4 donnée
            [None, None, None],                                   # L5 vide -> ignorée
            ["SOUS TOTAL", None, "180000"],                       # L6 total -> conservé (fidèle)
        ]
    )
    df = read_sheet(ws)

    # colonnes d'origine conservées (dérive résolue plus tard, en Silver) + source_row
    assert list(df.columns) == ["Date", "Telephone", "DV", "source_row"]
    # ligne vide ignorée, ligne de total conservée
    assert len(df) == 2
    assert df.iloc[0]["source_row"] == 4          # numéro de ligne Excel d'origine
    assert df.iloc[0]["DV"] == "73K"              # texte brut, aucune correction
    assert df.iloc[1]["Date"] == "SOUS TOTAL"     # total non retiré en Bronze


def test_read_sheet_tout_en_texte():
    import datetime

    ws = _ws([["Date", "DV"], [datetime.datetime(2024, 1, 4), 62500]])
    df = read_sheet(ws)
    assert df.iloc[0]["DV"] == "62500"            # nombre -> texte
    assert df.iloc[0]["Date"].startswith("2024-01-04")
