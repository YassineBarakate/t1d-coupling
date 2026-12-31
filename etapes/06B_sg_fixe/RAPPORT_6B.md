# ÉTAPE 6B — VARIANTE À `SG` FIXÉ

**Verdict : GO.** Les cinq conditions préenregistrées sont satisfaites sur TRAIN, au poids principal
désigné par la règle. Un prior ordonné, plausible et **sans déplacement** est atteignable par
recalibrage, dans les bornes de P5.

**Aucun réseau n'a été entraîné. La phase 2 n'est pas lancée.** Elle est à décider, pas à faire.

**Le NO-GO de la phase 1 n'est pas révisé.** Il était préenregistré et reste le verdict de cette
formulation-là, où `SG` était estimé. Cette étape est une variante déclarée.

Verrou de préenregistrement : `PROTOCOLE_6B.json`, empreinte
`5dd8a678ee3002f68b589e39ab0cf259a4921a0bc906257d25da60b3dbc80aff`, écrit avant tout recalibrage.
Tout chiffre cité ici est réimprimé avec sa source par `code\h_chiffres6b.py`.

---

## 1. Ce qui change, et ce qui ne change pas

`SG` est fixé à **0,02**, sa valeur physiologique par défaut, et retiré du vecteur estimé. Seuls
`κI`, `κM` et `Gref` sont calibrés. Tout le reste est repris sans modification : filtre
d'acceptation, perte de Huber, bornes de P5 pour les trois paramètres restants, les trois départs,
les douze charnières, la marge de **0,30 mmol/L**, les instants 60/90/120 min, l'état initial de 3C,
DOP853 à rtol 1e-11 / atol 1e-12, le découpage `DECOUPAGE_3B_LOCK` — TRAIN 696, DEV 77,
VALIDATION 137 — et le budget `max_nfev = 300`.

`SG` fixé n'est pas une cible d'amplitude. C'est une cinétique imposée, du même genre que `ke`, `p2`,
`tauI`, `tauG` et `tauC`, qui sont fixées depuis 3B. Le résidu ne contient toujours que les données
et les charnières d'ordre : **aucune valeur cible n'est fournie à l'optimiseur**, et la contrainte
dit toujours seulement « plus doit donner plus, d'au moins la marge ».

### Conduite du recalibrage

Le contrôle sur DEV a précédé TRAIN, comme le mandat l'exige.

| Partition | Poids | Sujets | Secondes | Replis | nfev médian | nfev q90 | Au budget (300) |
|---|---|---|---|---|---|---|---|
| DEV (contrôle) | 100 | 77 | 337,5 | **0** | 27 | 36 | **0** |
| TRAIN | 1 | 696 | 3 270,1 | **0** | 18 | 26 | **0** |
| TRAIN | 10 | 696 | 2 425,6 | **0** | 23 | 29 | **0** |
| TRAIN | 100 | 696 | 3 011,8 | **0** | 28 | 36 | **0** |
| VALIDATION | 100 | 137 | 608,0 | **0** | 29 | 35 | **0** |

Aucun repli, nulle part. Le budget de 300 évaluations reste très peu contraignant avec un paramètre
de moins : le 90ᵉ centile ne dépasse pas 36, soit 12 % du budget, et aucun sujet ne l'atteint. C'est
le défaut qui avait produit un faux NO-GO sur DEV en phase 1, et il ne se reproduit pas.

---

## 2. Règle de choix du poids principal

La règle, déclarée au verrou et non renégociable : **le poids principal est le plus faible des trois
rapports qui satisfait la condition 1** (ordre respecté à 1e-3 par au moins 95 % des sujets), évaluée
sur TRAIN. Les conditions 2 à 5 sont ensuite jugées sur ce poids-là, et sur lui seul.

| Rapport | Part respectant l'ordre à 1e-3, TRAIN | Condition 1 (≥ 95 %) |
|---|---|---|
| 1 | 0,29 % | échoue |
| 10 | 55,32 % | échoue |
| **100** | **100,00 %** | **satisfait** |

