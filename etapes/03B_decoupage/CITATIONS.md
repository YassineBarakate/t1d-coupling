# CITATIONS

Rien n'est inventé ici. Chaque ligne est soit lue dans un fichier, soit indiquée par le mandat,
soit marquée **À CONFIRMER**. Aucune donnée source n'est recopiée dans ce dossier.

## Jeu de données agrégé

| Élément | Valeur | Origine |
|---|---|---|
| Nom | MetaboNet | mandat |
| Version | 1.3 (décembre 2026) | mandat ; **À CONFIRMER**, le numéro n'apparaît dans aucun fichier lu |
| Auteurs | **À CONFIRMER** | aucun dictionnaire ni notes de version trouvés dans `Downloads` |
| DOI | **À CONFIRMER** | idem |
| Licence | **À CONFIRMER** | idem |
| Fichiers | `train.parquet` SHA-256 `67175CED…1111A` ; `test.parquet` SHA-256 `8B53E305…603E5` | calculé à l'étape 3A |

Les deux parquet ne portent aucune métadonnée de licence : `pq.read_schema(...).metadata` est vide
et le seul créateur inscrit est `parquet-cpp-arrow version 21.0.0`.

## Études utilisées pour l'entraînement et la validation de l'étape 3B

| Étude | Patients 3B | Licence | Auteurs et DOI |
|---|---|---|---|
| Loop | 713 | **À CONFIRMER** — conditions Jaeb | **À CONFIRMER** |
| ReplaceBG | 180 | **À CONFIRMER** — conditions Jaeb | **À CONFIRMER** |
| AZT1D | 17 | CC BY 4.0, citation obligatoire (mandat) | **À CONFIRMER** |

La citation d'AZT1D est obligatoire mais sa référence exacte n'est documentée nulle part dans les
fichiers lus : elle reste **À CONFIRMER** avant toute publication.

## Études scellées, non utilisées à l'étape 3B

| Étude | Statut | Licence |
|---|---|---|
| PEDAP | réservée au test externe (étape 3D) ; aucune mesure lue | **À CONFIRMER** |
| OhioT1DM | réservée au test externe (étape 3D) ; aucune mesure lue | publique depuis MetaboNet 1.1, accord d'utilisation levé (mandat) |
| test.parquet | scellé | celle de chaque étude qu'il contient |

## Étude exclue

| Étude | Statut | Licence |
|---|---|---|
| T1D-UOM | exclue de l'entraînement et de la validation | CC-BY-4.0, archive `V1.0.4`, métadonnées DataCite `V1.0.2` — lu dans `T1D_V4_V5_CONTROLLED_TRAINING_AUDIT/v3_core.py:98` |

## Études ouvertes mais écartées par les critères d'éligibilité de l'étape 3A

HUPA-UCM (retirée par le mandat 3B), BrisT1D, CTR3, DCLP3, DCLP5, Flair, IOBP2, SIESTA,
ShanghaiT1DM. Leurs licences n'ont pas été recherchées, puisqu'aucune de leurs mesures
n'entre dans un modèle de cette étape. Elles restent **À CONFIRMER**.

## Code et méthode réutilisés

| Élément | Source |
|---|---|
| Encodeur Crossformer 60 min | `T1D_V6_ETAPES_1_2/code2/sources/g2/models_g2.py`, classe `Encoder` |
| Décodeur à tête LOG | `T1D_V6_ETAPES_1_2/code2/sources/v5g2/models_g2v5.py`, classe `Trajectory` |
| Prior intégral, quadrature et capteur | `T1D_V6_ETAPES_1_2/code2/v5_final.py` et `v3_core.py` |
| Objectif I0 d'estimation des gains | `T1D_P5_IDENTIFIABILITE_DYNAMIQUE/p5.py` et `code2/pplus_full.py` |
