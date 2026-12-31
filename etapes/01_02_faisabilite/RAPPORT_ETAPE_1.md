# Rapport de l'étape 1 : que gagne un modèle entraîné avec les entrées futures ?

**Réponse courte.** Le bras O1 (bolus, repas et basal futurs) réduit la MARD longue de 25,9 % sur SELECT. Ce gain vient presque entièrement du **basal futur de deux patients, PAT1 et PAT2**. Leur basal change 114 à 153 fois par jour et suit la glycémie, comme avec une pompe automatisée. Le connaître revient à connaître une partie de la glycémie future. Les repas et les bolus futurs seuls n'apportent que 0,5 à 3 %.

Tous les résultats sont rétrospectifs et supposent que chaque événement est connu à son heure enregistrée (STOP_CAUSAL).

## Protocole

- Verrou : `etape1/PROTOCOLE_ETAPE_1_LOCK.json`, SHA-256 `808830c6…5ee1`, écrit avant tout résultat.
- Modèle : `HistGradientBoostingRegressor` (scikit-learn), perte absolue pondérée par 1/glycémie, par patient et par horizon.
- Une seule configuration pour tous les bras, choisie sur P1 et P2 : B (150 itérations, 7 feuilles, 100 origines par feuille au minimum). Scores des trois configurations : A 19,94 ; B 19,01 ; C 19,82.
- SELECT ouvert une fois, après le verrou des choix. TEST et CAL non utilisés.
- Contrôle de causalité : perturber le futur ne change rien aux bras causaux (0 changement sur 768 essais). Perturber la glycémie future ne change aucun bras.

## MARD par horizon (%, moyenne des 4 patients)

**SELECT**

| Horizon | C | C+M | C+A | C+A sans FC | O1 | O2 | Persistance |
|---|---|---|---|---|---|---|---|
| 5 | 2,45 | 2,46 | 2,46 | 2,46 | 2,45 | 2,47 | 3,39 |
| 10 | 4,76 | 4,76 | 4,76 | 4,77 | 4,69 | 4,69 | 6,28 |
| 15 | 6,96 | 6,94 | 6,97 | 6,96 | 6,54 | 6,49 | 8,88 |
| 30 | 12,47 | 12,54 | 12,65 | 12,64 | 10,02 | 9,92 | 15,36 |
| 60 | 19,65 | 19,68 | 19,52 | 19,36 | 14,22 | 14,17 | 24,96 |
| 90 | 22,56 | 22,49 | 22,19 | 22,23 | 16,54 | 16,45 | 31,16 |
| 120 | 24,03 | 24,28 | 23,68 | 23,44 | 18,29 | 18,05 | 34,90 |

**MARD longue (moyenne 60/90/120)**

| Partition | C | C+M | C+A | C+A sans FC | O1 | O2 |
|---|---|---|---|---|---|---|
| Ajustement (tout TRAIN) | 15,42 | 15,27 | 15,01 | 15,02 | 13,13 | 12,71 |
| P1, validation | 20,55 | 20,68 | 20,66 | 20,65 | 16,88 | 16,86 |
| P2, validation | 19,69 | 19,75 | 19,74 | 19,78 | 16,53 | 16,40 |
| SELECT | 22,08 | 22,15 | 21,80 | 21,68 | 16,35 | 16,23 |

MAE, RMSE, biais et ratio à la persistance : `etape1/METRIQUES_PLIS.csv` et `etape1/METRIQUES_SELECT.csv`.

## Contrastes sur SELECT (MARD longue)

| Contraste | Gain relatif | IC 95 % | p (Holm) | Patients gagnants |
|---|---|---|---|---|
| C+M contre C | -0,3 % | -1,4 à 0,7 | 0,589 | 1/4 |
| C+A contre C | 1,3 % | -0,2 à 3,1 | 0,351 | 2/4 |
| C+A sans FC contre C | 1,8 % | 0,6 à 3,1 | 0,016 | 2/4 |
| O1 contre C | 25,9 % | 22,9 à 29,2 | 0,006 | 4/4 |
| O2 contre C | 26,5 % | 23,8 à 29,5 | 0,006 | 4/4 |
| O2 contre O1 | 0,8 % | -0,4 à 2,1 | 0,494 | 2/4 |

Le gain de C+A sans FC sur SELECT ne se retrouve pas sur les plis (-0,5 % sur P1 et sur P2). Il n'est donc pas retenu comme établi.

## D'où vient le gain de O1 ?

Cette analyse est **exploratoire** : ajoutée après lecture des résultats, sur P1 et P2 seulement (`etape1/EXPLORATOIRE_DECOMPOSITION_O1.csv`).

Gain relatif de MARD longue contre C, selon l'entrée future ajoutée (P1 / P2) :

