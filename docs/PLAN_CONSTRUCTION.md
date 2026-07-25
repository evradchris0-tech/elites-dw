# Plan de construction — Architecture décisionnelle Élites Voyages

Document de travail technique. Il décrit **ce que nous construisons**, dans quel ordre, avec quels
tests, et comment le tracer sur GitHub.

> **Copie versionnée du plan.** Deux décisions dévient du plan d'origine sur la machine de
> développement, assumées et documentées :
> - Base : **PostgreSQL 17.4 local** au lieu de Docker `postgres:16` → [ADR 0001](adr/0001-postgres-local-plutot-que-docker.md)
> - Interpréteur : **Python 3.14** au lieu de 3.11/3.12 → [ADR 0002](adr/0002-python-3-14-plutot-que-3-11-3-12.md)

## 0. Comment lire ce document

Le projet est découpé en **11 modules** (M0 à M10). Chaque module est décrit selon la même grille :

| Rubrique | Ce qu'elle répond |
|---|---|
| **But** | Pourquoi ce module existe (en une phrase) |
| **Principe** | Comment il fonctionne, conceptuellement |
| **Entrées → Sorties** | Ce qu'il consomme, ce qu'il produit |
| **Ce qu'on écrit** | Les fichiers concrets à créer |
| **Tests** | Ce qui prouve que le module marche |
| **Definition of Done** | La condition objective de passage au module suivant |

**La règle absolue : on ne commence pas un module tant que le précédent n'a pas atteint son
Definition of Done.** C'est ce qui empêche un projet de six semaines de finir en un tas de code à
moitié écrit.

## 1. Vue d'ensemble : ce que nous construisons

```
FICHIERS SOURCES (Excel / Google Sheets)
journaux de prospection · ventes mensuelles · sorties de caisse
              │
              ▼
   ┌───────────────────────┐
M1 │ BRONZE — ingestion    │ copie fidèle + traçabilité
   │ (aucune correction)   │
   └───────────┬───────────┘
               ▼
   ┌───────────────────────┐
M2 │ ANONYMISATION         │ pseudonymisation déterministe
   └───────────┬───────────┘
               ▼
   ┌───────────────────────┐
M3 │ SILVER — normalisation│ dates, montants, colonnes, doublons
   └───────────┬───────────┘
               ▼
   ┌───────────────────────┐
M4 │ QUALITÉ               │ règles + rapport (mesure de H1)
   └───────────┬───────────┘
               ▼
   ┌───────────────────────┐
M5 │ GOLD — modèle         │ dimensions + 3 tables de faits
M6 │ CHARGEMENT PostgreSQL │ DDL + upsert idempotent
   └───────────┬───────────┘
               │
   ┌───────────┴───────────┐
   ▼                       ▼
┌───────────┐   ┌──────────────────┐
│ M8 BI     │   │ M9 AGENT         │ text-to-SQL + garde-fous
│ Metabase  │   │ FastAPI          │
└───────────┘   └────────┬─────────┘
                         ▼
                ┌──────────────────┐
            M10 │ ÉVALUATION       │ protocole A/B → H3
                └──────────────────┘

M0 = socle (dépôt, environnement, base) · M7 = orchestration (tout rejouer d'une commande)
```

Trois idées structurent l'ensemble, à avoir en tête en permanence :

1. **On ne corrige jamais une donnée là où on l'a lue.** Bronze est une photographie fidèle du
   fichier source, verrues comprises. Toute correction vit dans Silver, sous forme de règle écrite et
   testée. C'est ce qui rend la chaîne auditable : on peut toujours répondre à « d'où sort ce chiffre ? ».
2. **Tout doit pouvoir être rejoué.** On efface la base, on relance une commande, on retrouve
   exactement le même entrepôt. C'est la propriété d'**idempotence**, et c'est la différence entre un
   script d'étudiant et un pipeline d'ingénieur.
3. **L'agent ne reçoit jamais les clés de la maison.** Il interroge la base via un compte en lecture
   seule, sur un périmètre de tables déclaré. La sécurité est dans l'infrastructure, pas dans la
   politesse du prompt.

