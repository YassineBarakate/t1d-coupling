# ÉTAPE 6D — diagnostic de la dégradation, sans entraînement

## Statut, à lire avant les chiffres

**Les trois analyses de cette étape sont exploratoires.** Aucun seuil n'a été préenregistré, aucune ne
porte de verdict, aucune ne confirme quoi que ce soit. Elles servent à **engendrer** une hypothèse, qui
devra être préenregistrée et testée à son tour. Aucun réseau n'a été entraîné : les 36 réseaux de 6C sont
gelés et réutilisés tels quels, l'inférence étant rejouée pour produire les quantités par point.

VALIDATION a été ouverte en 6C. Elle est relue ici **sans verdict**, comme en 6B ; **DEV porte le
diagnostic**. Les deux partitions donnent les mêmes conclusions, ce qui est rapporté comme une
reproduction et non comme une confirmation. `test.parquet`, PEDAP, OhioT1DM et T1D-UOM restent scellés.

**Réponse de l'étape, en une ligne : les trois suspects sont écartés.** Le test 2 renvoie explicitement à
« la forme du prior », et une mesure complémentaire, hors mandat, quantifie cette forme et fournit
l'hypothèse à préenregistrer.

---

## 1. Contrôle du mandat

**Les quatorze dégâts en points de MARD sont exacts.** Recalculés depuis `RESULTATS_6C.csv` et
`VALIDATION_6C.csv` sur les valeurs non arrondies, ils concordent à 0,001 près ; trois d'entre eux sont à
la limite de l'arrondi parce que le mandat les a formés à partir d'un tableau déjà arrondi à trois
décimales : 10 min DEV (0,2708 contre 0,270), 5 min VALIDATION (−0,0785 contre −0,078), 60 min VALIDATION
(3,4564 contre 3,457). Sont également exacts : les gains de −15,26 % et −14,97 %, les planchers de 1,03 à
1,16, les douze graines sur douze, `τG` = 60 et `τI` = 55 minutes, et 545 sujets Loop sur 696 dans TRAIN.

### Un écart : le chiffre « de 9 à 47 % » n'est pas retrouvé

Le mandat annonce que l'étape 1 avait mesuré « de 9 à 47 % » de hausses de plus de 3 mmol/L sans glucide
noté sur T1D-UOM. Cette grandeur n'existe pas sous cette forme dans les livrables de l'étape 1. Ce qui s'y
trouve :

- `RAPPORT_ETAPE_1.md` : « Plus de la moitié des hausses de plus de 3 mmol/L à 120 min n'ont aucun repas
  noté (**714 sur 1 395**) », soit **51,18 %**, sur SELECT ;
- la même page : « **32 à 81 %** des bolus sont saisis sans repas proche ».

Les valeurs 33,30 et 31,80 qui figurent dans le tableau des strates de l'étape 1 sont des MARD de
persistance par strate, pas des parts de hausses. Après mesure sur MetaboNet (section 2), l'origine
probable de la confusion apparaît : **9,24 %** est le minimum par sujet et **46,67 %** la médiane par
sujet sur DEV. « 9 à 47 » ressemble donc à un minimum associé à une médiane, et non à une plage.

### Une nuance : le pic dépend de la métrique

Le mandat fonde son raisonnement sur `τG` et `τI` à partir du pic en points de MARD, qui est bien à
60 minutes. Mais en **gain relatif**, le dégât culmine à **30 minutes** sur les deux partitions
(−22,48 % sur DEV, −23,49 % sur VALIDATION, contre −20,05 % et −20,00 % à 60 minutes). Le pic en points
est à 60, le pic relatif à 30, et aucune des deux constantes ne tombe sur 30. La mesure complémentaire de
la section 6 coïncide avec le pic relatif, pas avec le pic en points.

---

## 2. Qualité des journaux de MetaboNet

Définition reprise mot pour mot de l'étape 1 (`etape1.py`, champ `strates`) : hausse si
`y(t+120) − y(t) > 3 mmol/L`, repas si glucides `> 0` dans `(t − 60 ; t + 120]`. Deux ensembles de pas,
parce qu'ils ne disent pas la même chose : les **origines** effectivement utilisées en 6C, et **tous** les
pas où `y(t)` et `y(t+120)` sont valides, ce dernier étant comparable à ce que l'étape 1 mesurait.

