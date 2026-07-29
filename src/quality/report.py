"""M4 — rapport de qualité horodaté (Markdown), produit à chaque exécution du pipeline.

Par source : lignes lues / intégrées / rejetées (et pourquoi), taux d'intégration
(= mesure directe de H1), et résultat de la validation des schémas pandera.
"""

from __future__ import annotations

import datetime
import os

import pandas as pd
from loguru import logger

from src.db import get_engine
from src.silver.transform import run as transform_run

from .rules import integration_stats
from .schemas import validate

_REPORT_DIR = "reports"
_SOURCES = ("prospection", "ventes", "caisse")


def _rejets_par_cause(transform_report: dict) -> str:
    if not transform_report:
        return "—"
    morceaux = [
        f"{transform_report.get('totaux_retires', 0)} totaux",
        f"{transform_report.get('doublons_retires', 0)} doublons",
    ]
    return ", ".join(morceaux)


def _section_qualite_detaillee(source: str, transform_report: dict) -> list[str]:
    lignes = [f"### {source}"]
    dates = transform_report.get("dates", {})
    if dates:
        lignes.append("- Dates illisibles par colonne :")
        for col, stat in dates.items():
            lignes.append(f"  - `{col}` : {stat['n_illisibles']} / {stat['n_total']}")
    montants = transform_report.get("montants", {})
    if montants:
        lignes.append("- Montants illisibles par colonne :")
        for col, n in montants.items():
            lignes.append(f"  - `{col}` : {n}")
    return lignes


def _write_markdown(path: str, horodatage: str, rows: list[dict]) -> None:
    out = [f"# Rapport de qualité — {horodatage}", ""]

    out += [
        "## Taux d'intégration (mesure de H1)",
        "",
        "| Source | Lues (bronze) | Intégrées (silver) | Taux | Rejets |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        st = r["integration"]
        out.append(
            f"| {r['source']} | {st['lues']} | {st['integrees']} | "
            f"{st['taux'] * 100:.1f} % | {_rejets_par_cause(r['transform'])} |"
        )

    out += [
        "",
        "## Validation des schémas (pandera)",
        "",
        "| Source | Statut | Violations | Règles en échec |",
        "|---|---|---|---|",
    ]
    for r in rows:
        v = r["validation"]
        regles = "; ".join(f"{k} ({n})" for k, n in v["par_regle"].items()) or "—"
        out.append(f"| {r['source']} | {v['statut']} | {v['violations']} | {regles} |")

    out += ["", "## Qualité détaillée (Silver)", ""]
    for r in rows:
        out += _section_qualite_detaillee(r["source"], r["transform"])
        out.append("")

    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(out) + "\n")


def generate_report(rebuild: bool = True, out_dir: str = _REPORT_DIR) -> dict:
    """Reconstruit Silver (idempotent) puis produit et archive le rapport de qualité."""
    engine = get_engine()
    transform_summary = transform_run() if rebuild else {}

    rows = []
    for source in _SOURCES:
        df = pd.read_sql_table(source, engine, schema="silver")
        rows.append(
            {
                "source": source,
                "integration": integration_stats(engine, source),
                "validation": validate(source, df),
                "transform": transform_summary.get(source, {}),
            }
        )

    os.makedirs(out_dir, exist_ok=True)
    horodatage = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    path = os.path.join(out_dir, f"qualite_{datetime.datetime.now():%Y%m%d_%H%M%S}.md")
    _write_markdown(path, horodatage, rows)
    logger.info("Rapport de qualité écrit : {}", path)

    return {
        "rapport": path,
        "sources": {
            r["source"]: {"integration": r["integration"], "validation": r["validation"]}
            for r in rows
        },
    }


if __name__ == "__main__":
    import json

    print(json.dumps(generate_report(), indent=2, ensure_ascii=False))
