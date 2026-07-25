# Élites Voyages — Architecture décisionnelle

Système décisionnel pour **Élites Voyages** (billetterie aérienne + assistance visa, deux agences) :
un entrepôt de données **médaillon** (Bronze → Silver → Gold) sous PostgreSQL, alimenté par un
pipeline ETL Python, et — artefact principal du mémoire — un **agent conversationnel text-to-SQL**
qui répond en français à des questions métier via une API FastAPI, sous garde-fous.

> **Référence de construction : [docs/PLAN_CONSTRUCTION.md](docs/PLAN_CONSTRUCTION.md)** — le projet
> est découpé en 11 modules (M0 → M10). Pour chacun : But / Principe / Entrées→Sorties / Ce qu'on écrit /
> Tests / *Definition of Done*. **Règle absolue : on ne démarre pas un module tant que le précédent n'a
> pas atteint son *Definition of Done*.**

## Principes directeurs

1. **On ne corrige jamais une donnée là où on la lit.** Bronze est une photographie fidèle du fichier
   source ; toute correction vit dans Silver, sous forme de règle écrite et testée (chaîne auditable).
2. **Tout est rejouable** (idempotence) : effacer la base puis relancer une commande reconstruit
   exactement le même entrepôt.
3. **L'agent n'a jamais les clés** : il interroge la base via un compte en lecture seule, sur un
   périmètre de tables déclaré. La sécurité est dans l'infrastructure, pas dans le prompt.

## État d'avancement

| Module | Sujet | Statut |
|---|---|---|
| M0 | Socle : dépôt, environnement, base | 🚧 en cours |
| M1 | Bronze — ingestion brute | ⏳ bloqué (fichiers Excel réels absents de `data/raw/`) |
| M2 | Anonymisation | ⏳ |
| M3 | Silver — normalisation | ⏳ |
| M4 | Qualité de données | ⏳ |
| M5 | Gold — modèle dimensionnel | ⏳ |
| M6 | Chargement PostgreSQL | ⏳ |
| M7 | Orchestration (CLI) | ⏳ |
| M8 | Restitution (Metabase) | ⏳ |
| M9 | Agent text-to-SQL + API | ⏳ |
| M10 | Évaluation A/B | ⏳ |

À partir de M1, le pipeline a besoin des fichiers Excel réels (prospection / ventes / caisse), à
déposer dans `data/raw/` (jamais versionnés — voir `.gitignore`).

## Environnement (spécifique à cette machine)

Deux écarts au plan, assumés et documentés :

- **Python 3.14** — le plan visait 3.11/3.12 → voir [ADR 0002](docs/adr/0002-python-3-14-plutot-que-3-11-3-12.md).
- **PostgreSQL 17.4 local** — le plan visait Docker `postgres:16` → voir [ADR 0001](docs/adr/0001-postgres-local-plutot-que-docker.md).

## Démarrage

```bash
# 1. Environnement virtuel
.venv\Scripts\activate
pip install -r requirements.txt

# 2. Configuration
copy .env.example .env        # puis renseigner PSEUDONYMIZATION_KEY, ANTHROPIC_API_KEY…

# 3. Base de données (créée en M0)
#   psql -U postgres -c "CREATE DATABASE elites_dw;"
#   psql -U postgres -d elites_dw -f sql/01_tables.sql

# 4. Vérifications
pytest tests/unit             # unitaires (sans base)
pytest tests/integration      # intégration : nécessite la base locale (SELECT 1, schémas médaillon)
ruff check .                  # lint
```

> `make` n'est pas disponible sur cette machine : l'orchestration passera par la CLI Typer (M7).
> Un `Makefile` reste fourni pour les environnements qui disposent de `make` (dont la CI).

## Structure

```
elites-dw/
├── docs/
│   ├── PLAN_CONSTRUCTION.md          # la référence (11 modules)
│   ├── adr/                          # décisions d'architecture (dont les écarts au plan)
│   ├── dictionnaire_donnees.md       # produit au profilage (M3)
│   └── inventaire_sources.md         # produit à la réception des fichiers (M1)
├── data/{raw,anonymized,samples}/    # raw/anonymized ignorés ; samples versionnés
├── sql/                              # DDL du schéma médaillon (01_tables.sql)
├── src/
│   ├── config.py                     # configuration typée (pydantic-settings)
│   ├── etl/                          # squelette hérité — migré module par module
│   └── interface/                    # Streamlit hérité — remplacé par Metabase (M8)
├── tests/{unit,integration,fixtures}/
├── .github/workflows/ci.yml          # ruff + pytest à chaque push
├── .pre-commit-config.yaml
├── pyproject.toml                    # ruff + pytest
└── requirements.txt                  # figé (pip freeze)
```

## Sécurité

Aucune donnée réelle, aucun nom de client, aucune clé d'API dans le dépôt. `.env` et tout `*.xlsx`
sont ignorés (seuls les échantillons anonymisés de `data/samples/` sont versionnés). Un secret poussé
sur GitHub reste dans l'historique : en cas d'accident, **révoquer la clé chez le fournisseur**.