| partition | ensemble | hausses | sans repas | part globale | médiane par sujet | min – max par sujet |
|---|---|---|---|---|---|---|
| TRAIN | tous | 8 118 080 | 3 912 991 | **48,20 %** | 45,29 % | 7,91 – 96,61 % |
| DEV | tous | 972 598 | 469 189 | **48,24 %** | 46,67 % | 9,24 – 97,80 % |
| VALIDATION | tous | 1 711 886 | 796 629 | **46,54 %** | 43,85 % | 10,78 – 93,07 % |
| TRAIN | origines | 125 651 | 44 596 | 35,49 % | 30,84 % | 3,90 – 100,00 % |
| DEV | origines | 115 175 | 47 068 | 40,87 % | 37,53 % | 0,00 – 100,00 % |
| VALIDATION | origines | 199 789 | 77 002 | 38,54 % | 32,90 % | 7,83 – 93,90 % |

**Près d'une hausse sur deux n'a aucun repas noté sur MetaboNet**, soit un peu moins que les 51,18 % de
T1D-UOM mais du même ordre. La qualité des journaux est donc bien médiocre, ce qui **fonde** l'hypothèse
du test 1 — sans la confirmer, comme la suite le montre.

---

## 3. Test 1 — les repas déclarés

### Une correction à la formulation, qui change la lecture

Le mandat demande de stratifier sur les glucides saisis dans `[t ; t + h]`, c'est-à-dire dans le **futur**
de l'origine. **Or le prior ne voit aucun événement futur.** `c_series.variables` (étape 5) ne lui passe
que `u = bk[k-1]/5`, le basal du pas précédant l'origine, et `v5.quadrature_components(state, basal, kin)`
le tient **constant** sur les 24 pas ; les seuls repas qui entrent dans le prior sont ceux déjà en
absorption à l'origine, portés par l'état de cascade `z` (compartiments Q1, Q2). Un repas pris après
l'origine est invisible de `Pord` comme de `Pcal`.

Le mécanisme invoqué — « `Pord` répond fidèlement à des repas mal déclarés » — **ne peut donc pas opérer
sur les repas futurs**, et il ne peut pas non plus opérer sur un repas passé non déclaré : s'il n'est pas
déclaré, il n'est pas dans `z`, et le prior ne monte pas. Les deux stratifications sont rapportées :
celle du mandat, qui mesure la difficulté de la fenêtre, et celle du passé, qui interroge ce que le prior
voit réellement.

### Stratification du mandat (glucides dans le futur) — gain contre D, en %

| horizon | avec repas DEV | intermédiaire DEV | sans repas DEV | avec repas VAL | sans repas VAL |
|---|---|---|---|---|---|
| 5 | −3,66 | −4,09 | +6,46 | −3,59 | +3,70 |
| 15 | −11,08 | −14,45 | −20,22 | −12,98 | −21,35 |
| **30** | **−14,09** | −18,95 | **−27,89** | **−15,53** | **−27,99** |
| 60 | −11,36 | −15,97 | −26,34 | −11,89 | −25,53 |
| 120 | −6,42 | −7,47 | −15,06 | −6,41 | −14,21 |

### Stratification sur le passé (glucides dans `(t − 120 ; t]`, donc présents dans `z`)

| horizon | repas passé DEV | sans repas passé DEV | repas passé VAL | sans repas passé VAL |
|---|---|---|---|---|
| 15 | −19,23 | −17,58 | −19,28 | −18,19 |
| 30 | −22,68 | −24,53 | −22,56 | −24,03 |
| 60 | −17,29 | −22,63 | −17,37 | −21,10 |
| 120 | −7,54 | −12,82 | −8,45 | −11,86 |

### Témoin

`Pcal`, prior inerte, devait montrer un profil plat par strate : il le montre. Son gain varie de −0,42 à
−4,67 % selon les strates sur DEV, là où celui de `Pord` varie de +6,46 à −27,89 %. La stratification
fonctionne donc comme instrument.

