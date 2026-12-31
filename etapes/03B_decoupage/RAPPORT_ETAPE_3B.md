# Étape 3B — La physique aide-t-elle ? Modèles de population

**Question.** À encodeur identique, une structure physiologique améliore-t-elle la prévision à 60/90/120 min chez des patients jamais vus ?

**Réponse.** Non, et elle ne nuit pas non plus. Sur VALIDATION, P contre D vaut **+0,04 %** (IC 95 % : −0,10 à +0,22), soit **ÉQUIVALENCE** au sens du protocole verrouillé. Les trois contrastes secondaires entre réseaux le sont aussi. Le bras tabulaire T perd 0,96 % contre D, ce qui reste INDÉTERMINÉ faute d'atteindre le seuil de 1 %.

Les faits sont [CALCULÉ] par les scripts de `code\`, sauf mention contraire. Les tableaux sortent de `code\tableaux.py`, qui lit `RESULTATS_3B.csv` et `CONTRASTES_3B.csv` : aucun chiffre n'est recopié à la main, et `code\verif_livrables.py` le revérifie.

## 1. Données et découpage

Source unique : `train.parquet` (SHA-256 `67175CED…1111A`), jamais modifié. HUPA-UCM est retiré. `test.parquet`, PEDAP, OhioT1DM et T1D-UOM sont restés scellés : aucune de leurs mesures n'a été lue.

| Partition | Patients | AZT1D | Loop | ReplaceBG | Origines |
|---|---|---|---|---|---|
| TRAIN hors DEV | 696 | 13 | 545 | 138 | 1 356 579 |
| DEV | 77 | 1 | 61 | 15 | 1 067 339 |
| VALIDATION | 137 | 3 | 107 | 27 | 1 875 660 |

TRAIN total vaut 773 patients et VALIDATION 137, comme annoncé. Les trois partitions sont disjointes par patient ; DEV et VALIDATION ne contiennent aucun patient de `test.parquet`. Les 88 patients de TRAIN qui y figurent ont perdu leurs dernières 24 h — marge mesurée de 506 pas de 5 min.

Le découpage est figé dans `verrous\DECOUPAGE_3B_LOCK.json` (`b469baf4…85c9e2`) avant tout ajustement. Un garde dans `code\acces.py` rend VALIDATION illisible tant que `verrous\OUVERTURE_VALIDATION.json` n'existe pas. Elle a été ouverte **une seule fois**, après l'entraînement des 19 modèles et après avoir figé leurs empreintes ; l'évaluation revérifie chacune avant de calculer.

[CALCULÉ] `sorties\COUVERTURE.json` : 3,42 à 3,57 % des cibles sont en hypoglycémie (< 3,9 mmol/L) et 21,36 à 21,46 % en hyperglycémie (> 10 mmol/L). Les 137 patients ont des cibles en hypoglycémie, 136 en hyperglycémie.

## 2. Bras et protocole

[LU] `verrous\PROTOCOLE_3B_LOCK.json` (`870d28e1…30ab0a`), écrit avant tout entraînement retenu.

Les quatre réseaux partagent encodeur (Crossformer 60 min de A1 : 12 pas, 6 canaux, patchs de 4, largeur 24), origines, entrées, perte observationnelle et initialisation. Ils comptent 17 032 paramètres pour D et 17 040 pour S, P0 et P, soit 0,05 % d'écart. **T** : HistGradientBoosting par horizon, perte absolue pondérée par 1/glycémie. **D** : réseau direct, sept sorties, sans physique ni capteur. **S** : décodeur de A1 avec capteur, prior plat. **P0** : décodeur de A1 avec prior physiologique, λ = 0. **P** : identique, λ = 0,003.

Paramètres de population, estimés sur TRAIN hors DEV par l'objectif I0 de P5 sur 69 600 origines, figés dans `verrous\PARAMETRES_POPULATION_LOCK.json` (`4aaa4c5b…9f0d5f`) : kappa_I 0,006716, kappa_M 0,004469, Gref 6,744819, SG 0,004850, TDD de référence 38,657642 U/jour. **Aucun paramètre n'est à sa borne** ; les trois départs convergent au même coût à 1e-11 près. Le rapport TDD du patient, borné entre 0,25 et 4, l'est effectivement pour 1,15 % des patients.

Le taux d'apprentissage a été choisi sur DEV **avec le seul bras D** : 20,81 % à 5e-4, 20,62 % à 1e-3, 20,55 % à 3e-3 ; 0,003 est retenu. **Ce choix favorise plutôt D**, les trois autres bras héritant d'un réglage optimisé sans physique.

## 3. Tests

Les 14 tests de `code\tests3b.py` passent, avant tout entraînement retenu (`sorties\TESTS_3B.json`). Perturber tout le futur et la ligne d'insuline à t laisse les prévisions **strictement inchangées** (écart 0 sur 18 origines), tandis qu'un test séparé confirme que la ligne t−5 min est bien utilisée. La cascade à 5 min reproduit celle du projet à 2,8e-13 près ; le prior et le capteur analytiques reproduisent DOP853 à 6,5e-05 et 3,4e-04 mmol/L près sur 16 cas, le capteur partant exactement de la mesure. Les gradients concordent avec les différences finies à 1,3e-08, sans gradient nul ; une reprise est identique au bit près. VALIDATION, les études réservées et `test.parquet` sont inaccessibles, ce que quatre témoins positifs confirment.

## 4. Résultats sur VALIDATION

MARD en %, moyenne des trois graines puis moyenne à poids égal sur 137 patients.

| Bras | 5 min | 10 min | 15 min | 30 min | 60 min | 90 min | 120 min | 60-90-120 |
|---|---|---|---|---|---|---|---|---|
| T (tabulaire) | 1,82 | 3,73 | 5,67 | 10,64 | 17,58 | 21,65 | 24,08 | 21,11 |
| D (direct) | 1,67 | 3,44 | 5,31 | 10,23 | 17,26 | 21,45 | 24,01 | 20,90 |
| S (capteur) | 1,67 | 3,45 | 5,34 | 10,28 | 17,26 | 21,43 | 23,97 | 20,89 |
| P0 (prior, λ=0) | 1,67 | 3,46 | 5,35 | 10,27 | 17,28 | 21,47 | 23,99 | 20,91 |
| P (prior, λ=0,003) | 1,72 | 3,47 | 5,34 | 10,25 | 17,26 | 21,45 | 23,98 | 20,90 |
| Prior seul (sans réseau) | 2,15 | 4,26 | 6,34 | 11,77 | 19,15 | 23,08 | 25,26 | 22,50 |
| Persistance | 2,82 | 5,32 | 7,59 | 13,33 | 21,68 | 27,17 | 31,00 | 26,62 |

Les quatre réseaux se tiennent dans 0,1 % relatif à long horizon. L'écart entre graines d'un même bras (0,008 à 0,026 point de MARD) est du même ordre que l'écart entre bras : **la dispersion de l'entraînement couvre toute différence de structure**.

| Bras | MAE (mmol/L) | RMSE (mmol/L) | Biais (mmol/L) | MARD hypo < 3,9 | MARD hyper > 10 |
|---|---|---|---|---|---|
| T (tabulaire) | 1,73 | 2,39 | −0,81 | 67,74 | 27,47 |
| D (direct) | 1,71 | 2,36 | −0,78 | 66,12 | 26,73 |
| S (capteur) | 1,71 | 2,36 | −0,80 | 65,59 | 26,85 |
| P0 (prior, λ=0) | 1,71 | 2,36 | −0,78 | 66,07 | 26,74 |
| P (prior, λ=0,003) | 1,71 | 2,35 | −0,75 | 66,71 | 26,50 |
| Prior seul (sans réseau) | 1,85 | 2,52 | −0,91 | 70,88 | 29,55 |
| Persistance | 2,00 | 2,68 | 0,01 | 81,98 | 24,12 |

Tous les modèles entraînés sous-estiment la glycémie à long horizon (biais de −0,75 à −0,81 mmol/L), là où la persistance est sans biais par construction. En hypoglycémie, l'erreur relative dépasse 65 % pour tous les bras : **aucun modèle ne prévoit utilement l'hypoglycémie à 60-120 min**, et la persistance y est la pire.

## 5. Contrastes

Bootstrap apparié par patient, 5 000 tirages, IC 95 %, Holm sur les quatre contrastes secondaires.

| Contraste | Rôle | Gain relatif (%) | IC 95 % | p | p Holm | Patients améliorés | Lecture |
|---|---|---|---|---|---|---|---|
| P contre D | principal | 0,04 | −0,10 à 0,22 | 0,690 | — | 49 % | ÉQUIVALENCE |
| P contre P0 | résidu physique | 0,08 | −0,02 à 0,18 | 0,123 | 0,246 | 51 % | ÉQUIVALENCE |
| P0 contre S | prior | −0,12 | −0,30 à 0,01 | 0,078 | 0,233 | 42 % | ÉQUIVALENCE |
| S contre D | capteur | 0,08 | −0,11 à 0,39 | 0,682 | 0,682 | 51 % | ÉQUIVALENCE |
| T contre D | modèle tabulaire | −0,96 | −1,32 à −0,39 | 0,004 | 0,018 | 11 % | INDÉTERMINÉ |

Chaque brique a donc été isolée, et aucune n'apporte rien : ni le capteur analytique, ni le prior physiologique, ni le résidu intégral. T contre D est le seul contraste dont l'IC exclut zéro, mais son amplitude reste sous le seuil de 1 % : la règle verrouillée le classe INDÉTERMINÉ, avec 11 % de patients améliorés seulement.

Le contraste principal garde le même signe par étude et par âge, toujours en ÉQUIVALENCE : Loop +0,00 % (IC −0,15 à +0,23, 107 patients), ReplaceBG +0,01 % (IC −0,13 à +0,14, 27 patients), moins de 18 ans −0,15 % (IC −0,32 à +0,02, 42 patients), 18 ans et plus +0,14 % (IC −0,04 à +0,39, 95 patients). La question de généralité ne se pose pas, faute de BÉNÉFICE à confirmer : `JUGEMENT_3B.json` porte `general: false`.

## 6. Sous-groupes

MARD à 60-90-120 min. Le détail par horizon, graine, étude, âge, capteur et croisement étude × capteur est dans `RESULTATS_3B.csv`.

| Groupe | Patients | Origines | T | D | P | Persistance |
|---|---|---|---|---|---|---|
| AZT1D | 3 | 5 733 | 19,53 | 19,96 | 19,66 | 24,87 |
| Loop | 107 | 1 606 736 | 21,41 | 21,24 | 21,24 | 27,05 |
| ReplaceBG | 27 | 263 191 | 20,07 | 19,68 | 19,68 | 25,09 |
| Dexcom G4 | 27 | 274 057 | 20,23 | 19,82 | 19,83 | 25,40 |
| Dexcom G5 | 12 | 211 258 | 19,64 | 19,44 | 19,49 | 24,48 |
| Dexcom G6 | 91 | 1 294 960 | 21,66 | 21,53 | 21,51 | 27,39 |
| moins de 18 ans | 42 | 588 136 | 23,82 | 23,55 | 23,59 | 30,41 |
| 18 ans et plus | 95 | 1 287 524 | 19,91 | 19,73 | 19,71 | 24,94 |

[LU, mandat] **AZT1D compte 3 patients : ces lignes sont descriptives et ne portent aucune conclusion.** Ce sont d'ailleurs les seules où T devance les réseaux, ce qui ne prouve rien à cet effectif. **Le traitement est confondu avec l'étude et le capteur**, donc rien n'est conclu sur le traitement : Loop paraît plus difficile que ReplaceBG (21,24 contre 19,68), mais Loop, le Dexcom G6 et la pompe automatique varient ensemble. [LU, mandat et étape 3A] Le CGM de Loop sous Dexcom G6 paraît lissé : les MARD à 5 et 10 min, sous 2 % et 3,5 % pour tous les bras, sont à lire avec prudence, une partie de cette facilité pouvant venir du traitement du signal.

## 7. Seuils exploratoires

[LU, mandat] Rapportés, jamais optimisés. Aucun bras n'atteint 7 % à 30 min (meilleur : D à 10,23 %) ni 12 % à 60-120 min (meilleur : S à 20,89 %). Ces seuils ne sont donc pas soutenus pour ces données, ces modèles et ce protocole. Ce n'est pas un énoncé sur une limite absolue de prévisibilité.

## 8. Coût

[CALCULÉ] `sorties\DUREES_REELLES.json`. Réglage et 12 réseaux finaux : 10 384 s sur GPU, soit 2,88 h, contre 2,60 h estimées avant lancement — bien sous la limite de 10 h. Le réglage retenu sert de réseau final D/149, donc il n'est compté qu'une fois. Bras T : 1 357 s sur CPU, soit 22,6 min. Pointe de VRAM 2 080 Mio sur 8 188. Un seul entraînement GPU à la fois, reprise vérifiée à chaque époque.

## 9. Échecs et limites

1. **Le bras T a buté sur son plafond.** Sa MARD sur DEV s'améliorait encore à 500 arbres aux sept horizons ; `max_iter = 500` a donc tranché à sa place. Son déficit de 0,96 % est en partie un déficit de budget, non de méthode : il ne faut pas en conclure que le gradient boosting est inférieur ici.
2. **Un patient de VALIDATION ne dépasse jamais 10 mmol/L**, d'où un avertissement `Mean of empty slice` à l'agrégation. Il est écarté de ces seules colonnes ; les 136 autres les alimentent.
3. **Le prior est de population, non calibré par patient.** C'est le choix du mandat, et une explication plausible de l'absence d'effet : un prior qui ne connaît pas le patient apporte peu à un encodeur qui voit 60 min de son signal. Un prior calibré n'a pas été testé.
4. **Le réglage favorise D**, comme le mandat le prévoit. Un réglage par bras aurait pu déplacer des écarts qui restent de toute façon sous le bruit entre graines.
5. **Licences non établies** : ni dictionnaire ni notes de version dans `Downloads`, et aucune métadonnée de licence dans les parquet. MetaboNet, Loop et ReplaceBG restent À CONFIRMER dans `CITATIONS.md`. [INCONNU]
6. **Mes propres contrôles de livrables ont dû être corrigés trois fois** (faux positifs sur des identifiants de 1 à 4 chiffres, exemption trop large, confusion avec la colonne voisine d'un nom d'étude ; côté chiffres, séparateurs de milliers découpés et arrondis rejetés). Sept témoins, positifs et négatifs, valident la version retenue ; les trois verdicts de `sorties\VERIF_LIVRABLES.json` sont PASS.
7. **Résultats rétrospectifs** (STOP_CAUSAL), sous l'hypothèse que les événements sont connus à leur heure enregistrée.

## 10. Écarts au protocole

1. **Changement de modèle d'assistant.** Le modèle est passé d'Opus 5.6 à Opus 5 **après l'exécution des 14 tests et avant le verrou du protocole**, sur autorisation explicite ; aucun entraînement retenu n'avait eu lieu. L'écart figure dans le champ `ecarts` de `PROTOCOLE_3B_LOCK.json`. Après le changement : mandat, complément et code des bras relus en entier, les deux verrous préexistants vérifiés par SHA-256, et les 14 tests rejoués avec des résultats identiques.
2. **Le verrou couvre treize des vingt et un fichiers de `code\`.** Les treize de `code_sha256` sont inchangés, ce que l'évaluation a revérifié avant d'ouvrir VALIDATION. Les huit autres ne sont pas couverts : `duree3b.py` et `verrou_protocole.py` ont tourné avant le verrou — ce dernier l'a écrit, donc **le verrou ne se couvre pas lui-même** ; `tableaux.py`, `durees.py`, `couverture.py`, `verif_livrables.py`, `dev_resume.py` et `livrables.py` sont postérieurs. Aucun des huit ne touche aux modèles, aux données ni au calcul des métriques.
3. **Ce rapport dépasse un peu les 4 pages demandées, et `DECISION_3B.md` la page demandée.** Les éléments que le mandat exige de rapporter — chaque horizon, persistance, prior seul, MAE, RMSE, biais, hypoglycémie, hyperglycémie, étude, âge, capteur, plus les écarts et les échecs — ne tiennent pas en moins sans en supprimer. Le détail complet est reporté dans les CSV.
4. **Aucun autre écart.** Bras, graines, époques, critères et règles de lecture sont ceux du verrou.

## 11. Fichiers

`DECISION_3B.md` (verdict par brique) · `RESULTATS_3B.csv` (agrégats par bras, groupe, horizon, graine) · `CONTRASTES_3B.csv` · `JUGEMENT_3B.json` · `PARAMETRES_POPULATION.csv` · `CITATIONS.md` · `verrous\` (découpage, paramètres, taux, protocole, ouverture) · `code\`, `sorties\`, `modeles\`.

`verrous\DECOUPAGE_3B_LOCK.json`, `donnees_privees\` et `sorties\dev\` contiennent des identifiants pseudonymes : ce ne sont pas des livrables partageables.

---

**STOP.** Ni 3C, ni 3D, ni ouverture de `test.parquet` ou des études réservées sans nouveau mandat.
