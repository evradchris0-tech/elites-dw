# Inventaire des sources — Élites Voyages

> **Données synthétiques** (échafaudage de développement, générées par
> `data/sources/generate_test_data.py`, seed fixe → reproductible). Elles entrent par
> `data/sources/{prospection,ventes,caisse}/` et seront remplacées par les vrais fichiers
> de l'agence, de même structure. Période couverte : **janvier 2024 → décembre 2025**.

Comptes issus de l'ingestion Bronze (idempotente, `if_exists='replace'`). Les lignes de
total/sous-total sont **incluses** (Bronze est fidèle ; leur retrait est un choix Silver).

## Prospection — grain : un contact (feuille unique par fichier)

| Fichier | Année | Agent | En-tête | Lignes Bronze | Variante de schéma constatée |
|---|---|---|---|---|---|
| Prospection_AGENT-A_2024.xlsx | 2024 | A | L1 | 1033 | `statut prospect` en minuscules ; dates Excel réelles ; lignes `SOUS TOTAL` |
| Prospection_AGENT-A_2025.xlsx | 2025 | A | L1 | 997 | en-têtes tout MAJUSCULES, `DATE DE VOYAGE` ; dates texte `JJ/MM/AA` |
| Prospection_AGENT-B_2024.xlsx | 2024 | B | L3 (L1 = titre) | 1037 | `Telephone`, `M.A.J`, `Date de rendez-vous` ; dates `JJ/MM/AAAA` ; `SOUS TOTAL` |
| Prospection_AGENT-B_2025.xlsx | 2025 | B | L2 | 1074 | `Noms`, `Tel`, `destination` ; dates mixtes dont **US `MM/JJ/AA`** + coquille `20258` |

## Ventes — grain : un billet (12 feuilles mensuelles par classeur)

| Fichier | Année | Feuilles | En-tête | Lignes Bronze | Particularités |
|---|---|---|---|---|---|
| VENTES_2024.xlsx | 2024 | 12 | L3 (L2 = titre) | 1099 | source la plus propre ; ligne `GRAND TOTAL XAF` par feuille (oracle de réconciliation) |
| VENTES_2025.xlsx | 2025 | 12 | L3 | 1089 | idem |

## Sorties de caisse — grain : un décaissement (12 feuilles par classeur)

| Fichier | Année | Feuilles | En-tête | Lignes Bronze | Particularités |
|---|---|---|---|---|---|
| SORTIES_CAISSE_2024.xlsx | 2024 | 12 | **flottante L7–L12** | 951 | départ colonne A/B/C ; catégorie = colonne du montant ; libellés dérivants ; collision de nom de feuille `JUI` (juin/juillet) |
| SORTIES_CAISSE_2025.xlsx | 2025 | 12 | flottante | 997 | idem |

**Total Bronze : prospection 4141 · ventes 2188 · caisse 1948 lignes** (8 fichiers).

## Sources manquantes / à réclamer

- Les **vrais fichiers de l'agence** (le présent jeu est synthétique).
- Encaissements et soldes de caisse (ce jeu ne couvre que les décaissements).
- Éventuel volet tourisme et années antérieures à 2024.