## 2. Décisions figées, et la seule encore ouverte

**Figé** — Python/Pandas pour l'ETL ; PostgreSQL pour l'entrepôt ; architecture en médaillon
Bronze/Silver/Gold ; schéma en constellation à 3 tables de faits (Prospection, Vente, Sortie de
caisse) ; agent conversationnel text-to-SQL comme artefact principal ; pas de couche ML.

**Ouvert** — la restitution : Metabase ou FastAPI + React ?

- *Metabase* : dashboards en quelques heures, zéro code frontend, très présentable en soutenance.
  Mais ce n'est pas un artefact logiciel de conception propre.
- *FastAPI + React* : ancre visiblement la spécialité Ingénierie Logicielle, mais coûte facilement
  une semaine.

**Recommandation, compte tenu du calendrier :** Metabase pour les dashboards, et tout l'effort de
développement concentré sur l'agent + son API FastAPI. L'agent est déjà un artefact logiciel complet
(API, garde-fous, boucle d'auto-correction, banc d'évaluation) : il porte à lui seul la démonstration
Génie Logiciel. Un frontend React minimal peut être ajouté en dernier si le temps le permet.

## 3. Environnement et dépendances

### 3.1 Prérequis système

| Outil | Rôle | Vérification |
|---|---|---|
| Python 3.11 ou 3.12 | Langage du pipeline | `python --version` |
| Git | Versionnement | `git --version` |
| Docker Desktop | PostgreSQL et Metabase sans installation | `docker --version` |
| VS Code / Antigravity | Édition | — |
| DBeaver (optionnel) | Client graphique SQL | — |

*Écart sur cette machine : voir ADR 0001 (PostgreSQL local) et ADR 0002 (Python 3.14).*

### 3.2 Dépendances Python

Regroupées par rôle. **Ne figer aucune version à la main** : installer, vérifier, puis geler avec
`pip freeze > requirements.txt`.

```
# --- Lecture et manipulation des données ---
pandas            # manipulation tabulaire
openpyxl          # lecture des .xlsx
python-dateutil   # parsing de dates tolérant

# --- Base de données ---
sqlalchemy        # accès SQL depuis Python
psycopg[binary]   # pilote PostgreSQL

# --- Configuration et exécution ---
python-dotenv     # lecture du fichier .env
pydantic          # validation de la configuration
pydantic-settings # configuration typée
typer             # interface en ligne de commande
loguru            # journalisation lisible

# --- Qualité de données ---
pandera           # règles de validation sur DataFrames

# --- Agent conversationnel ---
sqlglot           # analyse syntaxique du SQL généré (garde-fou clé)
anthropic         # SDK du fournisseur de LLM retenu

# --- API ---
fastapi
uvicorn[standard] # serveur qui exécute l'API

# --- Tests et qualité de code ---
pytest
pytest-cov        # mesure de couverture de tests
ruff              # linter + formateur
pre-commit        # exécute les vérifications avant chaque commit
```

### 3.3 Mise en place (à faire une seule fois)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install pandas openpyxl sqlalchemy "psycopg[binary]" python-dotenv \
    pydantic pydantic-settings typer loguru pandera sqlglot anthropic \
    fastapi "uvicorn[standard]" pytest pytest-cov ruff pre-commit
pip freeze > requirements.txt
```

### 3.4 docker-compose.yml (référence — non utilisé sur cette machine, voir ADR 0001)

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: elites_dw
      POSTGRES_USER: etl_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    ports: ["5432:5432"]
    volumes: ["pgdata:/var/lib/postgresql/data"]
  metabase:
    image: metabase/metabase:latest
    ports: ["3000:3000"]
    depends_on: [postgres]
volumes:
  pgdata:
```

## 4. Structure du dépôt

