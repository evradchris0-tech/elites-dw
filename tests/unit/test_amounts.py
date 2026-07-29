"""M3 — parser de montants : dizaines de cas réels (future annexe du mémoire).

Chaque valeur bizarre rencontrée dans les fichiers doit être ajoutée ici.
"""
import pytest

from src.silver.parsers.amounts import parse_montant


@pytest.mark.parametrize(
    "brut,attendu",
    [
        # notation K / M
        ("73K", 73000),
        ("20k", 20000),
        ("2M", 2000000),
        # additions
        ("20K+10K", 30000),
        ("175K+5K", 180000),
        ("20K + 10K", 30000),
        # séparateurs de milliers
        ("1.500.000", 1500000),
        ("20 000", 20000),
        ("1,500,000", 1500000),
        # entiers bruts (ventes, DV numérique)
        ("62500", 62500),
        ("702000", 702000),
        (95300, 95300),
        (743000.0, 743000),
        # placeholders / vide => None (comptés, jamais devinés)
        ("", None),
        ("   ", None),
        ("—", None),
        ("-", None),
        ("!!!!", None),
        ("N/A", None),
        ("RAS", None),
        (None, None),
        # partiellement illisible => tout le montant est None
        ("20K+abc", None),
        ("abc", None),
    ],
)
def test_parse_montant(brut, attendu):
    resultat = parse_montant(brut)
    assert resultat == (float(attendu) if attendu is not None else None)


def test_type_de_retour_est_float_ou_none():
    assert isinstance(parse_montant("73K"), float)
    assert parse_montant("!!!!") is None
