"""M9 — orchestration de l'agent text-to-SQL, sous garde-fous.

Cycle : question → génération SQL (LLM) → validation statique (guardrails) →
exécution (rôle lecture seule) → **boucle d'auto-correction** (l'erreur est
renvoyée au LLM, 3 tentatives max) → restitution en français, avec la requête SQL
affichée pour vérification. Une question hors périmètre produit un **refus explicite**.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from loguru import logger

from src.agent import executor
from src.agent.guardrails import check_sql
from src.agent.llm import LLMClient, get_llm
from src.agent.prompt import build_prompt
from src.agent.schema_context import ALLOWED_TABLES, get_schema_ddl
from src.db import get_engine

_MAX_TENTATIVES = 3


@dataclass
class AgentResponse:
    question: str
    sql: str | None
    lignes: list[dict] | None
    reponse: str
    refus: bool
    tentatives: int


def _clean_sql(raw: str) -> str:
    """Retire les fences Markdown et le point-virgule final éventuels."""
    texte = raw.strip()
    if texte.startswith("```"):
        texte = texte.strip("`")
        if texte[:3].lower() == "sql":
            texte = texte[3:]
    return texte.strip().rstrip(";").strip()


def _resumer(df: pd.DataFrame) -> str:
    if df.empty:
        return "Aucun résultat."
    if df.shape == (1, 1):
        return f"Résultat : {df.iloc[0, 0]}"
    return f"{len(df)} ligne(s). Aperçu : {df.head(5).to_dict('records')}"


def ask(question: str, llm: LLMClient | None = None) -> AgentResponse:
    llm = llm or get_llm()
    ddl = get_schema_ddl(get_engine())
    prompt = build_prompt(question, ddl)
    erreur: str | None = None

    for tentative in range(1, _MAX_TENTATIVES + 1):
        courant = prompt
        if erreur is not None:
            courant += f"\n-- La requête précédente a échoué : {erreur}\n-- Corrige-la.\nSQL:"

        brut = llm.generate(courant)
        if brut.strip().upper().startswith("REFUS"):
            return AgentResponse(
                question, None, None,
                "Question hors périmètre : je réponds seulement sur les ventes, "
                "la prospection et la caisse.",
                refus=True, tentatives=tentative,
            )

        sql = _clean_sql(brut)
        garde = check_sql(sql, ALLOWED_TABLES)
        if not garde.ok:
            erreur = f"garde-fou — {garde.reason}"
            logger.warning("Tentative {} rejetée : {}", tentative, garde.reason)
            continue

        try:
            df = executor.execute(garde.sql)
        except Exception as exc:  # noqa: BLE001 - l'erreur est renvoyée au LLM pour correction
            erreur = str(exc).splitlines()[0][:200]
            logger.warning("Tentative {} — erreur SQL : {}", tentative, erreur)
            continue

        logger.info("Réponse en {} tentative(s).", tentative)
        return AgentResponse(
            question, garde.sql, df.to_dict("records"), _resumer(df),
            refus=False, tentatives=tentative,
        )

    return AgentResponse(
        question, None, None,
        f"Je n'ai pas réussi à produire une requête valide après {_MAX_TENTATIVES} tentatives.",
        refus=False, tentatives=_MAX_TENTATIVES,
    )