```
elites-voyages-decisionnel/
├── README.md
├── .gitignore
├── .env.example
├── requirements.txt
├── docker-compose.yml
├── Makefile                    # raccourcis : make etl, make test, make eval
├── docs/
│   ├── PLAN_CONSTRUCTION.md
│   ├── dictionnaire_donnees.md
│   ├── modele_dimensionnel.md
│   └── adr/                    # décisions d'architecture
├── data/
│   ├── raw/                    # IGNORÉ PAR GIT — fichiers sources réels
│   ├── anonymized/             # IGNORÉ PAR GIT
│   └── samples/                # petits échantillons anonymisés, VERSIONNÉS
├── sql/
│   ├── ddl/                    # création des schémas et tables
│   └── roles/                  # création du rôle lecture seule de l'agent
├── src/
│   ├── config.py
│   ├── bronze/                 # M1
│   ├── anonymize/              # M2
│   ├── silver/                 # M3
│   │   └── parsers/            # dates, montants, téléphones, noms
│   ├── quality/                # M4
│   ├── gold/                   # M5
│   ├── load/                   # M6
│   ├── cli.py                  # M7
│   ├── agent/                  # M9
│   └── api/                    # M9
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/               # mini-fichiers Excel de test
└── eval/                       # M10
    ├── questions.yaml
    ├── gold_queries.sql
    └── run_eval.py
```

**.gitignore** (règle non négociable : aucune donnée réelle, aucun nom de client, aucune clé d'API
dans le dépôt) :

```
.venv/
__pycache__/
*.pyc
.env
data/raw/
data/anonymized/
*.xlsx
!data/samples/*.xlsx
.pytest_cache/
htmlcov/
```

Un secret poussé sur GitHub reste dans l'historique **même après suppression** du fichier. En cas
d'accident : révoquer immédiatement la clé chez le fournisseur, ne pas se contenter de la retirer.

## 5. Les modules

### M0 — Socle du projet

- **But.** Disposer d'un dépôt, d'un environnement et d'une base fonctionnels avant d'écrire la
  moindre ligne de logique métier.
- **Principe.** Un projet démarre par son infrastructure, pas par son code. Vingt minutes ici
  économisent des jours plus tard.
- **Ce qu'on écrit.** `.gitignore`, `.env.example`, `README.md`, `docker-compose.yml`,
  `src/config.py` (chargement typé via pydantic-settings), `Makefile`.
- **Tests.** `tests/unit/test_config.py` : la configuration se charge, et lève une erreur explicite
  si une variable obligatoire manque.
- **Definition of Done.** `docker compose up -d` démarre PostgreSQL ; un script Python s'y connecte
  et exécute `SELECT 1` ; `pytest` passe ; premier commit poussé sur GitHub.

### M1 — Bronze : ingestion brute

- **But.** Faire entrer les fichiers Excel dans le système **sans les corriger**, en conservant la
  trace de leur origine.
- **Principe.** Chaque ligne lue est augmentée de colonnes de traçabilité : nom du fichier, nom de la
  feuille, numéro de ligne d'origine, horodatage d'ingestion, empreinte du fichier. Difficulté propre
  aux sources : **en-têtes flottants** (la vraie ligne d'en-tête n'est pas toujours la première) et
  **blocs de tableaux empilés** dans une même feuille. On écrit un détecteur : on cherche la ligne
  qui maximise le nombre de cellules non vides ressemblant à des libellés connus, et on découpe la
  feuille aux lignes entièrement vides.
- **Entrées → Sorties.** `data/raw/*.xlsx` → tables du schéma `bronze` (tout en texte, aucun typage).
- **Ce qu'on écrit.** `src/bronze/reader.py`, `src/bronze/header_detection.py`, `src/bronze/ingest.py`.
- **Tests.** Détection d'en-tête sur trois dispositions différentes ; découpage d'une feuille à deux
  blocs ; colonnes de traçabilité présentes et non nulles ; nb de lignes ingérées = nb de lignes source.
- **Definition of Done.** Les trois familles de fichiers sont ingérées ; le total de lignes correspond
  aux fichiers source.

### M2 — Anonymisation

