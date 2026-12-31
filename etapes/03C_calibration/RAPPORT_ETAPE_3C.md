# Étape 3C — Prior calibré par patient, avec contrôle de plausibilité

Marquage : [LU] vu dans un fichier · [CALCULÉ] produit par le code de cette étape · [DÉDUIT] · [INCONNU].

## 1. Verdict

Le prior calibré par patient **n'améliore pas** la prévision à 60/90/120 min chez des patients jamais
vus, et **ne la dégrade pas de façon établie**. Le contraste principal Pcal contre D2 vaut
**−1,11 %** sur VALIDATION, IC 95 % **[−2,64 ; 0,36]**, lecture **INDÉTERMINÉ** [CALCULÉ]. Le signe
s'inverse entre DEV (+0,54 %) et VALIDATION (−1,11 %) [CALCULÉ].

Mais la conclusion la plus importante de 3C est méthodologique : **cette étape n'a pas la puissance de
trancher un effet de 1 %**. Deux graines du même bras diffèrent jusqu'à **2,89 %** avec un IC 95 % qui
exclut zéro (Pcal0, graines 149 contre 397, sur VALIDATION) [CALCULÉ]. Le plancher de bruit dépasse
l'effet cherché. Voir la section 6.

## 2. Contrôle de plausibilité (exigé avant tout entraînement)

Le prior calibré **n'est pas inerte** : la médiane de la part des événements vaut **1,0544** sur TRAIN
et **0,9811** sur VALIDATION, au-dessus du seuil de 0,25 du mandat [CALCULÉ]. La phrase « le prior
calibré reste inerte » n'a donc pas lieu d'être écrite.

Protocole : `reference_solution` depuis Gp = Gs = 9 mmol/L, basal constant au débit médian du patient,
cascades vides, écart à la trajectoire sans événement [LU `code\c_plausibilite.py`].

| Quantité (TRAIN, 696 patients) | Min | Q1 | Médiane | Q3 | Max | Population 3B |
|---|---|---|---|---|---|---|
| Sensibilité à 1 U (mmol/L) | 0,001 | 0,049 | 0,227 | 0,471 | 3,154 | 0,180 |
| Repas de 10 g (mmol/L) | 0,001 | 0,029 | 0,213 | 0,463 | 2,551 | 0,127 |
| 60 g + 6 U sur 120 min (mmol/L) | 0,003 | 0,424 | 0,947 | 1,663 | 10,010 | 0,163 |
| Dérive vers Gref sur 120 min (mmol/L) | 0,004 | 0,546 | 1,030 | 1,766 | 4,163 | 1,057 |
| Part des événements | 0,001 | 0,389 | 1,054 | 2,377 | 228,878 | 0,154 |

Le protocole reproduit les chiffres cités dans le mandat pour les paramètres de population de 3B
(0,163 mmol/L pour 60 g + 6 U contre 1,057 de dérive ; 0,180 pour 1 U) [CALCULÉ].

Deux réserves, et elles pèsent sur l'interprétation :

- **La sensibilité à l'insuline reste hors de l'ordre clinique pour la plupart des patients.** Seuls
  **22,84 %** des patients de TRAIN et **20,44 %** de VALIDATION ont une sensibilité entre 0,5 et
  6 mmol/L par U [CALCULÉ]. La médiane, 0,227 mmol/L/U, reste environ deux fois sous la borne basse.
- **La dispersion est extrême et la queue haute est absurde.** Un patient de TRAIN atteint 10,010 mmol/L
  de déplacement pour 60 g + 6 U, et la part des événements monte à 228,878 chez un patient dont la
  dérive est quasi nulle [CALCULÉ]. Sur TRAIN, 17,39 % des patients ont kappa_I à une borne, 21,26 %
  kappa_M et 19,83 % SG ; Gref jamais [CALCULÉ]. Les bornes sont celles de P5, inchangées.

Ce contrôle est descriptif : il n'a sélectionné aucun patient, et aucun critère n'en dépend.

## 3. Calibration causale et origines

Calibration sur les **14 premiers jours valides** de chaque patient, objectif I0 de P5, trois départs
dont les valeurs de population de 3B, bornes de P5 [LU `code\b_calibration.py`]. **Aucun repli** sur les
910 patients des trois partitions [CALCULÉ]. Coût CPU : 2,0 s pour 20 patients, 65,7 s pour les 696 de
TRAIN [CALCULÉ].

Accumuler 14 jours valides demande beaucoup plus que 14 jours de calendrier : la fin de fenêtre tombe
au jour **70** en médiane sur TRAIN, **78** sur DEV, **83** sur VALIDATION [CALCULÉ]. Les origines de
modèle commencent après cette fenêtre, fenêtre d'entrée de 60 min comprise, d'où leur réduction :

