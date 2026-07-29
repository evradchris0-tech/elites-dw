"""M9 — accès au LLM, derrière une interface **swappable**.

Phase de test : Google Gemini (offre gratuite). Le reste de l'agent (garde-fous,
executor, API) ne dépend PAS du fournisseur : changer de LLM = fournir une autre
implémentation de `LLMClient`. Passage à Anthropic/« pro » plus tard = 1 ligne.
"""
from __future__ import annotations

from typing import Protocol

from src.config import get_settings


class LLMClient(Protocol):
    """Contrat minimal attendu par l'agent : une question de prompt → du texte."""

    def generate(self, prompt: str) -> str: ...


class GeminiClient:
    """Client Gemini (SDK google-genai). Modèle Flash = palier gratuit."""

    def __init__(self, model: str = "gemini-flash-latest", api_key: str | None = None) -> None:
        from google import genai  # import paresseux : inutile pour les tests de garde-fous

        self._client = genai.Client(api_key=api_key or get_settings().gemini_api_key)
        self._model = model

    def generate(self, prompt: str) -> str:
        response = self._client.models.generate_content(model=self._model, contents=prompt)
        return (response.text or "").strip()


def get_llm() -> LLMClient:
    """Fournit le client LLM configuré (Gemini en phase de test)."""
    return GeminiClient()