- **But.** Rendre les données exploitables académiquement sans exposer les clients de l'agence.
- **Principe. Pseudonymisation déterministe** : remplacer chaque nom par une empreinte calculée avec
  une clé secrète (HMAC-SHA256), tronquée en un identifiant du type `CLI_a3f9c1`. « Déterministe » =
  le même nom donne toujours le même code (indispensable pour rapprocher un prospect de sa vente). La
  clé secrète vit dans `.env`, jamais versionnée. Concerne : noms de clients, téléphones, emails. Ne
  concerne pas les noms des agents (données professionnelles internes — demander validation écrite à
  la direction).
- **Ce qu'on écrit.** `src/anonymize/pseudonymize.py`.
- **Tests.** Le même nom donne deux fois le même code ; deux noms différents donnent des codes
  différents ; aucun nom en clair ne subsiste (test par regex) ; variantes de casse/espaces
  (`"Jean DUPONT"` / `"jean dupont "`) donnent le même code.
- **Definition of Done.** Un jeu anonymisé complet existe dans `data/anonymized/`, et un échantillon
  de 30 lignes est versionné dans `data/samples/`.

### M3 — Silver : normalisation

- **But.** Transformer le chaos en tables propres, typées et unifiées. **Cœur technique du mémoire**,
  module qui porte H1.
- **Principe.** Quatre chantiers, chacun isolé dans un parser testable indépendamment :
  - **a) Dates.** `03/04/2025` est ambigu. Stratégie : pour chaque colonne de dates d'un fichier,
    chercher d'abord les valeurs non ambiguës (jour > 12) pour **inférer la convention du fichier**,
    puis l'appliquer à toute la colonne. Si rien ne tranche, convention par défaut + **avertissement
    journalisé**. Le nombre de colonnes non tranchées devient un indicateur du rapport qualité.
  - **b) Montants.** Gérer `"20K+10K"` (→ 30 000), `"1.500.000"`, `"20 000"`, `"2M"`, `"—"`, cellules
    vides. On tokenise, on applique les multiplicateurs, on somme. Toute valeur non interprétable est
    mise à NULL **et comptée**, jamais devinée silencieusement.
  - **c) Dérive de schéma.** Les colonnes changent de nom d'un agent/année à l'autre. Solution : un
    fichier `src/silver/column_mapping.yaml` associant chaque variante à un nom canonique. **Toute
    colonne inconnue déclenche une erreur explicite** — volontaire : on veut être prévenu.
  - **d) Déduplication.** Définir une clé métier par domaine (vente : numéro de billet ; à défaut :
    date + client + itinéraire + montant). Écarter les lignes de sous-total noyées dans les données.
- **Entrées → Sorties.** Schéma `bronze` → schéma `silver` (typé, colonnes canoniques).
- **Ce qu'on écrit.** `src/silver/parsers/{dates,amounts,phones,names}.py` ;
  `src/silver/column_mapping.yaml` ; `src/silver/dedup.py` ; `src/silver/transform.py`.
- **Tests.** Effort de test concentré ici. `@pytest.mark.parametrize` pour couvrir des dizaines de
  cas réels extraits des vrais fichiers. Chaque valeur bizarre rencontrée est ajoutée à la liste — qui
  devient une annexe du mémoire prouvant empiriquement l'hétérogénéité.

  ```python
  @pytest.mark.parametrize(
      "brut,attendu",
      [
          ("20K+10K", 30000),
          ("1.500.000", 1500000),
          ("20 000", 20000),
          ("2M", 2000000),
          ("", None),
          ("—", None),
      ],
  )
  def test_parse_montant(brut, attendu):
      assert parse_montant(brut) == attendu
  ```
- **Definition of Done.** Les trois domaines sont normalisés ; le taux de lignes rejetées est connu et
  documenté par cause.

### M4 — Qualité de données

- **But.** Mesurer, plutôt qu'affirmer, que les données sont exploitables. Produit **le chiffre qui
  valide ou invalide H1**.