| Partition | Patients | Origines 3C | Origines 3B | Réduction |
|---|---|---|---|---|
| TRAIN | 696 | 1 328 106 | 1 356 579 | 2,10 % |
| DEV | 77 | 899 138 | 1 067 339 | 15,76 % |
| VALIDATION | 137 | 1 577 934 | 1 875 660 | 15,87 % |

TRAIN est peu touché parce que le plafond de 2 000 origines par patient l'amortit ; DEV et VALIDATION,
sans plafond, perdent le début de chaque enregistrement [DÉDUIT].

## 4. Résultats sur VALIDATION

137 patients, 1 577 934 origines, moyenne des trois graines puis moyenne à poids égal par patient
[CALCULÉ]. MARD en % :

| Bras | 5 | 10 | 15 | 30 | 60 | 90 | 120 | 60-90-120 |
|---|---|---|---|---|---|---|---|---|
| D2 (direct) | 1,77 | 3,66 | 5,51 | 10,48 | 17,52 | 21,73 | 24,05 | **21,10** |
| M (moyenne seule) | 1,79 | 3,65 | 5,62 | 10,83 | 17,75 | 21,68 | 24,02 | 21,15 |
| Pcal0 (calibré, λ=0) | 1,79 | 3,70 | 5,66 | 10,64 | 17,85 | 21,85 | 24,27 | 21,32 |
| Pcal (calibré, λ=0,003) | 1,79 | 3,64 | 5,62 | 10,75 | 17,83 | 21,88 | 24,29 | 21,33 |
| Prior M seul | 2,14 | 4,27 | 6,37 | 11,87 | 19,08 | 22,80 | 24,86 | 22,25 |
| Prior de population seul | 2,15 | 4,26 | 6,33 | 11,75 | 19,09 | 22,92 | 24,99 | 22,33 |
| Prior calibré seul | 2,14 | 4,27 | 6,38 | 11,87 | 19,15 | 22,93 | 25,04 | 22,37 |
| Persistance | 2,82 | 5,32 | 7,59 | 13,34 | 21,68 | 27,08 | 30,82 | 26,53 |

**Le résultat le plus net de 3C ne vient pas des réseaux mais des priors seuls** : rendre le prior
physiologiquement réactif l'a rendu **moins** exact, pas plus. À 60-90-120, le prior calibré seul
(22,37) fait moins bien que le prior de moyenne seule (22,25) et que le prior de population de 3B
(22,33) [CALCULÉ]. La réactivité aux événements ne se traduit pas en exactitude.

Autres métriques à 60-90-120 min [CALCULÉ] :

| Bras | MAE | RMSE | Biais | MARD hypo < 3,9 | MARD hyper > 10 |
|---|---|---|---|---|---|
| D2 | 1,73 | 2,39 | −0,83 | 66,43 | 28,03 |
| M | 1,73 | 2,38 | −0,81 | 68,91 | 28,76 |
| Pcal | 1,76 | 2,41 | −0,88 | 67,38 | 29,35 |
| Pcal0 | 1,75 | 2,40 | −0,86 | 69,09 | 29,25 |
| Persistance | 1,99 | 2,67 | 0,02 | 82,72 | 24,45 |

L'hypoglycémie reste hors de portée de tous les bras : plus de 66 % de MARD à 60-90-120, contre 82,72
pour la persistance [CALCULÉ]. Elle concerne 3,44 à 3,60 % des cibles selon l'horizon, et tous les 137
patients en ont [CALCULÉ]. En hyperglycémie, la persistance bat tous les réseaux (24,45 contre 28,03
au mieux) [CALCULÉ].

**Seuils exploratoires, rapportés sans optimisation** : à 30 min, le meilleur bras est à 10,48 % contre
un seuil de 7 % ; à 60-90-120, à 21,10 % contre 12 %. **Aucun seuil n'est atteint** [CALCULÉ].

**Rappel de 3B, sans réentraînement et sur des origines différentes** (VALIDATION 3B : 1 875 660
origines contre 1 577 934 ici) : D 20,9047, S 20,8881, P0 20,9134, P 20,8970 à 60-90-120 [LU
`...3B\RESULTATS_3B.csv`]. Les valeurs de 3C sont plus élevées pour tous les bras. Les deux jeux ne sont
pas comparables terme à terme.

## 5. Contrastes

Bootstrap apparié par patient, 5 000 tirages, correction de Holm sur les secondaires [CALCULÉ].