**Le poids principal est r = 100.** Il est le seul des trois à satisfaire la condition 1, donc la
règle le désigne sans ambiguïté : le « plus faible qui satisfait » et le « seul qui satisfait »
coïncident.

### Une prédiction du mandat est infirmée

Le mandat justifiait la règle ainsi : « avec `SG` fixé, la contrainte a moins de travail et un poids
faible pourrait désormais suffire ». La mesure dit le contraire, et il faut le dire.

| Rapport | Ordre à 1e-3, `SG` libre (phase 1) | Ordre à 1e-3, `SG` fixé (6B) |
|---|---|---|
| 1 | 3,30 % | **0,29 %** |
| 10 | 45,83 % | 55,32 % |
| 100 | 100,00 % | 100,00 % |

À r = 1, fixer `SG` rend la condition 1 **dix fois moins souvent satisfaite**, pas plus. À r = 10,
l'amélioration est modeste (45,83 → 55,32 %) et reste très loin du seuil. L'explication est la même
que celle du diagnostic de phase 1, prise à l'envers : la réponse à 50 g décroît monotonement en
`SG`, donc baisser `SG` était le chemin le moins coûteux pour satisfaire la charnière des glucides.
Fermer ce chemin ne donne pas moins de travail à la contrainte — cela lui en donne **plus**, puisque
l'ordre doit désormais être obtenu par `κI`, `κM` et `Gref` seuls. Le poids faible ne suffit pas
davantage qu'avant ; il suffit moins.

La règle n'en est pas affaiblie : elle a été posée avant lecture, elle désigne r = 100, et elle
aurait désigné un poids plus faible si un poids plus faible avait suffi. Mais sa justification
écrite reposait sur une prédiction que la mesure contredit.

---

## 3. Les cinq conditions, au poids principal r = 100

Le verdict porte sur **TRAIN**. DEV et VALIDATION sont rapportées en regard, sans verdict.

| № | Condition | Seuil | TRAIN (696) | Verdict |
|---|---|---|---|---|
| 1 | Ordre respecté, tolérance 1e-3 | ≥ 95 % | **100,00 %** | ✔ |
| 2 | Sensibilité à 1 U dans [0,5 ; 6] | ≥ 90 % | **100,00 %** | ✔ |
| 3 | `κI` à une borne | < 10 % | **0,00 %** | ✔ |
| 3 | `κM` à une borne | < 10 % | **0,43 %** | ✔ |
| 4 | `Gref` à une borne | < 10 % | **0,00 %** | ✔ |
| 4bis | `Gref` médian dans [5 ; 12] | — | **9,593** | ✔ |
| 4bis | Part de `Gref` dans [4 ; 16] | ≥ 90 % | **98,71 %** | ✔ |
| 5 | Réponse médiane à 50 g, 120 min, dans [1,7 ; 6,8] | — | **3,925** | ✔ |

**Les cinq sont satisfaites, et aucune de justesse.** La plus serrée est la condition 4bis sur la
part : 98,71 % contre un seuil de 90 %, soit 8,71 points de marge, avec 1,29 % des sujets au-dessus
de 16 mmol/L et **aucun** en dessous de 4.

### En regard, les deux autres partitions

| Grandeur | Seuil | TRAIN (696) | DEV (77) | VALIDATION (137) |
|---|---|---|---|---|
| Ordre respecté à 1e-3 | ≥ 95 % | 100,00 % | 100,00 % | 100,00 % |
| Sensibilité dans [0,5 ; 6] | ≥ 90 % | 100,00 % | 100,00 % | 100,00 % |
| `κI` à une borne | < 10 % | 0,00 % | 0,00 % | 0,00 % |
| `κM` à une borne | < 10 % | 0,43 % | 1,30 % | 0,00 % |
| `Gref` à une borne | < 10 % | 0,00 % | 0,00 % | 0,00 % |
| `Gref` médian | [5 ; 12] | 9,593 | 9,914 | 9,687 |
| Part de `Gref` dans [4 ; 16] | ≥ 90 % | 98,71 % | 100,00 % | 99,27 % |
| Réponse à 50 g, 120 min | [1,7 ; 6,8] | 3,925 | 4,533 | 4,383 |
| Réponse à 1 U, 120 min | — | −0,818 | −0,822 | −0,817 |
| Sensibilité : min / médiane / max | — | 0,732 / 0,867 / 1,157 | 0,695 / 0,871 / 1,010 | 0,718 / 0,867 / 1,003 |
| Défaut d'ordre : médian / maximal | — | 9,40e−5 / 2,61e−4 | 9,40e−5 / 2,07e−4 | 1,02e−4 / 2,48e−4 |

