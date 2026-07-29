"""M9 — construction du prompt text-to-SQL : DDL de gold + exemples + question.

Le prompt injecte le schéma gold (noms/colonnes/types) enrichi de descriptions
métier, plus des exemples question→SQL, et impose de répondre `REFUS` hors périmètre.
"""
from __future__ import annotations

# Exemples question → SQL (few-shot) sur le schéma gold.
FEW_SHOT = [
    ("Combien de billets vendus au total ?", "SELECT count(*) FROM gold.fact_vente"),
    ("Chiffre d'affaires total des ventes ?", "SELECT sum(ca_de_ventes) FROM gold.fact_vente"),
    (
        "Chiffre d'affaires par compagnie, du plus élevé au plus faible",
        "SELECT c.nom_compagnie, sum(v.ca_de_ventes) AS ca FROM gold.fact_vente v "
        "JOIN gold.dim_compagnie c ON c.compagnie_id = v.compagnie_id "
        "GROUP BY c.nom_compagnie ORDER BY ca DESC",
    ),
    (
        "Nombre de ventes par mois en 2024",
        "SELECT d.mois, count(*) AS nb FROM gold.fact_vente v "
        "JOIN gold.dim_date d ON d.date_id = v.date_id "
        "WHERE d.annee = 2024 GROUP BY d.mois ORDER BY d.mois",
    ),
    (
        "Top 5 des agents par chiffre d'affaires",
        "SELECT a.nom_agent, sum(v.ca_de_ventes) AS ca FROM gold.fact_vente v "
        "JOIN gold.dim_agent a ON a.agent_id = v.agent_id "
        "GROUP BY a.nom_agent ORDER BY ca DESC LIMIT 5",
    ),
    (
        "Total des décaissements par catégorie",
        "SELECT cat.nom_categorie, sum(s.montant) AS total FROM gold.fact_sortie_caisse s "
        "JOIN gold.dim_categorie_sortie cat ON cat.categorie_sortie_id = s.categorie_sortie_id "
        "GROUP BY cat.nom_categorie ORDER BY total DESC",
    ),
]

_SYSTEM = """Tu traduis une question en français en UNE requête SQL PostgreSQL en LECTURE SEULE,
sur le schéma `gold` d'un entrepôt de données d'une agence de voyages.

Règles STRICTES :
- Réponds UNIQUEMENT par la requête SQL : pas de texte, pas de balise Markdown,
  pas de point-virgule final.
- Utilise EXCLUSIVEMENT les tables `gold` ci-dessous (jamais bronze/silver,
  ni table système).
- Un seul SELECT. Jamais INSERT / UPDATE / DELETE / DROP / ALTER.
- Si la question est hors périmètre (sans rapport avec ces données), réponds EXACTEMENT : REFUS

Schéma disponible (gold) :
{ddl}

Exemples :
{exemples}
"""


def build_prompt(question: str, ddl: str) -> str:
    exemples = "\n".join(f"Q: {q}\nSQL: {sql}" for q, sql in FEW_SHOT)
    return _SYSTEM.format(ddl=ddl, exemples=exemples) + f"\nQ: {question}\nSQL:"