- **Principe.** Règles déclaratives (schémas pandera) vérifiées à chaque exécution : types attendus,
  valeurs obligatoires, plages admissibles (montant positif, date entre 2022 et aujourd'hui), unicité
  des clés métier, cohérence arithmétique (`CA = DV + commissions + frais d'émission`). Produit un
  **rapport de qualité** (Markdown/HTML horodaté) indiquant par source : lignes lues, intégrées,
  rejetées et pourquoi. Le **taux d'intégration** est la mesure directe de H1.
- **Ce qu'on écrit.** `src/quality/schemas.py`, `src/quality/rules.py`, `src/quality/report.py`.
- **Tests.** Un jeu volontairement corrompu est rejeté par la bonne règle ; un jeu propre passe ; le
  rapport est bien généré.
- **Definition of Done.** Un rapport de qualité est produit à chaque exécution du pipeline et archivé.

### M5 — Gold : modèle dimensionnel

- **But.** Organiser les données propres selon le modèle en constellation conçu pour l'analyse.
- **Principe.** Distinctions à maîtriser pour la soutenance :
  - **Table de dimension** = le contexte (qui, quoi, où, quand). Peu de lignes, beaucoup de colonnes.
  - **Table de faits** = l'événement mesurable, ce qu'on additionne. Beaucoup de lignes, peu de colonnes.
  - **Grain** = ce que représente une ligne de fait. À déclarer par écrit avant de coder.
  - Grains retenus : `fait_prospection` = un contact prospecté ; `fait_vente` = un billet émis ;
    `fait_sortie_caisse` = une sortie de caisse.
  - **Dimensions conformes** (partagées) : `dim_date`, `dim_client`, `dim_agent`, `dim_agence`,
    `dim_compagnie`, `dim_destination`, `dim_canal`, `dim_service`, `dim_categorie_sortie`.
  - **Clé de substitution** : identifiant technique entier par dimension, indépendant de la clé métier.
  - **SCD Type 2** sur `dim_agent` **uniquement** : quand un agent change d'agence, on ferme l'ancienne
    ligne (`date_fin`) et on en crée une nouvelle (l'historique reste juste).
- **Ce qu'on écrit.** `src/gold/dimensions.py`, `src/gold/facts.py`, `src/gold/scd2.py`,
  `sql/ddl/gold.sql`, `docs/modele_dimensionnel.md`.
- **Tests.** Aucune clé étrangère orpheline ; `dim_date` continue et sans trou ; un changement d'agence
  produit deux lignes SCD2 dont une seule active ; grains respectés (pas de doublon sur la clé métier).
- **Definition of Done.** Le modèle est peuplé et le diagramme du schéma est exporté (Figure 3.x du mémoire).

### M6 — Chargement PostgreSQL

- **But.** Écrire l'entrepôt en base, de façon rejouable.
- **Principe. Upsert** (`INSERT ... ON CONFLICT (cle) DO UPDATE`) : rend le chargement **idempotent**.
  Créer aussi le **rôle en lecture seule** de l'agent (M9) : utilisateur PostgreSQL avec le seul droit
  `SELECT` sur le schéma `gold`. C'est le garde-fou le plus important du projet, pour quatre lignes de SQL.
- **Ce qu'on écrit.** `src/load/loader.py`, `sql/ddl/`, `sql/roles/readonly.sql`.
- **Tests. Idempotence** — charger deux fois d'affilée, nb de lignes identique. **Réconciliation** — le
  CA total de `fait_vente` égale au centime près le total calculé sur le fichier Excel source (le test
  le plus convaincant du projet).
- **Definition of Done.** Entrepôt peuplé ; les deux tests passent.

### M7 — Orchestration

- **But.** Rejouer toute la chaîne d'une seule commande.
- **Principe.** Une CLI (Typer) exposant `ingest`, `transform`, `load`, `all`, avec journalisation
  structurée et gestion propre des erreurs. Pas d'Airflow (disproportionné) : Makefile + CLI suffisent.
- **Ce qu'on écrit.** `src/cli.py`, `Makefile`.
- **Tests.** Intégration : sur `data/samples/`, `python -m src.cli all` reconstruit un entrepôt de test
  complet et conforme.
- **Definition of Done.** `make etl` reconstruit l'entrepôt de zéro sans intervention manuelle.

### M8 — Restitution (Metabase)

- **But.** Rendre les indicateurs visibles pour l'agence.
- **Principe.** Metabase se branche sur le schéma `gold`. Cinq indicateurs alignés sur la stratégie
  commerciale 2025 : personnes prospectées, nouveaux clients acquis, ventes réalisées, taux de
  conversion, chiffre d'affaires — par agent, agence, mois, segment. Créer une **couche de vues SQL**
  (`sql/views/`) entre les tables et Metabase : les définitions d'indicateurs sont écrites une fois, en
  SQL versionné (un même indicateur signifie la même chose partout).
- **Tests.** Chaque vue testée : son résultat égale un calcul de référence sur les données d'échantillon.
- **Definition of Done.** Un tableau de bord fonctionnel, présenté à Rose, retours consignés par écrit.

### M9 — Agent conversationnel text-to-SQL

- **But.** Permettre à un non-technicien de poser une question en français et d'obtenir une réponse
  chiffrée. **Artefact logiciel principal.**
- **Principe — le cycle :**
  1. Réception de la question en français.
  2. Construction du prompt : DDL du schéma `gold` (tables, colonnes, types, clés étrangères) enrichi
     de descriptions métier, + 5 à 8 exemples question → SQL.
  3. Génération de la requête SQL par le LLM.
  4. **Validation statique (garde-fou central)** : analyse via sqlglot **sans exécuter** ; rejet de
     tout ce qui n'est pas exactement un `SELECT` (pas de `INSERT`/`UPDATE`/`DELETE`/`DROP`, pas
     d'instructions multiples, pas de table hors périmètre).
  5. Injection d'un `LIMIT` s'il est absent.
  6. Exécution sous le rôle lecture seule, avec `statement_timeout`.
  7. **Boucle d'auto-correction** : en cas d'erreur SQL, message renvoyé au LLM — 3 tentatives max,
     puis abandon avec un message honnête.
  8. Restitution en français, avec la requête SQL affichée pour vérification.
  - **L'agent doit savoir refuser** : une question hors périmètre (« quel temps fera-t-il demain ? »)
    produit un refus explicite, pas une requête inventée. Le taux de refus correct est une métrique M10.
- **Ce qu'on écrit.** `src/agent/{schema_context,prompt,guardrails,executor,agent}.py` ;
  `src/api/main.py` (endpoint `POST /ask`).
- **Tests.** Chaque garde-fou testé isolément (un `DROP TABLE` rejeté, un `SELECT` hors périmètre
  rejeté, une requête sans `LIMIT` en reçoit un, deux instructions enchaînées rejetées). Sans appeler
  le LLM : on injecte des chaînes SQL directement dans la fonction de validation.
- **Definition of Done.** Une question en français retourne une réponse correcte ; les tests de
  garde-fous passent tous.

### M10 — Évaluation de l'agent (validation de H3)

- **But.** Mesurer la fiabilité de l'agent, avec et sans garde-fous. **Contribution scientifique propre.**
- **Principe.** Protocole expérimental :
  - **a) Corpus.** 50 à 60 questions métier réelles, co-construites avec Rose, réparties en catégories
    (filtre simple, agrégation, jointure, comparaison temporelle, question ambiguë, hors périmètre).
    Chaque question a une requête SQL de référence écrite à la main. **Corpus figé avant toute mesure**
    (antériorité visible dans l'historique Git).
  - **b) Conditions.** A : agent sans garde-fous (prompt nu). B : agent complet. Mêmes questions, même modèle.
  - **c) Métriques.** Taux de SQL valide ; taux d'exactitude d'exécution ; taux d'hallucination ; taux
    de refus correct (hors périmètre) ; nb moyen de tentatives ; latence moyenne.
  - **d) Précaution.** Un LLM n'est pas déterministe : chaque condition exécutée **trois fois**,
    résultats en moyenne avec dispersion.