**Les cinq conditions sont satisfaites sur les trois partitions**, sans exception et sans qu'aucune
soit limite. Ce n'est pas un verdict sur DEV ni sur VALIDATION — le verdict porte sur TRAIN seul, et
`VALIDATION` n'est pas ouverte ici pour en rendre un — mais c'est un indice que le résultat ne tient
pas à la partition de référence. Les trois distributions de `Gref` sont presque superposables
(médianes 9,593 / 9,914 / 9,687) et les trois sensibilités aussi (0,867 / 0,871 / 0,867).

---

## 4. La condition de non-déplacement

C'est le cœur de l'étape, et la seule chose que la phase 1 n'avait pas obtenue. L'implausibilité
s'était déplacée une fois, de `κI` et `κM` vers `SG` (par ses bornes) **et vers `Gref`** (par sa
distribution, sans qu'aucune borne soit touchée — ce second déplacement n'était pas relevé par le
mandat et il a fallu corriger le rapport de phase 1 pour le dire).

| | 3C, sans contrainte | Contraint, `SG` libre, r = 100 | **Contraint, `SG` fixé, r = 100** |
|---|---|---|---|
| `κI` à une borne | 17,39 % | 0,00 % | **0,00 %** |
| `κM` à une borne | 21,26 % | 0,29 % | **0,43 %** |
| `SG` à une borne | 19,83 % | **78,45 %** | **0,00 %** (fixé, intérieur aux bornes) |
| `Gref` à une borne | 0,00 % | 1,29 % | **0,00 %** |
| `Gref` : q1 / médiane / q3 | 6,03 / 7,29 / 9,38 | 18,07 / **25,18** / 34,01 | **8,48 / 9,59 / 11,17** |
| `Gref` : maximum | 25,29 | **60,00** (à la borne) | **18,19** |
| `Gref` : part dans [4 ; 16] | 95,55 % | **19,54 %** | **98,71 %** |

`SG` fixé à 0,02 est intérieur à ses bornes de P5 [0,002 ; 0,04] — la ligne « `SG` à une borne » vaut
donc 0,00 % par construction et ne prouve rien par elle-même ; ce qu'elle dit, c'est que la variante
retire le paramètre du jeu plutôt que de le pousser contre une borne.

Le fait à retenir est la ligne `Gref` : **elle revient là où 3C la laissait, et un peu mieux.** La
médiane passe de 25,18 à 9,59 mmol/L, la dispersion se resserre (q1–q3 de 8,48 à 11,17 contre 18,07
à 34,01), le maximum tombe de 60,00 — la borne — à 18,19, et la part dans le domaine physiologique
large remonte de 19,54 % à 98,71 %, au-dessus même des 95,55 % de 3C. Aucun des trois paramètres
estimés ne migre.

La mécanique est celle qu'on attend du champ de vecteurs : le terme de rappel est `SG·(Gref − Gp)`.
Avec `SG` libre, l'optimiseur le réduisait d'un facteur dix pour éteindre le rappel et laisser
`Gref` dériver sans conséquence sur la trajectoire ; `Gref` n'était alors plus contraint par rien.
Avec `SG` tenu à 0,02, le rappel reprend son poids et `Gref` doit rester près du niveau glycémique.

---

## 5. Ce que la contrainte obtient sur l'amplitude

La méthode ne vise aucune amplitude : c'est son principe, et le résidu n'en contient aucune. Les
amplitudes obtenues sont donc des conséquences, à rapporter sans les présenter comme un objectif.

### Réponses signées, médianes sur TRAIN

