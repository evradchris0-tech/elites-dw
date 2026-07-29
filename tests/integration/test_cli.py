"""M7 — la CLI reconstruit tout l'entrepôt de zéro, et il se réconcilie (DoD : make etl).

Intégration : base locale + fichiers sources. Non exécuté en CI.
"""
from typer.testing import CliRunner

from src.cli import app
from src.db import get_engine
from src.load.loader import reconciliation_ventes


def test_cli_all_reconstruit_un_entrepot_reconcilie():
    result = CliRunner().invoke(app, ["all"])
    assert result.exit_code == 0, result.output
    assert reconciliation_ventes(get_engine())["ecart"] == 0.0