- **Ce qu'on écrit.** `eval/questions.yaml`, `eval/gold_queries.sql`, `eval/run_eval.py`, `eval/results/`.
- **Definition of Done.** Un tableau de résultats A vs B, avec analyse des échecs par catégorie (cœur
  du chapitre 4).

## 6. Stratégie de tests

La pyramide, du plus nombreux au plus rare :

| Niveau | Quoi | Combien | Vitesse |
|---|---|---|---|
| Unitaires | Une fonction isolée : parsers, garde-fous | ~70 % | millisecondes |
| Qualité de données | Règles pandera sur les DataFrames | ~15 % | secondes |
| Intégration | Pipeline complet sur `data/samples/` | ~10 % | dizaines de secondes |
| Métier | Réconciliation, idempotence | quelques-uns | secondes |

- **Fixture** — jeu de données de test préparé, réutilisable : mini-fichiers Excel dans
  `tests/fixtures/` reproduisant chaque anomalie réelle.
- **Test de non-régression** — chaque bug trouvé donne d'abord lieu à un test qui échoue, puis à la
  correction (TDD par le bug).

Commandes : `pytest` ; `pytest --cov=src --cov-report=html` pour la couverture. Viser 80 % sur
`src/silver/parsers/` et `src/agent/guardrails.py` (endroits où les bugs coûtent cher). Pas 100 % partout.