### Lecture

**L'hypothèse est écartée comme mécanisme.** La dégradation ne se concentre pas là où un repas aurait été
oublié : elle est présente dans toutes les strates, et elle est **maximale là où aucun repas n'est en
jeu** — strate sans repas, et strate sans repas passé aux horizons longs. À la lettre, le critère du
mandat (« si la dégradation tombe nettement sur la strate sans repas, l'hypothèse est soutenue ») serait
satisfait ; mais le mécanisme qu'il désigne est impossible, puisque le prior ne voit ni les repas futurs
ni les repas non déclarés. Ce que les deux stratifications disent en réalité, c'est que **le prior nuit
le plus sur les fenêtres calmes** : celles où la MARD de `D` est la plus basse (9,01 à 30 minutes contre
12,72 avec repas) et où la bonne prévision est proche d'une ligne plate.

**Réserve de précision.** Aux horizons de 5 et 10 minutes, l'étendue du gain entre les trois graines
atteint 23,7 et 16,6 points sur la strate sans repas, donc **les gains courts par strate ne sont pas
séparables du bruit entre graines** et ne doivent pas être lus. À partir de 15 minutes, cette étendue
tombe entre 0,1 et 5,6 points, bien en deçà des treize points d'écart entre strates, qui sont donc
exploitables. Trois graines ont suffi ; les douze n'auraient pas changé cette lecture.

---

## 4. Test 2 — la borne de la correction

Le couplage impose `Gp = Gp_prior · exp(1,2 · tanh z)`, soit un facteur dans
**[0,30119 ; 3,32012]**, appliqué pas par pas aux 24 valeurs de `prior[1:]` ; `prior[0]` n'est pas corrigé.

### Trois mesures, et non une

La mesure que le mandat propose, `requis = cible / Gp_prior`, **ignore l'opérateur capteur** : la sortie
n'est pas `Gp` à l'horizon mais `gp @ A + g0 · rho`, une moyenne pondérée de toute la trajectoire. Elle
est rapportée telle que demandée, encadrée par deux mesures exactes :

- **facteur uniforme exact** — la sortie étant affine en un facteur `α` appliqué à tout `prior[1:]`,
  `α*_j = (cible_j − prior[0]·A[0,c] − g0·rho[c]) / (prior[1:] @ A[1:,c])` avec `c = HK_j − 1` ;
- **intervalle atteignable exact**, la mesure décisive — le réseau applique un facteur *différent* par
  pas, donc `α*` hors bornes n'interdit pas d'atteindre la cible. Mais `A ≥ 0` (vérifié par le script,
  minimum 0,000e+00), donc la sortie croît avec chaque `a_i` et l'ensemble atteignable est exactement
  `[sortie(tous a_i = e^−1,2) ; sortie(tous a_i = e^+1,2)]`. La part des cibles hors de cet intervalle ne
  dépend ni de la graine ni du bras : c'est la part où **la vérité était hors d'atteinte du couplage,
  quoi qu'ait fait le réseau**. Le recalcul indépendant la refait par balayage de 41 facteurs et vérifie
  la monotonie au passage.

### 2a — saturation observée (trois graines)

| horizon | `|tanh z|` médian Pcal | q99 Pcal | > 0,9 Pcal | médian **Pord** | q99 Pord | **> 0,9 Pord** |
|---|---|---|---|---|---|---|
| 5 | 0,0196 | 0,3303 | **0,0 %** | 0,0415 | 0,1919 | **0,0 %** |
| 30 | 0,0371 | 0,2714 | **0,0 %** | 0,1034 | 0,3575 | **0,0 %** |
| 60 | 0,0498 | 0,3942 | **0,0 %** | 0,1225 | 0,4515 | **0,0 %** |
| 120 | 0,0406 | 0,5065 | **0,0 %** | 0,0776 | 0,3380 | **0,0 %** |

Sur VALIDATION, une seule valeur dépasse 0,0 % : Pord à 90 minutes, **0,0001 %**.

### 2b — correction requise

| horizon | hors d'atteinte Pcal DEV | **hors d'atteinte Pord DEV** | Pord VAL |
|---|---|---|---|
| 15 | 0,005 % | 0,010 % | 0,004 % |
| 30 | 0,009 % | 0,063 % | 0,027 % |
| 60 | 0,039 % | 0,493 % | 0,344 % |
| 120 | 0,124 % | **0,957 %** | 0,738 % |

### Lecture

**L'hypothèse est écartée.** Le réseau n'utilise qu'environ 3 à 12 % de l'amplitude dont il dispose, la
borne n'est atteinte dans aucun cas sur DEV, et la vérité était atteignable dans **plus de 99 % des
points**, au pire horizon et au pire bras. `Pord` consomme deux à trois fois plus d'amplitude que `Pcal`,
ce qui est cohérent avec un prior plus éloigné des données, mais reste très loin de la saturation.

Le mandat tire lui-même la conséquence : « ce n'est alors pas l'amplitude du prior qui gêne mais **sa
forme** ». C'est ce que la section 6 mesure.

---

## 5. Test 3 — le basal futur des pompes automatiques

### Réserve, avant les chiffres

L'origine d'étude confond le dispositif, l'époque, le protocole et la population ; un écart entre
origines **suggère** sans établir. Pire que ce que le mandat anticipe : sur DEV la modalité
d'administration est **totalement confondue avec l'étude** — Loop, 61 sujets sur 61 en boucle fermée
(AID) ; ReplaceBG, 14 sur 15 en pompe non asservie (SAP). Stratifier par modalité ne distingue donc rien
de plus que stratifier par étude. C'est pourquoi la variable continue compte davantage.

*Source de l'origine d'étude :* `patients.pkl` de l'étape 5, dont l'ordre des lignes **est** l'index
`pat`. `DENSITE_ORIGINES.csv`, que le mandat cite, ne porte pas cet index et ne permet pas l'appariement
sujet par sujet ; `patients.pkl` en est la source.

### Gain de `Pord` contre `D`, par groupe

| horizon | Loop (AID) DEV | ReplaceBG (SAP) DEV | Loop VAL | ReplaceBG VAL |
|---|---|---|---|---|
| 15 | −15,71 | −13,63 | −16,10 | −21,25 |
| 30 | −23,01 | −21,51 | −22,58 | −29,19 |
| 60 | −20,34 | −20,10 | −19,39 | −23,83 |
| 120 | −12,57 | −10,46 | −11,68 | −11,11 |
| **60-90-120** | **−15,74** | **−14,35** | **−14,87** | **−16,05** |

AZT1D n'est pas repris ici : 1 sujet sur DEV et 3 sur VALIDATION, non interprétable.

### Variable continue, moins confondue

Changements de basal par jour, mesurés sur la série (canal 5) : médiane **98,45** chez Loop contre
**5,45** chez ReplaceBG sur DEV (103,15 contre 5,16 sur VALIDATION). La variable sépare donc parfaitement
les groupes — mais elle varie aussi **à l'intérieur** de Loop, de 9,2 à 163,4, ce que l'étude ne fait pas.
Corrélation avec le gain de `Pord` contre `D` :

| partition | horizon | tous les sujets | sujets AID seuls |
|---|---|---|---|
| DEV | 30 | −0,017 | +0,036 (n = 62) |
| DEV | 60-90-120 | −0,022 | +0,025 |
| VALIDATION | 30 | +0,019 | −0,134 (n = 110) |
| VALIDATION | 60-90-120 | −0,042 | −0,114 |

### Lecture

**L'hypothèse est écartée.** L'écart entre groupes est faible et **change de signe entre les deux
partitions** — sur DEV, Loop souffre un peu plus (−15,74 contre −14,35) ; sur VALIDATION, c'est l'inverse
(−14,87 contre −16,05). Et la corrélation avec le nombre de changements de basal est nulle, y compris à
l'intérieur du seul groupe en boucle fermée, où la confusion avec l'étude disparaît : un sujet dont le
basal change 160 fois par jour ne souffre pas plus du prior qu'un sujet du même groupe dont il change
10 fois. L'hypothèse du basal constant est bel et bien fausse chez ces sujets, mais **ce n'est pas par là
que le prior nuit**.

---

## 6. Mesure complémentaire, hors mandat : la forme du prior

Le test 2 écarte l'amplitude *disponible* et renvoie à la forme du prior. Aucun des trois tests ne la
mesure, et cette mesure est bon marché : elle compare le **mouvement du prior nu** — la prévision qu'on
obtiendrait à facteur de correction 1, c'est-à-dire `prior @ A + g0 · rho`, exactement le point de départ
que le réseau reçoit — au **mouvement réel**.

| horizon | rapport Pcal | **rapport Pord** | mauvais sens Pcal | **mauvais sens Pord** | MARD prior nu Pcal | **MARD prior nu Pord** | MARD persistance |
|---|---|---|---|---|---|---|---|
| 5 | 0,59 | 0,75 | 31,5 % | 36,0 % | 2,06 | 2,38 | 2,74 |
| 10 | 0,58 | 1,01 | 31,4 % | 38,9 % | 4,14 | 5,65 | 5,18 |
| 15 | 0,54 | 1,17 | 32,8 % | 40,2 % | 6,22 | 9,20 | 7,42 |
| **30** | 0,52 | **1,45** | 35,6 % | **40,0 %** | 11,60 | **18,16** | 13,01 |
| 60 | 0,55 | 1,42 | 36,0 % | 36,9 % | 18,67 | 26,69 | 21,01 |
| 120 | 0,63 | 1,19 | 34,2 % | 33,3 % | 24,27 | 30,15 | 29,63 |

(DEV ; VALIDATION donne les mêmes valeurs à 0,06 près sur les rapports.)

Trois faits, qui tiennent ensemble :

1. **Le prior de 3C sous-réagit, celui de 6B sur-réagit.** `Pcal` bouge 0,52 à 0,63 fois ce que la réalité
   bouge — c'est son inertie, établie dès 3C. `Pord` bouge **1,19 à 1,45 fois** trop, et son maximum,
   **1,45 à 30 minutes**, tombe exactement sur le pic du dégât relatif (−22,48 % à 30 minutes).
2. **Il bouge souvent dans le mauvais sens.** 40,0 % des origines à 30 minutes, et il bouge de plus du
   double de la réalité dans 40,6 % des cas.
3. **Et surtout : le prior nu de `Pord` est un prédicteur pire que la persistance**, dès 10 minutes
   (5,65 contre 5,18) et jusqu'au bout (26,69 contre 21,01 à 60 minutes), alors que le prior nu de `Pcal`
   **bat la persistance à tous les horizons**. Sur les fenêtres où la réalité ne bouge presque pas —
   26,1 % des origines à 60 minutes — le prior nu de `Pord` se déplace de 1,21 mmol/L en médiane et
   réalise une MARD de **22,80 % contre 3,92 % pour la persistance**, soit un facteur 5,8 ; `Pcal` s'y
   déplace de 0,45 mmol/L pour 9,03 %.

### L'hypothèse que cette étape engendre

En devenant physiologiquement juste, le prior est devenu un **mauvais prédicteur** : il impose un
mouvement environ 1,4 fois trop grand, mal orienté deux fois sur cinq, et inventé là où la réalité est
plate. Le couplage multiplicatif oblige le réseau à partir de cette trajectoire, et la borne de ±1,2 lui
laisserait la place de la corriger (test 2) — mais le terme physique de la perte, sept fois plus grand
pour `Pord` que pour `Pcal` à la première époque, le pénalise précisément lorsqu'il s'en écarte.

**Cette hypothèse n'est pas testée ici.** Elle est formulée à partir de mesures descriptives et devra
être préenregistrée, avec son critère, avant toute dépense de calcul. Elle suggère que ce qui est en
cause n'est ni la physique, ni la contrainte d'ordre, ni les paramètres, mais **le fait que le couplage
traite le prior comme une trajectoire à suivre plutôt que comme une information à pondérer** — ce que la
conclusion de 6C avançait déjà, et que ces chiffres rendent mesurable.

---

## 7. Lequel des trois suspects est soutenu, lequel est écarté

| Suspect | Verdict exploratoire | Ce qui le tranche |
|---|---|---|
| **1. Repas mal déclarés** | **Écarté comme mécanisme** | Le prior ne voit ni les repas futurs ni les repas non déclarés. Le dégât est présent dans toutes les strates et maximal là où aucun repas n'est en jeu (−27,9 % sans repas contre −14,1 % avec, à 30 min). La mauvaise qualité des journaux est réelle (48 % des hausses sans repas noté) mais n'agit pas par ce canal. |
| **2. Borne de la correction** | **Écarté** | 0,0 % des points au-dessus de `|tanh z|` = 0,9, et plus de 99 % des cibles atteignables au pire horizon. Le réseau avait toute la place. |
| **3. Basal futur des AID** | **Écarté** | Écart entre groupes faible et de signe opposé selon la partition ; corrélation nulle avec le nombre de changements de basal, y compris à l'intérieur du groupe en boucle fermée. |
| *(hors mandat)* **Forme du prior** | **Soutenu, non testé** | Le prior nu de `Pord` bouge 1,45 fois trop à 30 min, se trompe de sens 40 % du temps, et fait moins bien que la persistance dès 10 min — alors que celui de `Pcal` la bat partout. |

**Aucun des trois suspects ne reste indéterminé** : les trois sont écartés par des mesures qui vont dans
le même sens sur les deux partitions. Ce qui reste n'était pas dans la liste, et vient de la conséquence
que le mandat tire lui-même du test 2.

---

## 8. Contrôles

**Recalcul indépendant, sujet par sujet**, chaque grandeur refaite par un chemin différent de celui qui
l'a produite, avec la tolérance fixée à la précision d'écriture de chaque colonne :

```
DEV        : 101 lignes comparees | hors tolerance 0 | VERDICT ACCORD
VALIDATION : 101 lignes comparees | hors tolerance 0 | VERDICT ACCORD
```

- les hausses sans repas recomptées par **boucle explicite** sur 12 sujets tirés : écart **exactement 0** ;
- les strates refaites par **test direct fenêtre par fenêtre**, sans somme cumulée, sur 20 000 origines :
  **20 000 concordances sur 20 000**, aux sept horizons ;
- les MARD par strate refaites par **groupby pandas** au lieu de `np.bincount` ;
- la part hors d'atteinte refaite par **balayage de 41 facteurs** sur toutes les origines, la monotonie en
  `α` étant vérifiée par assertion ;
- les gains refaits depuis les npz de 6C par un autre chemin.

**Deux corrections du script de contrôle, signalées.** Le premier passage donnait deux familles de
divergences, toutes deux imputables au contrôle et non aux mesures :

1. la boucle explicite testait `c[j]` au lieu de `c[j+1]` et explorait donc un pas de trop en arrière, ce
   qui trouvait trop de repas et sous-comptait les hausses sans repas de 15 à 123 par sujet ;
2. la part hors d'atteinte était recalculée sur un sous-échantillon de 50 000 origines, dont l'erreur
   d'échantillonnage (≈ 0,04 point à p = 0,9 %) était du même ordre que l'écart à vérifier. Refaite sur
   les 853 279 origines.

Après correction, accord complet. Aucun chiffre des mesures n'a été modifié.

**Intégrité.** Aucune écriture hors de `T1D_V6_ETAPE_6D` ; aucun paquet installé ; Python appelé par
chemin absolu ; aucun identifiant de sujet dans les livrables, qui ne portent que l'indice de l'ordre figé
du découpage et le nom de cohorte ; les 36 réseaux de 6C n'ont été que lus.

---

## Livrables

`QUALITE_JOURNAUX_6D.csv`, `STRATES_REPAS_6D.csv`, `SATURATION_6D.csv`, `ORIGINES_6D.csv`,
`RAPPORT_6D.md`, plus deux fichiers hors mandat : `AMPLITUDE_PRIOR_6D.csv` (section 6) et
`BASAL_SUJETS_6D.csv` (variable continue du test 3). Les journaux de mesure et de recalcul sont sous
`sorties\`. Le code est dans `code\`, chaque chiffre de ce rapport étant produit par un script qui y est
nommé.
