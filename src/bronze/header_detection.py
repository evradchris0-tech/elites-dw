"""Détection de l'en-tête (ligne + colonne de départ) d'une feuille Excel.

Problème réel : la vraie ligne d'en-tête n'est pas toujours la première
(titre au-dessus, lignes vides), et les données ne commencent pas toujours en
colonne A (sorties de caisse : départ en A, B ou C selon la feuille). On repère
la ligne qui maximise le nombre de cellules ressemblant à des libellés connus.
"""
from __future__ import annotations

import unicodedata

# Libellés connus — TOUTES les variantes observées (casse, renommages, dérive).
# Sert uniquement à *reconnaître* une ligne d'en-tête, pas à la mapper : le
# mapping canonique est traité en M3 (src/silver/column_mapping.yaml).
KNOWN_HEADER_TOKENS = {
    # --- prospection ---
    "date", "nom et prenom", "noms", "lieu de prospection", "statut prospect",
    "numero", "telephone", "tel", "type visa", "statut",
    "pays/ville destination", "destination", "aeroport depart", "dates de voyage",
    "date de voyage", "commentaires", "date de rdv", "date de rendez-vous",
    "dv", "nombre de relances", "maj", "m.a.j",
    # --- ventes ---
    "parcours", "compagnie", "numero de billet", "tarif sans dv", "tarif avec dv",
    "commission", "commissions iata", "frais emission", "demarcheur",
    "ca de ventes", "agent",
    # --- caisse ---
    "motif", "depenses", "versement bancaire",
    "versement /virement /deposit bancaire", "virement compte iata", "salaire",
    "sorties promoteurs", "sortie promoteurs", "approvisionnement caisse",
}


def normalize_label(value) -> str:
    """Minuscule, sans accents, espaces normalisés — pour comparer des libellés."""
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.split())


def _row_label_score(row: list) -> int:
    return sum(1 for cell in row if normalize_label(cell) in KNOWN_HEADER_TOKENS)


def detect_header(rows: list[list], max_scan: int = 20, min_score: int = 2) -> tuple[int, int]:
    """Retourne (ligne_en_tete, colonne_depart) en base 1 (convention Excel).

    `rows` : lignes de la feuille (listes de valeurs), indexées à partir de 0.
    Lève ValueError si aucune ligne ne ressemble à un en-tête connu.
    """
    best_row, best_score = -1, 0
    for i, row in enumerate(rows[:max_scan]):
        score = _row_label_score(row)
        if score > best_score:
            best_row, best_score = i, score
    if best_row < 0 or best_score < min_score:
        raise ValueError(f"Aucune ligne d'en-tête détectée (score max={best_score}).")
    header = rows[best_row]
    start_col = next(j for j, cell in enumerate(header) if str(cell or "").strip() != "")
    return best_row + 1, start_col + 1