## 7. Git et GitHub

- **7.1** L'historique Git est une preuve datée et infalsifiable de la démarche (ordre de construction,
  date de gel du corpus d'évaluation, réaction aux difficultés).
- **7.2 Conventional Commits** : `type(portée): description à l'impératif`. Types : `feat`, `fix`,
  `test`, `docs`, `refactor`, `perf`, `chore`. Ex. `feat(silver): parser de montants gérant 20K+10K`.
- **7.3 Branches** : `main` reste toujours fonctionnelle ; tout travail sur une branche, puis Pull
  Request (même seul — force la relecture, trace le raisonnement).
- **7.4 SemVer** : `vMAJEUR.MINEUR.CORRECTIF`. Jalons : v0.1.0 Bronze+Silver · v0.2.0 Gold+chargement ·
  v0.3.0 orchestration+BI · v0.4.0 agent · v1.0.0 évaluation complète.
- **7.5 Intégration continue** : `.github/workflows/ci.yml` exécute `ruff check` puis `pytest` à chaque
  push (pastille verte/rouge = signal de maturité).
- **7.6 pre-commit** : formatage, détection de secrets, détection de fichiers volumineux avant chaque
  commit (empêche matériellement de committer un `.xlsx` de clients ou une clé d'API).

## 8. Calendrier

Fin juillet, soutenance en septembre. Cinq semaines de construction, rédaction en parallèle.

| Semaine | Modules | Tag | Section du mémoire (en parallèle) |
|---|---|---|---|
| S1 | M0, M1, M2 | — | §3.2 architecture technique |
| S2 | M3, M4 | v0.1.0 | §3.3 ETL et normalisation (le gros morceau) |
| S3 | M5, M6 | v0.2.0 | §3.4 modèle dimensionnel |
| S4 | M7, M8 | v0.3.0 | §3.5 orchestration et restitution |
| S5 | M9, M10 | v0.4.0 puis v1.0.0 | §3.6 agent et §4 évaluation |

**Règle de sécurité :** si à la fin de S3 l'entrepôt n'est pas peuplé et réconcilié, on abandonne M8
(dashboards) et on va directement à M9. L'agent et son évaluation sont **non négociables** (ils portent
le titre et H3). Les dashboards sont un confort.

## 9. Glossaire

- **Analyse syntaxique (parsing).** Transformer un texte en structure exploitable. sqlglot analyse le
  SQL pour l'inspecter avant exécution.
