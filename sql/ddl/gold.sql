-- M5 — Modèle dimensionnel (constellation à 3 faits), adapté aux données réelles.
-- Remplace la section gold ébauchée dans sql/01_tables.sql (hypothèses non tenues :
-- fact_caisse sur-modélisé, dim_agence non peuplable). Voir docs/modele_dimensionnel.md.
-- Idempotent : on repart d'un schéma gold propre à chaque exécution.

DROP SCHEMA IF EXISTS gold CASCADE;
CREATE SCHEMA gold;

-- ============================ DIMENSIONS ============================

-- Dimension date : continue, sans trou, sur toute la période couverte.
CREATE TABLE gold.dim_date (
    date_id        INTEGER PRIMARY KEY,          -- AAAAMMJJ
    date_complete  DATE    NOT NULL,
    annee          INTEGER NOT NULL,
    mois           INTEGER NOT NULL,
    mois_nom       TEXT    NOT NULL,
    trimestre      INTEGER NOT NULL,
    jour           INTEGER NOT NULL,
    jour_semaine   TEXT    NOT NULL
);

-- Client pseudonymisé (le lien prospect ↔ vente tient via le pseudonyme déterministe).
CREATE TABLE gold.dim_client (
    client_id   SERIAL PRIMARY KEY,
    pseudonyme  TEXT NOT NULL UNIQUE,            -- CLI_xxxxxxxxxxxx
    telephone   TEXT                             -- TEL_xxxxxxxxxxxx (peut être NULL)
);

-- Agent, historisé en SCD Type 2 (attribut suivi : agence).
CREATE TABLE gold.dim_agent (
    agent_id    SERIAL PRIMARY KEY,
    nom_agent   TEXT NOT NULL,
    agence      TEXT,                            -- attribut historisé
    date_debut  DATE NOT NULL DEFAULT DATE '1900-01-01',
    date_fin    DATE,                            -- NULL = ligne active
    actif       BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (nom_agent, date_debut)
);

CREATE TABLE gold.dim_compagnie (
    compagnie_id  SERIAL PRIMARY KEY,
    nom_compagnie TEXT NOT NULL UNIQUE
);

CREATE TABLE gold.dim_canal (
    canal_id  SERIAL PRIMARY KEY,
    nom_canal TEXT NOT NULL UNIQUE               -- lieu / canal de prospection
);

CREATE TABLE gold.dim_type_visa (
    type_visa_id  SERIAL PRIMARY KEY,
    nom_type_visa TEXT NOT NULL UNIQUE
);

CREATE TABLE gold.dim_destination (
    destination_id SERIAL PRIMARY KEY,
    nom_destination TEXT NOT NULL UNIQUE
);

CREATE TABLE gold.dim_demarcheur (
    demarcheur_id  SERIAL PRIMARY KEY,
    nom_demarcheur TEXT NOT NULL UNIQUE
);

CREATE TABLE gold.dim_categorie_sortie (
    categorie_sortie_id SERIAL PRIMARY KEY,
    nom_categorie       TEXT NOT NULL UNIQUE
);

-- ============================== FAITS ==============================

-- Grain : un contact prospecté.
CREATE TABLE gold.fact_prospection (
    prospection_id  SERIAL PRIMARY KEY,
    date_id         INTEGER REFERENCES gold.dim_date(date_id),
    client_id       INTEGER REFERENCES gold.dim_client(client_id),
    agent_id        INTEGER REFERENCES gold.dim_agent(agent_id),
    canal_id        INTEGER REFERENCES gold.dim_canal(canal_id),
    type_visa_id    INTEGER REFERENCES gold.dim_type_visa(type_visa_id),
    destination_id  INTEGER REFERENCES gold.dim_destination(destination_id),
    statut_prospect TEXT,
    statut_dossier  TEXT,
    nombre_relances INTEGER,
    dv              NUMERIC
);

-- Grain : un billet émis.
CREATE TABLE gold.fact_vente (
    vente_id        SERIAL PRIMARY KEY,
    date_id         INTEGER REFERENCES gold.dim_date(date_id),
    client_id       INTEGER REFERENCES gold.dim_client(client_id),
    agent_id        INTEGER REFERENCES gold.dim_agent(agent_id),
    compagnie_id    INTEGER REFERENCES gold.dim_compagnie(compagnie_id),
    demarcheur_id   INTEGER REFERENCES gold.dim_demarcheur(demarcheur_id),
    numero_billet   TEXT,
    tarif_sans_dv   NUMERIC,
    tarif_avec_dv   NUMERIC,
    dv              NUMERIC,
    commission      NUMERIC,
    commission_iata NUMERIC,
    frais_emission  NUMERIC,
    ca_de_ventes    NUMERIC
);

-- Grain : une sortie de caisse (décaissement).
CREATE TABLE gold.fact_sortie_caisse (
    sortie_id           SERIAL PRIMARY KEY,
    date_id             INTEGER REFERENCES gold.dim_date(date_id),
    categorie_sortie_id INTEGER REFERENCES gold.dim_categorie_sortie(categorie_sortie_id),
    motif               TEXT,
    montant             NUMERIC NOT NULL
);
