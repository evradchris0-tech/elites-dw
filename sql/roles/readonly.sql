-- M6 — Rôle lecture seule de l'agent (M9). Garde-fou d'infrastructure le plus
-- important du projet : l'agent n'accède QU'au schéma gold (anonymisé), en SELECT.
-- Mot de passe local de dev — à changer pour un déploiement réel.

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'elites_readonly') THEN
        CREATE ROLE elites_readonly LOGIN PASSWORD 'readonly';
    END IF;
END
$$;

-- Connexion à la base, rien de plus.
GRANT CONNECT ON DATABASE elites_dw TO elites_readonly;

-- SELECT uniquement, et uniquement sur gold.
GRANT USAGE ON SCHEMA gold TO elites_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA gold TO elites_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA gold GRANT SELECT ON TABLES TO elites_readonly;

-- Aucun accès à bronze/silver (données brutes / avant anonymisation complète).
REVOKE ALL ON SCHEMA bronze FROM elites_readonly;
REVOKE ALL ON SCHEMA silver FROM elites_readonly;
REVOKE ALL ON ALL TABLES IN SCHEMA bronze FROM elites_readonly;
REVOKE ALL ON ALL TABLES IN SCHEMA silver FROM elites_readonly;
