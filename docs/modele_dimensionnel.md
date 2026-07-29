# Modèle dimensionnel — Élites Voyages (Gold)

Schéma en **constellation** : trois tables de faits partageant des dimensions conformes.
DDL : [`sql/ddl/gold.sql`](../sql/ddl/gold.sql). Construction : `src/gold/`.

## Grains (déclarés avant modélisation)

| Fait | Grain (une ligne = …) | Mesures |
|---|---|---|
| `fact_prospection` | un **contact** prospecté | `dv`, `nombre_relances` |
| `fact_vente` | un **billet** émis | `tarif_sans_dv`, `tarif_avec_dv`, `dv`, `commission`, `commission_iata`, `frais_emission`, `ca_de_ventes` |
| `fact_sortie_caisse` | un **décaissement** | `montant` |

## Dimensions conformes (clés de substitution)

`dim_date` (continue, sans trou), `dim_client` (pseudonyme + téléphone), `dim_agent`
(**SCD Type 2**), `dim_compagnie`, `dim_canal`, `dim_type_visa`, `dim_destination`,
`dim_demarcheur`, `dim_categorie_sortie`.

Chaque dimension porte un **identifiant technique entier** (SERIAL), indépendant de la
clé métier — ce qui isole l'entrepôt des changements côté source.

## SCD Type 2 (sur `dim_agent` uniquement)

Quand un agent change d'agence, on **ferme** sa ligne active (`date_fin`, `actif=false`)
et on en **ouvre** une nouvelle (`src/gold/scd2.py::apply_agence_change`). L'historique
reste exact : une vente de mars reste attribuée à l'agence de l'agent à cette date.

## Adaptations au réel (vs ébauche de `sql/01_tables.sql`)

Le modèle a été ajusté à ce que les données supportent réellement :
- **`fact_sortie_caisse` simplifié** : les sources ne contiennent que des décaissements
  ventilés par catégorie (ni encaissements, ni soldes, ni bénéficiaire). La catégorie est
  reconstruite depuis la **colonne** où figure le montant (dépivotage, M3).
- **`dim_agence` non peuplée** : aucune colonne « agence » dans les données. L'attribut
  `agence` existe dans `dim_agent` pour porter le SCD2, mais reste à renseigner (à
  confirmer avec l'agence). Les agents de prospection sont déduits du nom de fichier
  (`Agent A`/`Agent B`), ceux des ventes sont nommés en clair — d'où ~6 agents distincts.
- **`fact_vente` sans destination** : le champ source est un itinéraire (`YAO-CDG-YAO`),
  pas une destination atomique — dimension `dim_parcours` possible ultérieurement.

## Diagramme (constellation)

```mermaid
erDiagram
    dim_date ||--o{ fact_prospection : date_id
    dim_client ||--o{ fact_prospection : client_id
    dim_agent ||--o{ fact_prospection : agent_id
    dim_canal ||--o{ fact_prospection : canal_id
    dim_type_visa ||--o{ fact_prospection : type_visa_id
    dim_destination ||--o{ fact_prospection : destination_id

    dim_date ||--o{ fact_vente : date_id
    dim_client ||--o{ fact_vente : client_id
    dim_agent ||--o{ fact_vente : agent_id
    dim_compagnie ||--o{ fact_vente : compagnie_id
    dim_demarcheur ||--o{ fact_vente : demarcheur_id

    dim_date ||--o{ fact_sortie_caisse : date_id
    dim_categorie_sortie ||--o{ fact_sortie_caisse : categorie_sortie_id
```

## Vérifications (tests, `tests/integration/test_gold.py`)

- `dim_date` continue et sans trou entre la première et la dernière date ;
- aucune clé étrangère orpheline (garantie aussi par les contraintes `REFERENCES`) ;
- grain des ventes respecté (numéro de billet unique) ;
- un changement d'agence produit bien **deux lignes SCD2**, dont **une seule active**.