| Contraste | Rôle | Gain relatif | IC 95 % | p Holm | Patients améliorés | Lecture |
|---|---|---|---|---|---|---|
| Pcal contre D2 | principal | −1,11 % | −2,64 à 0,36 | — | 42 % | INDÉTERMINÉ |
| Pcal contre Pcal0 | résidu physique | −0,06 % | −0,25 à 0,12 | 0,994 | 51 % | ÉQUIVALENCE |
| Pcal contre M | insuline et repas | −0,87 % | −2,47 à 0,97 | 0,940 | 35 % | INDÉTERMINÉ |
| M contre D2 | retour vers la moyenne | −0,24 % | −1,59 à 0,86 | 0,994 | 53 % | INDÉTERMINÉ |
| Prior calibré seul contre prior M seul | prior sans réseau | −0,56 % | −1,48 à 0,14 | 0,598 | 58 % | INDÉTERMINÉ |

Seul le résidu physique est tranché : **λ = 0,003 ne change rien** (ÉQUIVALENCE, IC entièrement dans
±0,25 %). C'est le même constat qu'en 3B.

Sous-groupes du contraste principal [CALCULÉ] :

| Groupe | Patients | Gain relatif | IC 95 % | Lecture |
|---|---|---|---|---|
| Loop | 107 | −1,31 % | −3,21 à 0,42 | INDÉTERMINÉ |
| ReplaceBG | 27 | −0,52 % | −1,82 à 0,77 | INDÉTERMINÉ |
| < 18 ans | 42 | −1,92 % | −3,53 à −0,33 | PERTE |
| ≥ 18 ans | 95 | −0,68 % | −2,96 à 1,27 | INDÉTERMINÉ |
| Q1, prior le moins réactif | 35 | 0,55 % | −2,28 à 4,03 | INDÉTERMINÉ |
| Q2 | 34 | −1,52 % | −6,47 à 1,88 | INDÉTERMINÉ |
| Q3 | 34 | −1,74 % | −3,02 à −0,39 | PERTE |
| Q4, prior le plus réactif | 34 | −1,76 % | −3,83 à 0,23 | INDÉTERMINÉ |

**Il n'y a pas de relation dose-effet entre la réactivité du prior et son bénéfice.** Q1 (le moins
réactif) est le seul quartile où Pcal fait mieux que D2 ; Q3 et Q4 lui sont défavorables. Si la
physiologie aidait, l'ordre serait inverse [DÉDUIT].

AZT1D, 3 patients, 1 665 origines, descriptif seulement : D2 19,01 · Pcal 18,73 · M 18,70 · prior
calibré seul 19,63 · persistance 23,14 [CALCULÉ]. Aucun contraste n'y est calculé.

Le traitement reste confondu avec l'étude et le capteur : **aucune conclusion sur un effet du
traitement** n'est tirée. Loop sous G6 paraît lissé ; les horizons courts y sont à prendre avec
prudence [LU audit 3A].

## 6. Pourquoi aucune lecture fine n'est soutenable

Deux faits mesurés, nouveaux par rapport à 3B.

**a) Les 12 réseaux de 3C surapprennent ; ceux de 3B non** [CALCULÉ `sorties\DIAGNOSTIC_3C.json`]. La
perte d'ajustement baisse régulièrement, mais la MARD DEV à 60/90/120 monte. Époques retenues : **1 à
11** en 3C contre **16 à 24** en 3B. Dégradation entre le minimum et la dernière époque : médiane
**0,4425** point en 3C, maximum **1,1085** ; en 3B, médiane **0,0096**, maximum **0,0405**.

**b) Le bruit entre graines dépasse l'effet cherché.** Contraste placebo, deux graines du même bras,
même bootstrap que les contrastes du mandat, sur VALIDATION [CALCULÉ] :

| Bras | Étendue (point) | Écart max | Couples dont l'IC exclut zéro |
|---|---|---|---|
| Pcal | 0,0799 | 0,37 % | 0 sur 3 |
| M | 0,1998 | 0,95 % | 1 sur 3 |
| D2 | 0,2127 | 1,00 % | 0 sur 3 |
| Pcal0 | 0,6271 | **2,89 %** | **3 sur 3** |

En 3B, l'étendue entre graines sur VALIDATION allait de 0,0080 à 0,0261 point. Ici elle atteint 0,6271.
Avec les règles de lecture du mandat, **deux modèles identiques au germe près seraient déclarés en
BÉNÉFICE l'un contre l'autre** (Pcal0 149 contre 397 : +2,89 %, IC [2,31 ; 3,60]). Un contraste de
−1,11 % ne peut pas être distingué de ce bruit avec trois graines.

