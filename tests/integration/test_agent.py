"""M9 — orchestration de l'agent testée avec un LLM FACTICE (sans appeler Gemini).

Déterministe et gratuit : on injecte les « réponses » du LLM et on vérifie que
l'agent applique les garde-fous, exécute, se corrige, et refuse. Nécessite la base
(introspection du schéma + exécution en lecture seule) → tests/integration.
"""
from src.agent.agent import ask


class FakeLLM:
    """LLM factice : renvoie des réponses préprogrammées, ignore le prompt."""

    def __init__(self, reponses):
        self._reponses = list(reponses)
        self._i = 0

    def generate(self, prompt: str) -> str:
        reponse = self._reponses[min(self._i, len(self._reponses) - 1)]
        self._i += 1
        return reponse


def test_question_valide_execute_et_repond():
    agent = FakeLLM(["SELECT count(*) FROM gold.fact_vente"])
    r = ask("combien de ventes ?", llm=agent)
    assert not r.refus
    assert r.tentatives == 1
    assert "LIMIT" in r.sql.upper()          # LIMIT injecté par le garde-fou
    assert r.lignes and r.lignes[0]["count"] == 2164


def test_refus_hors_perimetre():
    r = ask("quel temps fera-t-il demain ?", llm=FakeLLM(["REFUS"]))
    assert r.refus
    assert r.sql is None


def test_auto_correction_apres_rejet_garde_fou():
    # 1er essai : table hors périmètre (rejetée) ; 2e essai : requête valide
    agent = FakeLLM(["SELECT * FROM bronze.ventes_raw", "SELECT count(*) FROM gold.fact_vente"])
    r = ask("combien de ventes ?", llm=agent)
    assert not r.refus
    assert r.tentatives == 2                 # la boucle d'auto-correction a rattrapé
