"""M9 — garde-fous : validation statique du SQL généré, AVANT toute exécution.

Le garde-fou central du projet. On analyse la requête avec sqlglot (sans l'exécuter)
et on rejette tout ce qui n'est pas exactement une lecture (`SELECT`) sur le périmètre
gold déclaré : pas d'INSERT/UPDATE/DELETE/DROP, pas d'instructions multiples, pas de
table hors périmètre. Un `LIMIT` est injecté s'il manque. La sécurité est ici (statique),
pas dans la politesse du prompt.
"""
from __future__ import annotations

from dataclasses import dataclass

import sqlglot
from sqlglot import exp


@dataclass
class GuardrailResult:
    ok: bool
    sql: str | None
    reason: str


def enforce_limit(statement: exp.Expression, limit: int = 100) -> str:
    """Ajoute un LIMIT si absent ; retourne le SQL (dialecte postgres)."""
    try:
        if statement.args.get("limit") is None:
            statement = statement.limit(limit)
    except Exception:  # noqa: BLE001 - certaines formes (UNION) n'acceptent pas .limit()
        pass
    return statement.sql(dialect="postgres")


def _out_of_scope_tables(statement: exp.Expression, allowed: frozenset[str]) -> set[str]:
    ctes = {c.alias_or_name.lower() for c in statement.find_all(exp.CTE)}
    hors = set()
    for table in statement.find_all(exp.Table):
        name = (table.name or "").lower()
        schema = (table.db or "").lower()
        if name in ctes:
            continue
        if schema and schema != "gold":
            hors.add(f"{schema}.{name}")  # tout schéma autre que gold est interdit
        elif name and name not in allowed:
            hors.add(name)  # table gold inconnue / hors liste blanche
    return hors


def check_sql(
    sql: str, allowed_tables: frozenset[str], default_limit: int = 100
) -> GuardrailResult:
    """Valide une requête. Retourne (ok, sql_sécurisé, motif)."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except Exception as exc:  # noqa: BLE001 - erreur d'analyse = rejet
        return GuardrailResult(False, None, f"SQL non analysable : {exc}")

    if not statements:
        return GuardrailResult(False, None, "Aucune instruction SQL.")
    if len(statements) > 1:
        return GuardrailResult(False, None, "Plusieurs instructions ne sont pas autorisées.")

    statement = statements[0]
    if not isinstance(statement, (exp.Select, exp.Union)):
        return GuardrailResult(
            False, None, f"Seul un SELECT est autorisé (reçu : {type(statement).__name__})."
        )

    hors = _out_of_scope_tables(statement, allowed_tables)
    if hors:
        return GuardrailResult(False, None, f"Table(s) hors périmètre : {sorted(hors)}")

    return GuardrailResult(True, enforce_limit(statement, default_limit), "OK")
