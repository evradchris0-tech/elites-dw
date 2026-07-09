-- Élites Voyages — elites_dw
-- À exécuter une fois connecté à la base elites_dw (après CREATE DATABASE elites_dw;)

CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

-- ============================================================
-- BRONZE : les tables bronze.*_raw (prospection_raw, ventes_raw,
-- caisse_raw) sont créées dynamiquement par src/etl/bronze.py via
-- pandas.to_sql(), avec les colonnes telles qu'elles existent dans
-- les fichiers sources. Elles ne sont pas prédéfinies ici : leur
-- schéma dépend des fichiers réels, encore non profilés (étape 6).
-- ============================================================

-- ============================================================
-- SILVER : table de rejets, commune aux trois sources.
-- Les tables silver.prospection / silver.ventes / silver.caisse
-- seront créées par src/etl/silver.py une fois le mapping de
-- colonnes réel connu (étape 6 - profilage). Ne pas les figer ici
-- avant d'avoir vu les fichiers, pour éviter d'inventer un schéma.
-- ============================================================

CREATE TABLE IF NOT EXISTS silver.rejets (
    id              SERIAL PRIMARY KEY,
    source_table    TEXT NOT NULL,       -- ex: 'bronze.ventes_raw'
    raw_data        JSONB NOT NULL,      -- ligne brute rejetée
    motif_rejet     TEXT NOT NULL,       -- ex: 'date illisible', 'montant invalide'
    rejected_at     TIMESTAMP NOT NULL DEFAULT now()
);

-- ============================================================
-- GOLD : modèle dimensionnel (constellation à 3 faits).
-- Grain : Prospection = un contact ; Vente = un billet ; Caisse = une écriture.
-- ============================================================

CREATE TABLE IF NOT EXISTS gold.dim_date (
    date_id         INTEGER PRIMARY KEY,      -- format YYYYMMDD
    date_complete   DATE NOT NULL,
    annee           INTEGER NOT NULL,
    mois            INTEGER NOT NULL,
    mois_nom        TEXT NOT NULL,
    trimestre       INTEGER NOT NULL,
    jour            INTEGER NOT NULL,
    jour_semaine    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS gold.dim_agence (
    agence_id       SERIAL PRIMARY KEY,
    nom_agence      TEXT NOT NULL UNIQUE,
    ville           TEXT
);

CREATE TABLE IF NOT EXISTS gold.dim_agent (
    agent_id        SERIAL PRIMARY KEY,
    nom_agent       TEXT NOT NULL,
    agence_id       INTEGER REFERENCES gold.dim_agence(agence_id),
    UNIQUE (nom_agent, agence_id)
);

CREATE TABLE IF NOT EXISTS gold.dim_client (
    client_id       SERIAL PRIMARY KEY,
    nom             TEXT NOT NULL,
    telephone       TEXT
);

CREATE TABLE IF NOT EXISTS gold.dim_compagnie (
    compagnie_id    SERIAL PRIMARY KEY,
    nom_compagnie   TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS gold.dim_destination (
    destination_id  SERIAL PRIMARY KEY,
    ville           TEXT,
    pays            TEXT,
    code_aeroport   TEXT,
    UNIQUE (ville, code_aeroport)
);

CREATE TABLE IF NOT EXISTS gold.dim_canal (
    canal_id        SERIAL PRIMARY KEY,
    nom_canal       TEXT NOT NULL UNIQUE   -- canal/lieu de prospection
);

CREATE TABLE IF NOT EXISTS gold.dim_service (
    service_id      SERIAL PRIMARY KEY,
    nom_service     TEXT NOT NULL UNIQUE   -- ex: billetterie, visa
);

CREATE TABLE IF NOT EXISTS gold.dim_type_visa (
    type_visa_id    SERIAL PRIMARY KEY,
    nom_type_visa   TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS gold.dim_demarcheur (
    demarcheur_id   SERIAL PRIMARY KEY,
    nom_demarcheur  TEXT NOT NULL UNIQUE
);

-- Fait : Prospection (grain = un contact)
CREATE TABLE IF NOT EXISTS gold.fact_prospection (
    prospection_id  SERIAL PRIMARY KEY,
    date_id         INTEGER REFERENCES gold.dim_date(date_id),
    client_id       INTEGER REFERENCES gold.dim_client(client_id),
    agent_id        INTEGER REFERENCES gold.dim_agent(agent_id),
    agence_id       INTEGER REFERENCES gold.dim_agence(agence_id),
    canal_id        INTEGER REFERENCES gold.dim_canal(canal_id),
    type_visa_id    INTEGER REFERENCES gold.dim_type_visa(type_visa_id),
    destination_id  INTEGER REFERENCES gold.dim_destination(destination_id),
    statut_prospect TEXT,
    statut_dossier  TEXT,
    nombre_relances INTEGER,
    date_rdv        DATE,
    commentaire     TEXT
);

-- Fait : Vente (grain = un billet vendu)
CREATE TABLE IF NOT EXISTS gold.fact_vente (
    vente_id            SERIAL PRIMARY KEY,
    date_id             INTEGER REFERENCES gold.dim_date(date_id),
    client_id           INTEGER REFERENCES gold.dim_client(client_id),
    agent_id            INTEGER REFERENCES gold.dim_agent(agent_id),
    agence_id           INTEGER REFERENCES gold.dim_agence(agence_id),
    compagnie_id        INTEGER REFERENCES gold.dim_compagnie(compagnie_id),
    destination_id      INTEGER REFERENCES gold.dim_destination(destination_id),
    demarcheur_id       INTEGER REFERENCES gold.dim_demarcheur(demarcheur_id),
    numero_billet       TEXT,
    tarif_sans_dv       NUMERIC,
    tarif_avec_dv       NUMERIC,
    dv                  NUMERIC,
    commission          NUMERIC,
    commission_iata     NUMERIC,
    frais_emission      NUMERIC,
    ca                  NUMERIC   -- calculé par src/etl/gold.py::compute_ca (formule à confirmer)
);

-- Fait : Caisse (grain = une écriture, encaissement ou décaissement)
CREATE TABLE IF NOT EXISTS gold.fact_caisse (
    caisse_id           SERIAL PRIMARY KEY,
    date_id             INTEGER REFERENCES gold.dim_date(date_id),
    agence_id           INTEGER REFERENCES gold.dim_agence(agence_id),
    type_mouvement      TEXT NOT NULL,   -- 'encaissement' | 'decaissement'
    numero_billet       TEXT,
    compagnie_id        INTEGER REFERENCES gold.dim_compagnie(compagnie_id),
    designation         TEXT,
    beneficiaire        TEXT,
    montant             NUMERIC NOT NULL,
    mode_paiement       TEXT,
    solde_initial       NUMERIC,
    solde_final         NUMERIC
);
