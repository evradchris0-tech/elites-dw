# Élites Voyages — Entrepôt de données & pipeline ETL

Système décisionnel pour Élites Voyages (billetterie aérienne + assistance visa, deux agences).
Architecture médaillon PostgreSQL (`bronze` → `silver` → `gold`) + ETL Python + restitution Streamlit.

Ce dépôt a été généré par un agent Cowork qui n'avait pas accès à un shell au moment de la génération.
**Les commandes ci-dessous n'ont pas encore été exécutées** — à faire toi-même dans Antigravity, dans l'ordre.

## État d'avancement

| Étape | Statut |
|---|---|
| 0 — Outils | Fichiers prêts, commandes à exécuter (voir ci-dessous) |
| 1 — Structure du projet | ✅ Fait (ce dépôt) |
| 2 — Environnement virtuel | À exécuter |
| 3 — Git + GitHub | Git local à initialiser ; push géré par toi (`evradchris0-tech`) |
| 4 — Base + schémas médaillon | Script SQL prêt (`sql/01_tables.sql`), à exécuter |
| 5 — Inventaire des sources | Bloqué : en attente des fichiers Excel réels dans `data/sources/` |
| 6 — Profilage | Bloqué : idem |
| 7 — Modèle dimensionnel | Ébauché dans `sql/01_tables.sql` (gold), à affiner après profilage |
| 8-13 | Bloqués : nécessitent les fichiers réels et/ou confirmations métier (voir plus bas) |

## Étape 0 — Vérifier les outils

```bash
python --version
git --version
psql --version
```

```bash
git config --global user.name "evradchris0-tech"
git config --global user.email "evradchris0@gmail.com"
```

## Étape 2 — Environnement virtuel

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
pip freeze > requirements.txt   # pour figer les versions exactes une fois installé
```

## Étape 3 — Git local

Le `.gitignore` et la structure sont déjà en place. Reste à faire :

```bash
git init
git add .
git commit -m "chore: initialisation du projet"
git branch -M main
git remote add origin https://github.com/evradchris0-tech/elites-dw.git
git push -u origin main
```

(Crée d'abord le dépôt vide `elites-dw` sous le compte `evradchris0-tech` sur GitHub.)

## Étape 4 — Base de données

1. Dans DBeaver/psql, connecte-toi à PostgreSQL (`localhost:5432`, utilisateur `postgres`).
2. Crée la base :
   ```sql
   CREATE DATABASE elites_dw;
   ```
3. Reconnecte-toi à `elites_dw`, puis exécute `sql/01_tables.sql` (crée les schémas `bronze`/`silver`/`gold`, la table de rejets, et le modèle dimensionnel `gold`).
4. Copie `.env.example` vers `.env`, renseigne ton mot de passe PostgreSQL réel. **`.env` n'est jamais commité** (voir `.gitignore`).

## Étape 5 et suivantes — bloquées

Les étapes 5 (inventaire), 6 (profilage), 8-13 (ETL bronze/silver/gold, orchestration, interface, validation) nécessitent :
- les fichiers Excel réels de prospection / ventes / caisse, à déposer dans `data/sources/{prospection,ventes,caisse}/` ;
- la confirmation des règles métier ci-dessous.

Une fois les fichiers déposés, relance la conversation : le pipeline (`src/etl/`) et l'interface (`src/interface/app.py`) sont déjà écrits en squelette et seront complétés/affinés à partir des données réelles (mapping de colonnes, règles de nettoyage).

## Points à confirmer avec l'agence (ne pas deviner)

- Formule exacte du CA — hypothèse actuelle dans `src/etl/gold.py::compute_ca` : `tarif + DV + commission + commission IATA + frais d'émission`. `DV` = marge ajoutée par l'agence ? À confirmer.
- Grain d'une ligne de prospection : une ligne par étape/relance, ou une ligne = un dossier mis à jour ?
- Codes de prospection restants (`A.A`, `AKC`) — seul `A.R` = Ambassade de Russie est confirmé.
- Traitement de la caisse : à ne lancer qu'après validation de ventes et prospection.

## Structure

```
elites-dw/
├── data/sources/{prospection,ventes,caisse}/   # fichiers Excel bruts (ignorés par Git)
├── notebooks/                                   # profilage.ipynb
├── sql/                                         # 01_tables.sql
├── src/etl/                                     # db.py, bronze.py, silver.py, gold.py, run_pipeline.py
├── src/interface/                               # app.py (Streamlit)
├── docs/                                        # inventaire_sources.md, dictionnaire_donnees.md
├── logs/                                        # journaux d'exécution du pipeline
├── requirements.txt
├── .env.example
└── README.md
```