- **Clé de substitution (surrogate key).** Identifiant technique entier généré par l'entrepôt,
  indépendant de la clé métier.
- **Clé métier (natural key).** Identifiant du monde réel : numéro de billet, matricule d'agent.
- **Constellation.** Modèle dimensionnel à plusieurs tables de faits partageant des dimensions communes.
- **Conventional Commits.** Convention de nommage des messages de commit rendant l'historique exploitable.
- **Couverture (coverage).** Pourcentage de lignes de code exécutées par les tests.
- **DDL.** Instructions SQL qui définissent la structure (`CREATE TABLE`, `ALTER TABLE`), par opposition
  au DML (`INSERT`, `UPDATE`, `DELETE`).
- **Décision d'architecture (ADR).** Note courte figeant une décision : contexte, options, choix,
  conséquences.
- **Dérive de schéma.** Évolution non contrôlée de la structure d'une source (colonnes qui
  apparaissent/disparaissent/changent de nom). Problème central de ces fichiers.
- **Dimension conforme.** Dimension partagée par plusieurs faits avec la même définition (analyses croisées).
- **Empreinte (hash).** Chaîne de longueur fixe calculée à partir d'un contenu (détecter un changement,
  pseudonymiser).
- **Environnement virtuel (venv).** Dossier isolant les bibliothèques Python d'un projet.
- **ETL.** Extract, Transform, Load — transformations avant le chargement.
- **Grain.** Ce que représente exactement une ligne d'une table de faits. Se déclare avant de modéliser.
- **Hallucination.** Production par un LLM d'un élément inexistant (table/colonne absente du schéma).
- **Idempotence.** Propriété d'une opération répétable sans changer le résultat.
- **Intégration continue (CI).** Exécution automatique des tests à chaque envoi de code.
- **Journalisation (logging).** Enregistrement horodaté de ce que fait le programme.
- **Linter.** Outil signalant erreurs et écarts de style sans exécuter le code (ruff ici).
- **Médaillon.** Organisation en trois couches : Bronze (brut), Silver (nettoyé), Gold (modélisé).
- **Non-régression.** Test garantissant qu'un bug corrigé ne réapparaît pas.
- **Pinner.** Figer les versions exactes des dépendances (reproductibilité).
- **Pseudonymisation.** Remplacement d'un identifiant direct par un code, réversible avec la clé (≠
  anonymisation, irréversible).
- **Pull Request.** Demande de fusion d'une branche, espace de relecture avant intégration.
- **Reproductibilité.** Capacité d'un tiers à obtenir les mêmes résultats depuis le même dépôt.
- **SCD Type 2.** Historisation : quand un attribut de dimension change, on clôt l'ancienne ligne et on
  en crée une nouvelle (exactitude historique).
- **SemVer.** Versionnement sémantique `MAJEUR.MINEUR.CORRECTIF`.
- **Test d'intégration.** Vérifie que plusieurs modules fonctionnent ensemble.
- **Text-to-SQL.** Traduction automatique d'une question en langage naturel vers une requête SQL.
- **Traçabilité (data lineage).** Capacité à remonter d'une valeur affichée jusqu'à sa source exacte.
- **Upsert.** Insérer si absent, mettre à jour sinon.

## 10. Correspondance modules → mémoire

| Module | Section | Ce qu'il démontre |
|---|---|---|
| M1–M3 | §3.3 | **H1** — normalisation de sources hétérogènes |
| M4 | §4.2 | Taux d'intégration : la mesure de H1 |
| M5 | §3.4 | **H2** — constellation et processus hétérogènes |
| M6 | §4.2 | Réconciliation : preuve d'exactitude |
| M7 | §3.5 | Reproductibilité |
| M8 | §4.3 | Indicateurs restitués vs KPI de la stratégie 2025 |
| M9 | §3.6 | L'artefact logiciel (ancrage Génie Logiciel) |
| M10 | §4.4 | **H3** — fiabilité mesurée avec/sans garde-fous |

Aucun module n'est orphelin, aucune hypothèse n'est sans module.