| Colonne | 50 g à 60 min | 90 min | 120 min | 1 U à 60 min | 90 min | 120 min |
|---|---|---|---|---|---|---|
| 3C, sans contrainte | 0,512 | 0,791 | 0,948 | −0,038 | −0,091 | −0,146 |
| Contraint, `SG` libre, r = 100 | 2,764 | 4,382 | 5,448 | −0,300 | −0,760 | −1,253 |
| **Contraint, `SG` fixé, r = 100** | **2,993** | **3,874** | **3,925** | **−0,300** | **−0,616** | **−0,818** |
| Référence (UOM / clinique) | — | — | +3,41 | — | — | −2 à −3 |

**Sur les glucides, le résultat est meilleur que celui de la phase 1.** La réponse médiane à 50 g à
120 min vaut 3,925 mmol/L contre une référence UOM de 3,41, soit un écart de **+15 %**, là où le
prior contraint à `SG` libre donnait 5,448, soit **+60 %**. La condition 5 bornait l'amplitude à un
facteur 2 de part et d'autre de 3,41, c'est-à-dire [1,7 ; 6,8] ; les deux y tiennent, mais la
variante à `SG` fixé tombe bien plus près.

**Sur l'insuline, le résultat est moins bon, et il reste loin de la clinique.** La réponse médiane à
1 U à 120 min vaut −0,818 mmol/L, contre −1,253 à `SG` libre et une attente clinique de −2 à −3. La
médiane de la sensibilité à 1 U suit : 0,867 mmol/L/U, contre 1,902 à `SG` libre et 0,227 en 3C. La
contrainte multiplie donc la sensibilité par **3,8** par rapport à 3C, mais elle la laisse à moins de
la moitié du bas de l'intervalle clinique.

Il faut être exact sur ce que la condition 2 établit et ce qu'elle n'établit pas. Elle demande que la
sensibilité soit dans [0,5 ; 6] mmol/L/U, et **100 % des sujets y sont** — la distribution entière
tient entre 0,732 et 1,157, ce qui est une amélioration nette sur 3C, dont la distribution allait de
0,0006 à 3,154 avec 22,84 % seulement dans l'intervalle. Mais 0,5 est le **plancher** de cet
intervalle de plausibilité, pas sa valeur attendue ; être à 0,867 signifie être plausible et faible.
La réponse insulinique du prior reste donc sous la plage clinique, et ce n'est pas une condition de
cette étape, donc cela ne change pas le verdict — mais cela doit être dit.

### La part des événements

C'était la septième des huit grandeurs de référence du mandat de l'étape 6, et elle bouge dans le bon
sens. La médiane du rapport entre l'effet des événements — repas et bolus — et la dérive vers `Gref`
passe de **1,054** en 3C à **2,438** ici, contre 0,995 pour le prior contraint à `SG` libre. Autrement
dit : la trajectoire du prior est désormais menée par les événements plus de deux fois plus que par le
rappel vers `Gref`, là où les deux se valaient en 3C et où la contrainte à `SG` libre ne changeait
rien à cet équilibre. C'est la conséquence attendue d'un prior à la fois plus réactif aux glucides et
rendu à un `Gref` physiologique : le rappel reprend un poids normal, et les événements pèsent plus que
lui. DEV et VALIDATION donnent 2,747 et 2,704.

### Existence et atteignabilité ne coïncident pas

Le diagnostic de la phase 1 avait établi l'**existence** par substitution : remettre `SG` à 0,02 dans
le prior contraint, sans réoptimiser, donnait une réponse à 50 g de 2,559 mmol/L, 100 % de
sensibilité plausible et un défaut d'ordre exactement nul. Le recalibrage de cette étape teste
l'**atteignabilité**, et il n'arrive pas au même point : 3,925 au lieu de 2,559.

Les deux encadrent la référence UOM de 3,41, l'un par en dessous, l'autre par au-dessus. Le
recalibrage réoptimise `κI`, `κM` et `Gref` sous la contrainte au lieu de garder ceux du prior à `SG`
libre, et il trouve un point différent — et plus réactif. L'existence prouvée par substitution était
donc une borne inférieure sur ce que le recalibrage pouvait obtenir, pas sa prédiction.

