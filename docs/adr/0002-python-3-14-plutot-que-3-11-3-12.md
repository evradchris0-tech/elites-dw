# ADR 0002 — Python 3.14 plutôt que 3.11 / 3.12

- **Statut** : Accepté
- **Date** : 2026-07-25
- **Modules concernés** : M0 (socle) et l'ensemble du pipeline

## Contexte

Le plan de construction (§3.1) recommande **Python 3.11 ou 3.12**. La machine de
développement dispose de **Python 3.14.0** (interpréteur système *et* environnement
virtuel `.venv` déjà créé, avec pandas / numpy installés et fonctionnels).

## Options envisagées

- **A — Installer un Python 3.11/3.12** et recréer intégralement le `.venv`.
- **B — Rester en 3.14** et documenter l'écart.

## Décision

**Option B**. Le `.venv` existant fonctionne ; recréer l'environnement imposerait
d'installer une autre version de Python pour un bénéfice nul en phase de construction.

## Conséquences

- **+** Aucune réinstallation, aucun risque de casser un environnement fonctionnel.
- **−** Léger risque de compatibilité sur des bibliothèques récentes. Surveillé à
  l'installation (points d'attention : `pandera`, `sqlglot`, `psycopg[binary]`).
- **Reproductibilité** : garantie par un `requirements.txt` **figé** (`pip freeze`)
  sur Python 3.14 — un tiers reproduit l'environnement à l'identique.
- **Réversibilité** : le code ne dépend d'aucune nouveauté de 3.14 ; un retour vers
  3.12 reste possible en recréant le venv à partir du `requirements.txt`.
