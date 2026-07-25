# Dictionnaire de données — Élites Voyages

> Établi au profilage des fichiers (M1). Le mapping *variante → canonique* ci-dessous
> alimentera `src/silver/column_mapping.yaml` (M3). Données synthétiques pour l'instant
> (voir `docs/inventaire_sources.md`), mais la structure reflète les schémas réels visés.

## Prospection — grain : un contact

15 colonnes, ordre positionnel stable (A→O) ; seuls les **libellés** dérivent d'un fichier à l'autre.

| Canonique | Variantes observées | Cible (Silver / Gold) |
|---|---|---|
| `date` | Date, DATE | date |
| `nom_prenom` | Nom et prenom, NOM ET PRENOM, Noms | texte → dim_client (pseudonymisé M2) |
| `lieu_prospection` | Lieu de prospection, LIEU DE PROSPECTION | texte normalisé → dim_canal |
| `statut_prospect` | statut prospect, Statut prospect, STATUT PROSPECT | texte |
| `telephone` | Numero, NUMERO, Telephone, Tel | texte (pseudonymisé M2) |
| `type_visa` | Type Visa, TYPE VISA | texte → dim_type_visa |
| `statut_dossier` | Statut, STATUT | texte normalisé |
| `destination` | Pays/ville destination, PAYS/VILLE DESTINATION, destination | texte → dim_destination |
| `aeroport_depart` | Aeroport depart, AEROPORT DEPART | texte normalisé |
| `dates_voyage` | Dates de voyage, DATE DE VOYAGE | date |
| `commentaires` | Commentaires, COMMENTAIRES | texte |
| `date_rdv` | Date de RDV, DATE DE RDV, Date de rendez-vous | date |
| `dv` | DV | montant (nettoyage `k`/`K`/`20K+10K`/`!!!!`) |
| `nombre_relances` | Nombre de relances, NOMBRE DE RELANCES | entier |
| `maj` | MAJ, M.A.J | date |

## Ventes — grain : un billet

Colonnes stables : `Date`, `Noms`, `Parcours`, `Compagnie`, `Numero de billet`, `Tarif sans DV`,
`Tarif avec DV`, `Commission`, `Commissions IATA`, `Frais emission`, `Demarcheur`, `CA de ventes`, `Agent`.

Règles arithmétiques (réconciliation) :
- `DV = Tarif avec DV − Tarif sans DV` (marge agence)
- **`CA de ventes = DV + Commission + Commissions IATA + Frais emission`** (revenu agence)
- Ligne `GRAND TOTAL XAF` = somme des `CA de ventes` du mois → **oracle** de réconciliation (retirée en Silver).

## Sorties de caisse — grain : un décaissement

`Date`/`DATE`, `MOTIF`, puis le montant **ventilé dans l'une des 6 colonnes-catégories** (il n'y a
pas de colonne « catégorie » : elle se déduit de la colonne où figure le montant).

Catégories (+ variantes de libellé) : `DEPENSES` ; `VERSEMENT BANCAIRE` /
`VERSEMENT /VIREMENT /DEPOSIT BANCAIRE` ; `VIREMENT COMPTE IATA` ; `SALAIRE` ;
`SORTIES PROMOTEURS` / `SORTIE PROMOTEURS` ; `APPROVISIONNEMENT CAISSE`.

## Catalogue d'anomalies (issu du profilage)

| Anomalie | Source(s) | Règle de nettoyage retenue (couche) |
|---|---|---|
| Dates hétérogènes FR / **US `MM/JJ/AA`** / coquille `20258` | Prospection | inférer la convention par colonne (jour > 12), sinon défaut + avertissement (Silver) |
| Montant sale (`73K`, `20k`, `175K+5K`, `!!!!`, vide) | Prospection `DV` | tokeniser + multiplicateurs + somme ; sinon NULL **compté** (Silver) |
| Lignes de total / sous-total | Prospection (`SOUS TOTAL`), Ventes (`GRAND TOTAL XAF`) | filtrer (Silver) — conservées en Bronze |
| Doublons ~4 % (mise à jour du statut → `visa ok`) | Prospection | clé métier + conserver la dernière MAJ (Silver) |
| Lignes vides ~2 % | Prospection | déjà ignorées à l'ingestion (Bronze) |
| Téléphones avec espaces (`6 52 13 12 44`) | Prospection | normaliser (Silver, avant pseudonymisation) |
| Texte libre (lieux, statuts, destinations, aéroports) | Prospection | tables de correspondance (Silver) |
| En-tête flottante (L7–L12) / colonne de départ variable | Caisse | détection dynamique — **faite en Bronze** (`header_detection`) |
| Catégorie déduite de la position de colonne | Caisse | dépivoter → (`categorie_sortie`, `montant`) (Silver/Gold) |
| Dérive des noms de colonnes | Prospection + Caisse | `column_mapping.yaml` (Silver) |