---

## 6. Défaut d'ordre et coût d'ajustement

### Défaut d'ordre, médianes et maxima sur TRAIN

| Colonne | Défaut médian | Défaut maximal | Part respectant à 1e-3 |
|---|---|---|---|
| 3C, sans contrainte | 1,329 | 3,567 | 1,01 % |
| `SG` fixé, r = 1 | 1,496e−1 | 6,226e−1 | 0,29 % |
| `SG` fixé, r = 10 | 9,460e−4 | 1,476e−1 | 55,32 % |
| **`SG` fixé, r = 100** | **9,400e−5** | **2,610e−4** | **100,00 %** |

Au poids principal, le défaut maximal sur les 696 sujets vaut 2,61e−4 mmol/L, soit moins d'un
millième de la marge de 0,30. L'ordre est respecté à la précision où la question cesse d'avoir un
sens physiologique.

### Coût d'ajustement aux données — rapporté, sans seuil

| Colonne | Coût de données médian | Facteur contre 3C |
|---|---|---|
| 3C, sans contrainte | 0,010715 | — |
| Contraint, `SG` libre, r = 100 (phase 1) | 0,050249 | × 4,69 |
| `SG` fixé, r = 1 | 0,053574 | × 5,00 |
| `SG` fixé, r = 10 | 0,060280 | × 5,63 |
| **`SG` fixé, r = 100 (TRAIN)** | **0,061463** | **× 5,74** |
| `SG` fixé, r = 100 (DEV) | 0,057844 | × 5,40 |
| `SG` fixé, r = 100 (VALIDATION) | 0,061664 | × 5,75 |

Le mandat prévoyait que ce facteur puisse monter avec un paramètre de moins, et il monte : de 4,69 à
**5,74**. L'ajustement aux glycémies se dégrade donc davantage que dans la phase 1. Ce n'est soumis à
aucun seuil et cela ne change pas le verdict, mais c'est la contrepartie mesurable de ce qui précède :
un prior ordonné et plausible s'obtient, et il décrit moins bien les données que le prior inerte de
3C.

Cette grandeur n'est pas une mesure de qualité de prévision. Ce qu'elle dit de la prévision, seule la
phase 2 pourrait le dire, et la phase 2 n'est pas faite.

---

## 7. Contrôles

### Recalculs indépendants

`f_recalcul6b.py` refait les chiffres clés sans réutiliser `b_mesures.py` ni `d_mesurer6b.py` :
membre de droite du système réécrit à partir des équations, solveur RK45 au lieu de DOP853,
tolérances resserrées à rtol 1e-10 / atol 1e-12, et comparaison **sujet par sujet** sur les valeurs
du CSV, non sur les médianes agrégées — un accord sur une médiane ne porte que sur un sujet.

| Colonne | Partition | Verdict | Écart maximal par sujet | Lignes > 1e-9 | Paramètres identiques |
|---|---|---|---|---|---|
| 3C, sans contrainte | TRAIN | **ACCORD** | 6,709e−10 | 0 | oui |
| `SG` fixé, r = 1 | TRAIN | **ACCORD** | 7,387e−10 | 0 | oui |
| `SG` fixé, r = 10 | TRAIN | **ACCORD** | 9,241e−10 | 0 | oui |
| `SG` fixé, r = 100 | TRAIN | **ACCORD** | 8,910e−10 | 0 | oui |
| `SG` fixé, r = 100 | DEV | **ACCORD** | 8,997e−10 | 0 | oui |
| `SG` fixé, r = 100 | VALIDATION | **ACCORD** | 7,050e−10 | 0 | oui |

Seuil d'alerte 1e-6 mmol/L ; l'écart observé est trois ordres de grandeur en dessous, sur
696 + 696 + 696 + 696 + 77 + 137 lignes. Les parts aux bornes sont des comptages exacts : l'écart y
est nul. Toutes les colonnes du tableau comparatif passent par le même chemin de mesure, comme le
mandat l'exige, et la copie de `b_mesures.py` placée sous 6B a la même empreinte que celle de
l'étape 6.