| Patient | Repas | Bolus | Repas + bolus | Basal | O1 complet | O1 sur SELECT |
|---|---|---|---|---|---|---|
| PAT1 | 1,6 / 2,0 | 10,6 / 9,3 | 10,2 / 9,3 | **36,0 / 40,2** | 39,3 / 43,9 | 49,0 |
| PAT2 | 1,0 / 1,4 | 0,9 / 2,1 | 1,9 / 3,9 | **35,1 / 26,9** | 33,2 / 28,7 | 41,2 |
| PAT3 | 0,2 / -0,2 | 0,2 / -0,4 | -0,7 / -0,6 | 0,1 / 0,2 | 0,0 / -0,5 | 0,1 |
| PAT4 | -0,7 / 0,1 | 1,2 / 2,5 | -0,5 / 2,2 | 0,5 / 0,4 | 0,2 / 2,7 | 4,5 |
| Macro | 0,5 / 0,7 | 2,9 / 2,8 | 2,4 / 3,1 | 17,8 / 14,5 | 17,9 / 16,0 | 25,9 |

Profil du basal sur TRAIN :

| Patient | Changements par jour | Valeurs distinctes | Corrélation avec le CGM |
|---|---|---|---|
| PAT1 | 153 | 1 717 | 0,56 |
| PAT2 | 114 | 778 | 0,25 |
| PAT3 | 6 | 7 | 0,04 |
| PAT4 | 7 | 6 | -0,08 |

L'automatisation de la pompe est **déduite** de ce profil ; je n'ai pas vérifié le type de pompe dans la documentation du jeu de données. Le bolus futur a le même défaut possible à moindre degré : 32 à 81 % des bolus sont saisis sans repas proche, le plus souvent quand la glycémie est haute.

## Strates (SELECT, 120 min)

| Strate | n | C | O1 | Persistance |
|---|---|---|---|---|
| Sans événement futur | 4 693 | 22,50 | 16,52 | 33,30 |
| Avec événement futur | 3 279 | 25,87 | 20,26 | 36,54 |
| Hausse > 3 mmol/L, repas noté | 681 | 33,30 | 24,65 | 43,81 |
| Hausse > 3 mmol/L, repas non noté | 714 | 31,80 | 26,37 | 45,67 |
| Cible < 3,9 mmol/L | 159 | 100,02 | 71,08 | 138,73 |
| Cible 3,9–10 | 5 684 | 21,27 | 16,55 | 33,75 |
| Cible > 10 | 2 129 | 30,53 | 22,95 | 33,84 |

- O1 gagne autant sans événement qu'avec : c'est ce qui a révélé le rôle du basal.
- Plus de la moitié des hausses de plus de 3 mmol/L à 120 min n'ont aucun repas noté (714 sur 1 395).
- Heures, 60 min et plis : `etape1/STRATES_*.csv`.

## Courbe d'apprentissage (MARD longue, validation)

| Part de TRAIN | C, P1 | C, P2 | C, SELECT | O1, SELECT |
|---|---|---|---|---|
| 25 % | 22,44 | 20,84 | 24,03 | 19,13 |
| 50 % | 22,74 | 20,90 | 22,82 | 17,39 |
| 100 % | 20,55 | 19,69 | 22,08 | 16,35 |

L'erreur baisse encore entre 50 et 100 % : davantage de données par patient pourrait aider.

## Lecture selon les règles verrouillées

1. **O2 à 120 min vaut 18,05 % sur SELECT, donc plus de 12 %.** Le seuil de 12 % n'est pas soutenu pour ces données et ce modèle. Ce n'est pas une limite absolue de prévisibilité.
2. **O1 dépasse C d'au moins 5 %.** La règle classe donc les événements futurs comme « levier à étudier ».
3. **Réserve majeure.** Ce levier est surtout le basal de deux patients, qui réagit à la glycémie. Il ne serait pas disponible en prévision réelle. Pour les repas et bolus futurs, le gain macro (2,4 % et 3,1 %) reste sous 5 %.
4. Seuil exploratoire de 7 % à 30 min : C atteint 12,47 % et O2 9,92 % sur SELECT.

## Écarts et limites

- LightGBM n'est pas installé ; scikit-learn est utilisé, comme le mandat le permet.
- La fréquence cardiaque a une horloge non crédible (ni rythme jour/nuit, ni lien avec les pas). C+A est exécuté comme demandé, une variante sans FC est ajoutée, et O2 n'utilise pas la FC.
- « Repas noté » couvre la fenêtre de 60 min avant t jusqu'à t+h.
- La validation de P2 a déjà été consultée par P5, P6 et P6-bis ; P1 est plus indépendant.
- Quatre patients seulement : les IC décrivent la variabilité entre jours, pas entre patients.
