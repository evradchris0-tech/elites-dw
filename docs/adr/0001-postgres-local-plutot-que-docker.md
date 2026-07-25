# ADR 0001 — PostgreSQL local plutôt que Docker (phase de construction)

- **Statut** : Accepté
- **Date** : 2026-07-25
- **Modules concernés** : M0 (socle), M6 (chargement), M8 (Metabase)

## Contexte

Le plan de construction (§3) préconise Docker (`postgres:16` + Metabase) pour faire
de la base « une ligne de configuration versionnée, reproductible à l'identique », ce
qui est aussi un argument de reproductibilité pour le mémoire.

Constat sur la machine de développement (2026-07-25) :
- Docker : le binaire existe (`C:\Windows\system32\docker`) mais `docker --version`
  ne renvoie rien — Docker Desktop n'est pas opérationnel (démon non démarré).
- PostgreSQL **17.4** est installé localement et fonctionnel : connexion réussie en
  authentification *trust* sur `localhost:5432` avec le superuser `postgres`.

## Options envisagées

- **A — Installer / démarrer Docker Desktop**, conforme au plan.
- **B — Utiliser le PostgreSQL 17.4 local** déjà disponible.

## Décision

**Option B** pour la phase de construction. L'architecture médaillon, le schéma et le
code d'accès (SQLAlchemy) sont strictement identiques ; seule l'enveloppe d'exécution
de la base change. La bascule ultérieure vers Docker ne touchera pas le code.

## Conséquences

- **+** Démarrage immédiat, aucune dépendance Docker, aucun blocage.
- **−** L'argument « base = configuration versionnée » du mémoire est affaibli tant
  qu'un `docker-compose.yml` n'est pas fourni.
- **−** Metabase (M8) devra être lancé autrement (image Docker au moment voulu, JAR,
  ou service) — sans impact sur le pipeline ni l'entrepôt.
- **Réversibilité** : un `docker-compose.yml` (`postgres:16`) pourra être ajouté pour
  la démonstration/soutenance ; l'`URL SQLAlchemy` reste inchangée.
- **Version** : local = 17.4, plan = 16 — compatibles pour les fonctionnalités utilisées.