Un incident de conduite, sans effet sur un résultat : `f_recalcul6b.py` nomme sa sortie d'après
l'étiquette seule et non d'après la partition, de sorte que le recalcul de VALIDATION a écrasé celui
de TRAIN, qui portait la même étiquette. Les deux fichiers ont été renommés par partition et le
recalcul de TRAIN a été refait à l'identique — l'écart maximal par sujet, 8,910e−10, est celui du run
refait. Aucune mesure ni aucun paramètre n'a été touché : seul un fichier de contrôle avait été
écrasé, et il a été reproduit par le même script sur les mêmes entrées.

### Intégrité

`PROTOCOLE_6B` est **intact**. Sur les neuf fichiers de code que le verrou fige, huit sont identiques
à leur empreinte et un porte une correction consignée — `f_recalcul6b.py`, `1db3afcb…` → `7ac287f1…`,
l'ajout de la comparaison sujet par sujet, aucune tolérance assouplie. **Aucun écart non consigné.**
Les quatre scripts écrits après le verrou, qui ne pouvaient donc pas y figurer, sont recensés avec
leurs empreintes dans `CODE_HORS_VERROU_6B.json` ; aucun ne participe au verdict. Les sept copies de
code d'étapes antérieures sont identiques à leurs originaux.

`DECOUPAGE_3B_LOCK` est **intact** : TRAIN 696 (AZT1D 13, Loop 545, ReplaceBG 138), DEV 77,
VALIDATION 137. `v3_core.py` et `v5_final.py` sont identiques aux sources de référence de
`T1D_V6_ETAPES_1_2\code2`.

### Scellés

`test.parquet`, PEDAP, OhioT1DM et T1D-UOM n'ont pas été lus. **VALIDATION n'a pas été ouverte pour
un verdict** : elle est mesurée en regard, comme en phase 1, et le verdict porte sur TRAIN. Aucune
écriture hors de `T1D_V6_ETAPE_6B\`. Aucun paquet installé. Aucun identifiant de sujet dans les
livrables partagés : les mesures par sujet restent sous `donnees_privees\`, indexées par un entier
anonyme.

---

## 8. Conclusion — laquelle des deux lectures s'applique

**C'est la lecture GO.** Un prior ordonné, plausible et sans déplacement est **atteignable par
recalibrage**, et non seulement existant par substitution. Les cinq conditions sont satisfaites sur
TRAIN au poids principal, aucune de justesse, et les deux autres partitions les satisfont également
en regard, avec des distributions presque superposables.

Ce que cela autorise, sans le faire :

- La question que la phase 2 de l'étape 6 devait trancher — la contrainte d'ordre, une fois le prior
  rendu plausible, change-t-elle la prévision aux horizons longs ? — redevient posable. Elle
  l'était devenue sans objet par le NO-GO de la phase 1, puisqu'il n'y avait pas de prior plausible à
  mettre dans le réseau.
- Le bras `Pord` aurait désormais un prior dont les trois défauts constatés en 3B, 3C et à l'étape 5
  sont corrigés : ordre respecté, sensibilité plausible pour tous les sujets, et aucun paramètre
  massé contre une borne ou dérivant hors du domaine physiologique.

Ce que cela n'autorise pas, et qu'il faut peser avant de décider :

- La réponse insulinique reste sous la plage clinique (−0,818 contre −2 à −3 mmol/L), même si elle
  est désormais dans l'intervalle de plausibilité. Le prior est ordonné et réactif ; il n'est pas
  pour autant d'amplitude clinique sur l'insuline.
- L'ajustement aux données se dégrade d'un facteur 5,74 contre 3C, davantage qu'en phase 1. Ce que
  cela coûte en prévision est inconnu et ne peut pas être deviné.
- `VALIDATION` a déjà été ouverte en 3B, en 3C et à l'étape 5. Une phase 2 ne pourrait pas la
  présenter comme un test indépendant. Une confirmation réellement propre exigerait `test.parquet`,
  qui reste scellé.

**La phase 2 n'est pas lancée. Aucun réseau n'a été entraîné dans cette étape.** Conformément au
mandat, l'étape s'arrête ici et attend une décision.
