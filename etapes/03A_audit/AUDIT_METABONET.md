# AUDIT METABONET — ÉTAPE 3A

**Verdict : GO SOUS CONDITIONS.** Les données suffisent pour une étude multi-patients : 911 patients éligibles et 221 870 jours valides. Quatre points sont à régler avant tout entraînement : licences, poids de l'étude Loop, basal automatique, calibration des nouveaux patients.

Marques : [LU] dans un fichier, [CALCULÉ] par les scripts de `code\`, [DÉDUIT], [INCONNU]. Aucun modèle entraîné ni calibré.

## A. Intégrité et documentation
- [LU] Les fichiers étaient dans `$T1D_DONNEES/`, pas dans `METABONET\`, qui n'existe pas. Ils ont été lus sur place.
- [INCONNU] Dictionnaire, notes de version et **licences par étude : introuvables**. La version 1.3 n'est inscrite nulle part. Rien de lu n'interdit l'usage, rien ne l'autorise non plus.

| Fichier | Octets | Lignes | SHA-256 |
|---|---|---|---|
| train.parquet | 1 298 566 322 | 132 677 014 | 67175CED…1111A |
| test.parquet | 217 386 992 | 22 203 538 | 8B53E305…603E5 |

- [LU] 37 colonnes, schémas identiques. Horodatages sans fuseau. [CALCULÉ] Pas de 5 minutes.
- [DÉDUIT] CGM en mg/dL, insuline en U par pas de 5 minutes, glucides en g, poids en livres. L'heure semble locale (moins de 3 % des apports de glucides entre 0 h et 5 h).
- **Contournement technique :** pyarrow 19.0.0 ne lit pas certaines statistiques facultatives du fichier. Elles sont retirées en mémoire, sans toucher aux originaux ; 0 écart sur 185 blocs contrôlés.
- **TEST scellé :** seules les colonnes `id`, `source_file` et `date` ont été lues. Le code refuse les autres et masque les statistiques internes.

## B. Découpage officiel [CALCULÉ]
- 1 727 patients dans TRAIN, 351 dans TEST, dont **166 communs**. Le découpage est donc fait par patient, plus une coupure temporelle à 50 % pour les patients communs.
- Aucun chevauchement de dates, mais TEST commence en général **5 minutes** après TRAIN : il n'y a pas de marge.
- `id` se répète d'une étude à l'autre. La clé est (`source_file`, `id`). Effectifs par étude : `ETUDES.csv`.

## C. Études réservées (choisies avant toute lecture de mesure)
- **PEDAP** : 59 patients de 2 à 5 ans, pompe automatique. Elle est aussi dans test.parquet (11 patients, dont 5 communs) : je propose de les sortir du TEST officiel et de les compter dans le test externe.
- **OhioT1DM** : 12 patients, basal programmé, absente de test.parquet.
- **T1D-UOM** : exclue. 13 patients dans TRAIN, 2 dans TEST, dont 1 commun.

## D. Qualité des 12 études ouvertes [CALCULÉ]

| Étude | Patients | Jours | Basal/bolus séparés | Glucides | Hausses sans glucides | Basal : chgts/jour | Corr. CGM–basal 0/60 min |
|---|---|---|---|---|---|---|---|
| Loop | 761 | 281 940 | oui | oui | 42 % | 103 | 0,28 / 0,01 |
| ReplaceBG | 188 | 63 176 | oui | oui | 46 % | 5 | 0,06 / 0,06 |
| AZT1D | 21 | 854 | oui | oui | 32 % | 23 | 0,56 / 0,26 |
| HUPA-UCM | 20 | 735 | oui | oui | 58 % | 8 | -0,01 / 0,03 |
| IOBP2 | 299 | 29 036 | oui | **non** | – | 215 | 0,31 / 0,11 |
| Flair | 102 | 20 857 | oui | **non** | – | 3 | 0,17 / 0,15 |
| DCLP3 | 101 | 18 086 | oui | **non** | – | 123 | 0,51 / 0,20 |
| DCLP5 | 90 | 18 299 | oui | **non** | – | 133 | 0,48 / 0,17 |
| CTR3 | 27 | 6 373 | **non** | oui | 72 % | – | – |
| BrisT1D | 18 | 3 387 | **non** | oui | 35 % | – | – |
| ShanghaiT1DM | 11 | 286 | oui | **non** | – | 4 | – |
| SIESTA | 5 | 140 | oui | **non** | – | 13 | 0,04 / 0,02 |

Hausses : plus de 3 mmol/L en 120 min, sans glucides de t−2 h à la cible.

- **Le basal automatique réagit à la glycémie.** La corrélation est nette à t puis s'efface. Connaître le basal futur révélerait une partie de la réponse, comme à l'étape 1.
- **Absence et zéro ne sont pas distingués de façon fiable.**
  - Loop et ReplaceBG : bolus et glucides non notés sont codés 0. Loop a 18 % de jours sans glucides et 2,4 % de jours à insuline nulle.
  - AZT1D et HUPA-UCM : l'absence est surtout codée vide (bolus et glucides).
  - Basal : un zéro peut être une vraie suspension ou un manque.
- **CGM trop lisse :**
  - HUPA-UCM est interpolé (14 % de segments linéaires, 46 % de valeurs non entières, aucun trou).
  - Loop sous Dexcom G6 est plus lisse que DCLP3 avec le même capteur : autocorrélation des variations de 0,85 contre 0,62. [DÉDUIT] Il y a probablement un lissage.
  - ShanghaiT1DM est à 15 minutes.
- **Insuline :** dose totale médiane de 32 à 54 U/jour selon l'étude (CTR3 exclue : un seul patient calculable). Flair range l'insuline automatique dans les bolus (173 par jour, part basale de 3 %). Dans Loop, 28 patients ont plus de 90 % de basal, donc des bolus probablement manquants.
- **Doublons :** 2 paires dans Loop, l'une à 92 % de contenu commun, l'autre à 3 %. Aucun doublon net entre études ouvertes. Études réservées, T1D-UOM et TEST non comparés.

## E. Compatibilité avec le modèle à 8 états
- **Conversions :** CGM ÷ 18,0156 ; basal ÷ 5 (dose par pas vers U/min) ; bolus et glucides inchangés.
- [CALCULÉ] `insulin` = `basal` + `bolus` dans les 10 études qui les séparent (jusqu'à 12 patients contrôlés par étude) : pas de double compte visible entre les deux colonnes.
- **Patients avec les quatre entrées :** Loop 750, ReplaceBG 183, AZT1D 21, HUPA-UCM 18. Détail par classe : `COMPATIBILITE_MODELE.csv`.

Incompatibilités avec les équations :
1. Les injections (basal lent) sortent du modèle, qui suppose une insuline rapide perfusée.
2. La minute exacte des bolus et repas est perdue : erreur possible de 5 minutes sur la grille de 1 minute.
3. Les cinétiques sont fixes, alors que Loop mélange plusieurs insulines, dont Fiasp, et des enfants.
4. Les gains sont calibrés par patient. **Un nouveau patient n'en a pas** : il faut une règle causale (premiers jours, ou valeurs de population).
5. Le seuil bas de 2,2 mmol/L ne censure pas la valeur 40 mg/dL (2,2203). Il faut censurer en mg/dL.
6. La règle « no body weight » écarterait tout AZT1D et 54 patients éligibles de Loop. Le poids n'entre pourtant dans aucune équation.

## F. Éligibilité et VALIDATION
Critères écrits avant la persistance. Un jour valide a CGM ≥ 70 %, basal ≥ 80 %, au moins un bolus et un apport de glucides.

| Critère cumulé | Patients | Jours valides |
|---|---|---|
| Études ouvertes | 1 643 | 226 007 |
| Quatre entrées | 972 | 226 007 |
| Pompe | 965 | 225 609 |
| CGM non interpolé | 955 | 225 508 |
| Au moins 14 jours valides | 941 | 225 441 |
| Insuline plausible | 913 | 221 937 |
| Sans doublon | **911** | **221 870** |

- **TRAIN : 774 patients** (Loop 606, ReplaceBG 153, AZT1D 14, HUPA-UCM 1).
- **VALIDATION : 137 patients** (Loop 107, ReplaceBG 27, AZT1D 3), graine 20261222, stratifiée par étude, traitement et âge. Aucun patient commun avec TRAIN ni TEST.
- **Patients communs avec TEST (88 éligibles) :** je propose de les garder dans TRAIN sans leurs dernières 24 h, et de séparer patients connus et nouveaux dans les résultats de TEST.

**Limite pour la question scientifique [DÉDUIT] :** le basal programmé vient presque uniquement de ReplaceBG (Dexcom G4), le basal automatique de Loop (surtout G6). L'effet du traitement est donc confondu avec l'étude et le capteur.

## G. Persistance, VALIDATION seulement [CALCULÉ]

| Horizon (min) | 5 | 10 | 15 | 30 | 60 | 90 | 120 |
|---|---|---|---|---|---|---|---|
| MARD (%) | 2,83 | 5,33 | 7,62 | 13,38 | 21,76 | 27,25 | 31,08 |
| MAE (mmol/L) | 0,212 | 0,400 | 0,572 | 1,007 | 1,636 | 2,049 | 2,337 |
| RMSE (mmol/L) | 0,306 | 0,566 | 0,802 | 1,393 | 2,218 | 2,744 | 3,103 |
| Biais (mmol/L) | 0,002 | 0,003 | 0,005 | 0,009 | 0,013 | 0,012 | 0,008 |
| MARD Loop | 2,92 | 5,53 | 7,92 | 13,89 | 22,37 | 27,67 | 31,20 |
| MARD ReplaceBG | 2,50 | 4,58 | 6,49 | 11,53 | 19,57 | 25,80 | 30,77 |
| MARD AZT1D (3 patients) | 2,83 | 5,01 | 6,90 | 11,81 | 19,62 | 25,38 | 29,73 |

11 269 009 origines avec 60 minutes d'historique complet et les 7 cibles présentes, moyenne à poids égal par patient. Autres métriques par étude : `sorties\persistance_validation.csv`.

## H. Faisabilité
- [CALCULÉ] TRAIN : 46,4 millions d'origines sur jours valides, dont 85 % de Loop. Séries en float32 : environ 1,6 Go. Disque libre : environ 600 Go.
- **Proposition :** une origine toutes les 30 minutes, plafond de 2 000 par patient, soit au plus **1,51 million** d'origines. Loop pèse encore 79 % : ajouter un tirage équilibré par étude.
- [DÉDUIT] D'après l'étape 2 (environ 5 s par ajustement, 242 Mio de VRAM), 25 époques prendraient de l'ordre de 15 à 30 minutes par graine. À mesurer.
- Lecture par patient, sans tout charger : la passe complète a pris 37 s avec 10 processus.