**Cause [INCONNU].** Architecture, perte, budget, taux, lots et normalisation sont ceux de 3B ; les
constantes de normalisation coïncident à 0,009 près en valeur absolue. Le seul changement de protocole
est l'exclusion des 14 premiers jours valides. Le mécanisme n'est pas établi et je ne le devine pas. Le
bras le plus instable, D2 sur DEV, n'a aucun prior : l'instabilité ne vient donc pas de la calibration
par patient [DÉDUIT].

## 7. Protocole, vérifications, intégrité

- **Verrou du protocole** avant tout entraînement : `4ac058d0…2ce9c7b4`, sur 11 fichiers de `code\`
  [LU `verrous\PROTOCOLE_3C_LOCK.json`].
- **18 tests sur 18 : PASS** [CALCULÉ `sorties\TESTS_3C.json`]. Les 14 de 3B rejoués — causalité (écart
  0 sur 18 origines), unités (2,8e-13), solveur de référence (plasma 2,3e-4, capteur 2,5e-3 mmol/L sur
  16 cas), paramètres 17 032 contre 17 040, initialisation identique, positivité, ancrage, gradients
  (8,7e-9), reprise au bit près, partitions disjointes, marge de 506 pas pour les patients communs,
  scellés fermés — plus les 4 propres à 3C : calibration causale, origines de modèle strictement après
  la fenêtre (marge 1 jour), bras M sans terme repas égal à la limite kappa_M → 0 (1,0e-10) et au
  solveur (6,7e-12), et thêta par patient effectivement utilisé (permuter les thêta change le prior de
  5,06).
- **Réglage : aucun.** Le taux de 3B, 0,003, est repris tel quel. Ce choix **favorise le bras direct**,
  puisqu'il avait été réglé sur D en 3B [LU `...3B\verrous\TAUX_LOCK.json`].
- **Coût** : 7 847 s de GPU, soit 2,18 h, pour 2,22 h annoncées ; 1 971 Mio de VRAM [CALCULÉ].
- **Ouverture de VALIDATION** : une seconde fois, après l'entraînement, avec les empreintes des 12
  réseaux figées ; `22a0949d…5620c0c`. L'évaluation revérifie chaque empreinte avant tout calcul
  [LU `verrous\OUVERTURE_VALIDATION_3C.json`].
- **Scellés** : `test.parquet`, PEDAP, OhioT1DM et T1D-UOM n'ont pas été touchés. Aucune écriture hors
  de `T1D_V6_ETAPE_3C`. Les verrous de 3B ont été vérifiés par SHA-256 et sont intacts.

## 8. Écarts au protocole

1. **Changements de modèle d'assistant** pendant 3C : les notes de session ont annoncé Opus 5, Opus 5.6
   puis Opus 5.5. Les 18 tests ont été rejoués et les verrous de 3B vérifiés après le dernier changement
   connu, avant tout entraînement retenu [LU `verrous\PROTOCOLE_3C_LOCK.json`].
2. **L'étape 3B-bis, commencée puis interrompue, est abandonnée.** Elle a laissé dans 3B
   `code\phys_controle.py`, `code\evenements_bis.py` et `sorties\CONTROLE_PHYSIOLOGIQUE_3B.json`, qui ne
   touchent aucun verrou ni livrable de 3B.
3. **Le verrou ne couvre que 11 fichiers de `code\`**, donc pas les scripts d'évaluation, de livrables
   ni le script qui a écrit le verrou.
4. **`code\diagnostic3c.py` a été écrit après le verrou**, pour la section 6. Aucun critère, aucune
   lecture et aucun choix de modèle n'en dépend.
5. **Ce rapport dépasse les 4 pages demandées.** Je n'ai pas pu le réduire sans retirer des éléments
   exigés par le mandat.

## 9. Limites

- **VALIDATION a été ouverte pour la seconde fois** (3B, puis 3C). Aucun choix de modèle n'y a été fait,
  mais ce n'est plus une confirmation totalement indépendante. Une confirmation propre exigera 3D.
- **Puissance insuffisante** : voir la section 6. Trois graines ne suffisent pas à résoudre 1 % ici.
- **Les résultats sont rétrospectifs** : les heures de réception réelles sont inconnues, les événements
  sont supposés connus à leur heure enregistrée (STOP_CAUSAL).
- **Un patient nouveau n'a pas de gains calibrés** : la calibration exige 14 jours valides, soit 70 à 83
  jours de calendrier en médiane. Ce prior n'est pas utilisable au premier jour.
- **La calibration n'a pas rendu le prior cliniquement plausible** : 4 patients sur 5 restent hors de
  l'ordre de sensibilité attendu, et la queue haute est physiologiquement absurde.
