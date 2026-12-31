# ÉTAPE 7 — COUPLAGE INFORMATIF CONTRE COUPLAGE CONTRAINT

**Question, et la seule.** Le couplage contraint oblige le réseau à partir de la trajectoire physique à
tous les horizons, y compris là où elle ne l'aide plus. Un couplage où la physique n'est qu'une entrée
parmi d'autres permettrait au réseau de la pondérer, jusqu'à l'ignorer. **Cela suffit-il à supprimer la
perte longue en gardant le gain court ?**

**Réponse en une ligne : la perte longue est supprimée, et le gain court ne l'est pas.**

L'asymétrie qui justifiait l'expérience, écrite avant de la lancer : *le couplage contraint peut faire
moins bien que le réseau seul ; le couplage informatif ne le peut pas structurellement, puisqu'un poids
nul le ramène exactement au réseau seul.* Cette propriété structurelle se réalise en pratique — c'est
le résultat de l'étape. Ce qui ne se réalise pas, c'est le transfert du gain court.

---

## 1. Ce qui a été fait, et ce qui n'a pas bougé

Régime de l'étape 5, **inchangé** : contexte 24 h (288 pas), largeur 64, patch 12, 24 jetons, lot 2 048,
taux 0,003, perte de Huber, 25 époques. Découpage `DECOUPAGE_3B_LOCK` : **TRAIN 696, DEV 77,
VALIDATION 137**. Époque choisie sur DEV.

| Bras | Prior | λ | Tête | Réseaux | Entraînements |
|---|---|---|---|---|---|
| `D` | — (ignoré) | 0 | h = 168, 7 sorties | 12 de 6C, repris | 0 |
| `Pcal` | 3C | 0,003 | h = 128, 24 sorties, produit appliqué au prior | 12 de 6C, repris | 0 |
| **`Pin`** | **3C** | **0** | **h = 168, 7 sorties — celle de `D` à l'identique** | **12, neufs** | **12** |

`Pin` a coûté **31 526 s, soit 8,76 h** pour 12 réseaux (`sorties\CAMPAGNE_7.json`), contre 8,32 h
estimées depuis la médiane de `D` en 6C ; l'écart vient des 25 colonnes de contexte supplémentaires.
Époques retenues sur DEV : 4, 6, 9, 3, 2, 5, 3, 4, 2, 8, 4, 3.

### 1.1 Le couplage informatif, tel qu'il est implémenté

La sortie du réseau **est** la prévision : plus de facteur `z`, plus de produit `prior · exp(1,2·tanh z)`.
Le prior entre comme **25 colonnes du contexte scalaire** : les 24 mouvements du prior nu dans l'espace
capteur, `(prior @ A + g0·rho)_j − g0` pour j = 1…24, plus `gp0 − g0`. Les six états de cascade
entraient déjà, pour les trois bras, depuis 3B (`c_series.variables` ligne 137, `c += list((Z / SS).T)`),
donc seul `gp0` manquait aux huit états à l'origine — accord du mandant du 2026-12-26.
**Le terme physique de la perte est mis à zéro** (λ = 0), et c'est vérifié dans les journaux, pas
supposé : sur les 12 réseaux de `Pin`, `300 epoques, max |phys| = 0.0`.

Avec des poids nuls sur ces 25 colonnes, `Pin` **est** `D` au bit près. C'est la propriété structurelle
que l'étape teste.

Normalisation des 25 colonnes : `sorties\NORMES_PIN.json`, recette de 3B, apprise sur **TRAIN seulement**
(885 890 origines, 691 sujets), écrite **avant** tout entraînement, empreinte `495e07d1af375f55`,
inscrite au protocole.

### 1.2 Contrôle de capacité (§2.4), verrouillé avant d'entraîner

| Bras | Contexte | Paramètres | Écart à `D` |
|---|---|---|---|
| `D` | 23 | 110 303 | — |
| `Pcal` | 23 | 108 696 | −1,457 % |
| **`Pin`** | **48** | **114 503** | **+3,808 %** |

Plafond de 5 % : 115 818. `Pin` tient, aucune largeur ajustée. L'encodeur est identique au bit pour les
trois bras (94 336 paramètres) ; l'écart de `Pin` vient entièrement des 25 colonnes de la première
couche de la tête, soit 25 × 168 = 4 200 paramètres (`verrous\CAPACITE_7.json`).

### 1.3 Reproduction au bit avant la campagne (§6)

Une époque de `D|149` et une de `Pcal|149` rejouées sous `modeles7.py`, comparées à leur `fini.json`
de 6C — le premier exerce la tête et la sortie que `Pin` reprend, le second le chemin du prior et le
terme physique :

| | obs | phys | 7 MARD de DEV | DEV_long |
|---|---|---|---|---|
| `D` graine 149 | 0,000e+00 | 0,000e+00 | 0,000e+00 | 0,000e+00 |
| `Pcal` graine 149 | 0,000e+00 | 0,000e+00 | 0,000e+00 | 0,000e+00 |

**RÉGIME INCHANGÉ** (`sorties\REPRISE_6C_SOUS_7.json`). Le contrôle conditionnait l'autorisation
d'entraîner ; il a été passé avant la campagne.

### 1.4 Contrôles croisés à l'évaluation

DEV complet : 77 sujets, 853 279 origines. Les 24 réseaux de `D` et `Pcal` sont vérifiés au bit contre
`VERROU_6C.json` au démarrage de la campagne et de l'évaluation. Leur MARD **par sujet**, recalculé ici,
est comparé à celui de 6C, sujet par sujet (`sorties\EVALUATION_DEV_7.json`) :

| Contrôle | Écart max |
|---|---|
| `D`, 12 réseaux, MARD par sujet contre 6C | **0,000e+00** |
| `Pcal`, 12 réseaux, MARD par sujet contre 6C | **0,000e+00** |
| persistance contre l'étape 5 | **0,000e+00** |
| persistance contre 6C | **0,000e+00** |
| coïncidence des deux jeux DEV (y, g0, pat, prior) | **0,000e+00** |

Le jeu DEV est construit deux fois, non par source de prior — les trois bras emploient le même `theta`
de 3C — mais par **largeur de contexte** : 23 colonnes pour `D` et `Pcal`, 48 pour `Pin`. Les deux
constructions coïncident exactement sur tout ce qui n'est pas le contexte, et la différence vaut
exactement 25 colonnes.

---

## 2. Les deux critères, dans l'ordre déclaré

### 2.1 Plancher de placebo apparié, lu AVANT tout contraste entre bras

462 coupes de douze graines en deux groupes de six, par bras, moyennées par sujet. Nombre déclaré dans
`CONTRASTES_PREVUS_7.json` avant le premier entraînement ; 462 calculées. `i_contrastes7.py` refuse de
tourner tant que `sorties\PLANCHER_7.json` n'existe pas, et l'ordre des fichiers l'atteste.

**Une différence avec 6C, déclarée avant toute lecture.** 6C ne calculait le plancher que sur la fenêtre
60-90-120 et l'appliquait tel quel aux sept horizons. L'étape 7 a un contraste principal **à 5 minutes**,
où un plancher mesuré sur la fenêtre longue n'a pas de sens. Le plancher est donc calculé **pour chacune
des huit fenêtres**, et les deux colonnes figurent au CSV.

Plancher retenu (le pire des trois bras), en points de % de gain relatif :

| Fenêtre | 5 | 10 | 15 | 30 | 60 | 90 | 120 | 60-90-120 |
|---|---|---|---|---|---|---|---|---|
| DEV | **11,35** | 6,21 | 4,12 | 2,44 | 1,75 | 1,53 | 1,15 | **1,03** |
| VALIDATION | **10,58** | 5,26 | 3,80 | 2,26 | 1,57 | 1,27 | 1,40 | **1,16** |

**Ce tableau est le résultat le plus contraignant de l'étape.** À 5 minutes, deux moitiés de la même
population de graines, que rien ne distingue que l'initialisation, s'écartent jusqu'à 11,35 % de gain
relatif. Le seuil préenregistré du contraste 2 vaut 5,6 %. **Le plancher à 5 minutes est donc deux fois
le seuil que le contraste devait franchir.** Cela ne change pas le verdict — le mandat confie la
non-infériorité et la supériorité courte au test t, rang 2 — mais cela qualifie toute lecture à 5 minutes,
y compris celle de 6C.

### 2.2 Test t apparié par graine — c'est lui qui porte les deux verdicts

Pour chaque graine, le gain relatif est calculé sur la moyenne des sujets ; puis un test t sur les douze
gains, IC 95 %, p brut, p corrigé par Holm sur les sept horizons, comptes de signes. Le mandat le dit
explicitement : *« c'est ce test qui porte le verdict de non-infériorité, puisqu'un plancher ne sait pas
établir une absence de différence »*.

---

## 3. Résultats

### 3.1 MARD par sujet, moyenne des 12 graines, en %

**DEV** (77 sujets, 853 279 origines) — `RESULTATS_7.csv`, lignes `graine = moyenne`

| Horizon | `D` | `Pcal` | `Pin` | persistance | gain `Pcal`/`D` | gain `Pin`/`D` |
|---|---|---|---|---|---|---|
| 5 min | 2,032 | 1,805 | 1,929 | 2,770 | +11,19 % | +5,07 % |
| 10 min | 3,857 | 3,646 | 3,681 | 5,219 | +5,47 % | +4,54 % |
| 15 min | 5,685 | 5,544 | 5,527 | 7,461 | +2,49 % | +2,78 % |
| 30 min | 10,390 | 10,535 | 10,280 | 13,069 | −1,40 % | +1,06 % |
| 60 min | 16,991 | 17,360 | 16,928 | 21,123 | −2,17 % | +0,37 % |
| 90 min | 20,864 | 21,326 | 20,709 | 26,335 | −2,21 % | +0,74 % |
| 120 min | 23,134 | 23,691 | 22,962 | 30,025 | −2,41 % | +0,74 % |
| **60-90-120** | **20,330** | **20,792** | **20,200** | **25,828** | **−2,28 %** | **+0,64 %** |

**VALIDATION** (137 sujets, 1 498 564 origines) — `VALIDATION_7.csv`

| Horizon | `D` | `Pcal` | `Pin` | persistance | gain `Pcal`/`D` | gain `Pin`/`D` |
|---|---|---|---|---|---|---|
| 5 min | 2,028 | 1,822 | 1,917 | 2,822 | +10,15 % | +5,46 % |
| 10 min | 3,848 | 3,695 | 3,699 | 5,315 | +3,97 % | +3,88 % |
| 15 min | 5,710 | 5,623 | 5,560 | 7,586 | +1,52 % | +2,62 % |
| 30 min | 10,494 | 10,722 | 10,394 | 13,339 | −2,17 % | +0,96 % |
| 60 min | 17,281 | 17,725 | 17,169 | 21,690 | −2,57 % | +0,65 % |
| 90 min | 21,209 | 21,776 | 21,020 | 27,092 | −2,67 % | +0,89 % |
| 120 min | 23,466 | 24,126 | 23,285 | 30,832 | −2,82 % | +0,77 % |
| **60-90-120** | **20,652** | **21,209** | **20,491** | **26,538** | **−2,70 %** | **+0,78 %** |

**`Pin` ne perd à `D` à aucun des sept horizons, sur aucune des deux partitions.** `Pcal` perd à `D` à
partir de 30 minutes, aux deux partitions. La reprise de `Pcal contre D` redonne exactement les chiffres
de 6C : **−2,27501 %** sur DEV et **−2,69843 %** sur VALIDATION, aux cinq décimales.

### 3.2 Contraste 1 — NON-INFÉRIORITÉ de `Pin` contre `D` sur 60-90-120

Marge déclarée : **1,1375 %**, moitié exacte de la perte de `Pcal contre D` sur DEV à 12 graines
(2,27501 %). Non-infériorité établie si la borne basse de l'IC 95 % des douze gains est strictement
supérieure à −1,1375.

| | gain t | écart-type | IC 95 % | p brut | graines + / − | verdict |
|---|---|---|---|---|---|---|
| DEV | **+0,63391** | 0,919 | **[+0,05007 ; +1,21774]** | 0,0359 | 9 / 3 | **ÉTABLIE** |
| VALIDATION | **+0,77472** | 0,732 | **[+0,30960 ; +1,23985]** | 0,0037 | 10 / 2 | **ÉTABLIE** |

La borne basse est de **1,19 point de marge** au-dessus du seuil sur DEV et de **1,45** sur VALIDATION.
La non-infériorité n'est pas établie de justesse : elle l'est très largement, et elle se reproduit sur
137 autres sujets.

**Deux réserves, à dire avant d'aller plus loin.**

1. Les deux IC 95 % **excluent zéro**, donc le test t ne conclut pas seulement à la non-infériorité mais
   à une **supériorité stricte**. Elle est cependant petite : +0,634 % et +0,775 %. Sur DEV la borne
   basse ne dépasse zéro que de 0,050, et p = 0,0359.
2. **Ce surcroît est plus petit que le plancher de placebo.** Plancher 60-90-120 : 1,03 sur DEV, 1,16 sur
   VALIDATION, contre un effet de 0,64 et 0,78. Au seuil préenregistré (mesurable si |effet| > plancher
   / 2) l'effet est *mesurable* ; au seuil conservateur de l'étape 5 (mesurable si |effet| ≥ 2 ×
   plancher) il est **NON MESURABLE**, aux deux partitions. La non-infériorité, elle, ne dépend pas du
   plancher : c'est une absence de différence, qu'un maximum d'ordre ne sait pas établir.

### 3.3 Contraste 2 — SUPÉRIORITÉ de `Pin` contre `D` à 5 minutes

Succès si le gain est positif, séparable de zéro par le test t, et vaut au moins **5,6 %**.

| | gain t | écart-type | IC 95 % | p brut | p Holm | graines + / − | positif | séparable | ≥ 5,6 % | **verdict** |
|---|---|---|---|---|---|---|---|---|---|---|
| DEV | +4,58548 | **9,106** | [−1,20016 ; +10,37113] | 0,1089 | 0,2466 | 8 / 4 | oui | **non** | **non** | **ÉCHEC** |
| VALIDATION | +4,95379 | **8,712** | [−0,58170 ; +10,48928] | 0,0746 | 0,2237 | 9 / 3 | oui | **non** | **non** | **ÉCHEC** |

Le gain court **n'est pas conservé**. Les trois sous-conditions sont rapportées séparément parce que la
première seule est remplie : le gain est positif, mais ni séparable de zéro, ni au niveau du seuil.

Les douze gains de `Pin contre D` à 5 minutes sur DEV, graine par graine, en % :

```
101 +1,40   149 −3,06   263 −6,02   397 +18,75   541 −4,14   647 +1,76
659 +8,49   673 +6,14   727 −3,15   787 +11,08   829 +22,37   983 +1,41
```

De −6,02 à +22,37. **À 5 minutes, le choix de l'initialisation pèse plus que le couplage.** C'est le
même fait que le plancher de 11,35 % mesure.

### 3.4 Contraste 3 — `Pin` contre `Pcal` sur 60-90-120

| | gain bootstrap | IC 95 % | gain t | IC 95 % | p brut | graines + / − | lecture |
|---|---|---|---|---|---|---|---|
| DEV | +2,84913 % | [+1,846 ; +3,809] | +2,84733 | [+2,433 ; +3,261] | 1,0e-08 | **12 / 0** | **BÉNÉFICE** |
| VALIDATION | +3,38636 % | [+2,495 ; +4,523] | +3,38414 | [+3,004 ; +3,764] | < 1e-08 | **12 / 0** | **BÉNÉFICE** |

**C'est le contraste le plus solide de l'étape** : douze graines sur douze dans le même sens, aux deux
partitions, mesurable même au seuil conservateur de l'étape 5. Aux horizons longs, le couplage informatif
bat nettement le couplage contraint.

À 5 minutes, l'inverse : `Pin contre Pcal` vaut **−6,96 %** sur DEV (11/12 graines, p Holm 0,017) et
**−5,27 %** sur VALIDATION (11/12, p Holm 0,038). `Pin` perd donc bien le gain court **que `Pcal`
possède**, et ce contraste-là est séparable là où `Pin contre D` à 5 minutes ne l'est pas.

### 3.5 Contraste 4 — profil aux sept horizons

Gain de `Pin` contre `D`, en %, test t apparié par graine (`PROFIL_HORIZON_7.csv`) :

| Horizon | DEV gain t | IC 95 % | p Holm | +/− | VALIDATION gain t | IC 95 % | p Holm | +/− |
|---|---|---|---|---|---|---|---|---|
| 5 | +4,585 | [−1,200 ; +10,371] | 0,247 | 8/4 | +4,954 | [−0,582 ; +10,489] | 0,224 | 9/3 |
| 10 | +4,425 | [+1,652 ; +7,197] | **0,034** | 10/2 | +3,811 | [+1,575 ; +6,046] | **0,019** | 11/1 |
| 15 | +2,708 | [+0,574 ; +4,841] | 0,089 | 10/2 | +2,560 | [+0,641 ; +4,480] | 0,054 | 11/1 |
| 30 | +1,034 | [−0,156 ; +2,225] | 0,247 | 9/3 | +0,935 | [−0,198 ; +2,068] | 0,224 | 8/4 |
| 60 | +0,359 | [−0,803 ; +1,522] | 0,510 | 9/3 | +0,637 | [−0,375 ; +1,649] | 0,224 | 8/4 |
| 90 | +0,733 | [+0,027 ; +1,438] | 0,173 | 9/3 | +0,888 | [+0,429 ; +1,347] | **0,009** | 11/1 |
| 120 | +0,736 | [+0,174 ; +1,298] | 0,089 | 11/1 | +0,765 | [+0,246 ; +1,284] | **0,039** | 11/1 |

**Il n'y a plus de bascule.** Le gain de `Pin` sur `D` est positif aux sept horizons, aux deux
partitions ; il décroît de ~4,5 % à 5–10 minutes vers ~0,4–0,9 % à 60–120 minutes, et ne change jamais
de signe. C'est la différence qualitative avec `Pcal`, dont le profil bascule entre 15 et 30 minutes.

Part de sujets améliorés par `Pin` contre `D` : 96,1 à 100 % aux trois horizons courts, 83 à 95 % aux
quatre longs sur DEV ; 93 à 100 % et 79 à 93 % sur VALIDATION.

### 3.6 Quand les deux critères divergent, et pourquoi

Le mandat demande d'expliquer les divergences par ce qui sépare les deux critères, et non en préférant
le plus favorable. Trois divergences, toutes de même nature :

1. **À 5 minutes, bootstrap et test t ne disent pas la même chose.** Le bootstrap donne +5,07 % avec un
   IC serré [+4,00 ; +6,22] sur DEV ; le test t donne +4,59 % avec [−1,20 ; +10,37]. Ce n'est pas une
   contradiction : le bootstrap rééchantillonne **les sujets après avoir moyenné les douze graines**,
   donc il est aveugle à la variabilité entre graines, qui à 5 minutes est énorme (écart-type 9,1 points
   de %). Le test t et le plancher de placebo, eux, la voient tous les deux, et ils s'accordent. **Le
   critère aveugle est le plus favorable ; il n'est pas retenu.**

2. **Sur 60-90-120, le plancher et le test t ne classent pas l'effet pareil.** Le test t établit la
   non-infériorité et même une supériorité stricte ; le plancher, au seuil conservateur, dit NON
   MESURABLE. Les deux ont raison sur ce qu'ils mesurent : le test t compare douze gains appariés par
   graine, le plancher est un **maximum** sur 462 coupes, donc une statistique d'extrême. Un effet de
   0,64 % reproduit par 9 graines sur 12 peut parfaitement être réel et rester sous le pire écart que
   le bruit d'initialisation sait produire.

3. **La lecture bootstrap de `Pin contre D` sur 60-90-120 n'est pas « BÉNÉFICE »** mais ÉQUIVALENCE sur
   DEV et INDÉTERMINÉ sur VALIDATION, parce que les règles de 3B exigent un gain ≥ 1 % pour un bénéfice
   et que 0,64 % et 0,78 % restent sous ce seuil. C'est cohérent avec le point 2.

**Toutes les divergences vont dans le même sens : l'effet long de `Pin` sur `D` est réel mais petit, et
le gain court n'est pas établi.** Aucune lecture ne s'améliore en changeant de critère.

---

## 4. Laquelle des quatre lectures du §3.3 s'applique

La règle de décision a été écrite dans `i_contrastes7.py` **avant** que le moindre contraste ne soit
calculé. Appliquée telle quelle, elle nomme, aux deux partitions :

> **Lecture D — « Supérieur à long terme → non prévu, et le meilleur cas. À rapporter avec prudence et à
> confirmer. »**

parce que la borne basse de l'IC 95 % des douze gains est positive sur 60-90-120 (+0,050 sur DEV,
+0,310 sur VALIDATION).

**Et il faut dire aussitôt ce que la règle ne couvre pas.** Les quatre lectures du mandat ne contiennent
pas la combinaison obtenue : `Pin` est **supérieur à long terme** (lecture D) **et a perdu le gain
court** (c'est la seconde moitié de la lecture B). La lecture D ne parle que de l'horizon long ; la
lecture B suppose la non-infériorité, pas la supériorité. Le résultat est donc, en toutes lettres :

- sur l'horizon long, **la lecture D**, avec les deux réserves du §3.2 — le surcroît de supériorité est
  petit (0,64 % et 0,78 %) et reste sous le plancher de placebo au seuil conservateur ; le mandat
  qualifiait lui-même D de « à rapporter avec prudence et à confirmer », et c'est exactement ce qui est
  rapporté ;
- sur l'horizon court, **la phrase de la lecture B** : *« le couplage supprime la perte mais aussi le
  gain »*. Le gain de `Pin` sur `D` à 5 minutes vaut +4,59 % et +4,95 %, donc il n'est pas nul ; il
  n'est simplement pas établi, ni séparable de zéro, ni au niveau du seuil de 5,6 %. Et `Pin contre
  Pcal` à 5 minutes est négatif et séparable, aux deux partitions : le gain court de `Pcal` n'a pas été
  transféré.

La lecture C est écartée sans ambiguïté : la perte longue du couplage contraint ne se reproduit pas sous
le couplage informatif. **Le couplage était bien la cause de la perte longue.**

---

## 5. Les deux clés de lecture demandées par le mandant

**Première clé — le prior atteint la tête, non l'encodeur.** Le prior entre dans le contexte scalaire,
qui est concaténé à la sortie de l'encodeur juste avant la tête. Le contraste 2 tranche ce point : on
sait que ce même prior porte +11,19 % à 5 minutes sous le couplage contraint (`Pcal contre D`, DEV,
mesurable, 11/12 graines, p Holm 0,0032). `Pin` perd ce gain court. **Ce n'est donc pas le prior qui
serait inutile à 5 minutes, c'est la tête qui ne sait pas l'exploiter sous cette forme.** La raison est
visible dans les chiffres : le couplage contraint *multiplie* la trajectoire physique, qui à 5 minutes
est déjà presque exacte (MARD du prior nu de `Pcal` meilleur que la persistance aux sept horizons, 6D) ;
le couplage informatif doit, lui, *reconstruire* cette trajectoire à partir de 25 nombres normalisés,
en concurrence avec 23 autres colonnes et 288 pas de fenêtre. Il y parvient en moyenne — le gain est
positif aux 14 cases — mais avec une variance entre graines qui noie l'effet.

**Seconde clé — le contraste isole le couplage.** `Pin` utilise la tête de `D` à l'identique (h = 168,
7 sorties, même sortie `g0 · exp(1,2·tanh(...))`), là où `Pcal` a une tête différente (h = 128,
24 sorties, produit appliqué au prior). **Le contraste `Pin contre D` isole donc le couplage**, ce que
le contraste `Pcal contre D` de 6C ne faisait pas : celui-là confondait le couplage, la tête et le terme
physique de la perte.

---

## 6. L'ambiguïté déclarée (§8)

Le couplage informatif diffère du contraint par **deux** choses : la façon dont le prior entre, et
l'absence du terme physique dans la perte (λ = 0 au lieu de 0,003). Les deux sont la définition du
couplage, mais **le résultat ne peut pas être attribué à l'une plutôt qu'à l'autre**. Une étape
ultérieure, `Pin` avec λ = 0,003, séparerait les deux : si la perte longue réapparaissait, elle viendrait
du terme de résidu ; si elle ne réapparaissait pas, de la façon dont le prior entre.

Ce rapport n'attribue donc pas l'effet à la seule entrée.

---

## 7. Écarts entre le mandat et le dépôt

Trois chiffres du mandat ne se retrouvent pas, et tous les trois sont consignés dans
`verrous\PROTOCOLE_7.json` et `sorties\CONTROLE_MANDAT_7.json`. Sur 19 chiffres vérifiés, 16 sont exacts.

| Pièce du mandat | Écrit | Mesuré | Décision |
|---|---|---|---|
| §Objet, perte sur VALIDATION | « 2,9 % » | **−2,69843 %** (bootstrap) / −2,70561 % (test t) | le rapport écrit 2,70 % |
| §3.2, gain court du couplage contraint | « +11,17 % » | **+11,18548 %** (bootstrap) / +10,69603 % (test t) | seuil de 5,6 % conservé, sur accord du mandant |
| §3.1, marge « moitié de 2,275 % » | « 1,15 % » | **1,1375 %** | marge fixée à 1,1375 %, sur arbitrage du mandant |

Le mandant a tranché le 2026-12-26 pour la moitié exacte, en refusant de garder la marge la plus
indulgente après avoir vu l'écart. La marge retenue est donc la plus sévère des deux.

**Un quatrième écart, à l'intérieur du mandat et non contre lui.** Le §3.2 affirme : *« on sait que ce
prior porte +11 % à 5 min »*. C'est vrai au sens du bootstrap et du test t, mais **sous le plancher de
placebo à 5 minutes mesuré ici (10,14 % pour la paire `Pcal`/`D` sur DEV), ce gain de 11,19 % n'est pas
mesurable au seuil conservateur de l'étape 5** (il faudrait ≥ 20,3 %). 6C ne pouvait pas le voir, parce
qu'il appliquait à 5 minutes le plancher de la fenêtre longue (1,03). Ce n'est pas une erreur de 6C — son
protocole était déclaré ainsi — mais c'est une limite à déclarer pour toute lecture à 5 minutes, celle
de l'étape 7 comprise.

---

## 8. Verrous, incident, et intégrité

**Incident, déclaré sans l'atténuer.** Les quatre verrous de l'étape 7 ont d'abord été écrits dans
`T1D_V6_ETAPE_6C\verrous`, **hors du dossier de l'étape** — contraire aux règles d'intégrité. Cause :
`verrou()` et `verifier()` sont définies dans `commun6c` et se referment sur le `V` de ce module ;
redéfinir `V` dans `commun7` ne change rien à ce qu'elles voient. Détecté par `f_campagne7.py`, qui a
refusé de démarrer faute de trouver `GRAINES_7.json`. Les huit fichiers ont été déplacés, les deux
fonctions redéfinies dans `commun7`, et aucun verrou de 6C n'a été touché : `verrou()` refuse d'écraser,
et `PROTOCOLE_6C` (`332b1bae0ae58f25…`) comme `VERROU_6C` (`f6889ce8e6ba8ea8…`) sont vérifiés à leurs
empreintes d'origine. Consigné dans `sorties\INCIDENT_VERROUS_7.json` et
`verrous\CORRECTIONS_APRES_VERROU_7.json`. La correction a modifié `commun7.py` **avant tout
entraînement** ; `modeles7.py`, qui porte le régime, est intact sur les trois contrôles.

**Gel avant VALIDATION.** `VERROU_7.json` (`fd3b34d9a3966e10…`) fige 36 réseaux et 30 fichiers de
résultats sur DEV, plus tout le code en quatre classes : 6 verrouillés, 1 corrigé (`commun7.py`),
3 consignés, 5 postérieurs. VALIDATION a été ouverte **une seule fois**, après ce gel.

**Après le gel, quatre fichiers ont grandi** parce que VALIDATION s'ajoute dans les mêmes tableaux :
`PLACEBO_APPARIE_7.csv`, `CONTRASTES_7.csv`, `PROFIL_HORIZON_7.csv` et `sorties\PLANCHER_7.json`. Leurs
lignes DEV ont été comparées colonne par colonne à la copie prise juste avant le gel, et aux 24 planchers
DEV recopiés dans `JUGEMENT_DEV_7.json`, lui-même figé :

```
PLACEBO_APPARIE_7.csv      DEV INCHANGE (12672 lignes) | total 25344 lignes
CONTRASTES_7.csv           DEV INCHANGE (48 lignes)    | total 96 lignes
PROFIL_HORIZON_7.csv       DEV INCHANGE (21 lignes)    | total 42 lignes
sorties/PLANCHER_7.json    DEV INCHANGE (24 planchers verifies)
lignes DEV inchangees dans les trois tableaux : True
fichiers changes depuis le gel  : 4
fichiers disparus               : []
```

(`sorties\AJOUTS_APRES_GEL_7.json`)

**Statut de VALIDATION.** VALIDATION a déjà été ouverte en 3B, en 3C, à l'étape 5 et en 6C, et lue sans
verdict en 6B, 6D et 6E. **Ce n'est pas un test indépendant** : c'est une reproduction sur d'autres
sujets. Une confirmation propre exigera `test.parquet`, qui **reste scellé**, comme PEDAP, OhioT1DM et
T1D-UOM.

**Recalcul indépendant** (`sorties\RECALCUL_7.json`) : MARD par sujet recalculé depuis les prédictions
brutes par une boucle explicite **sans `bincount`** pour six réseaux (deux par bras, tirés à la graine
20261226), puis chaque ligne des 96 contrastes, les 48 lignes `moyenne` des deux tableaux de résultats,
et 30 coupes de placebo. Tolérance fixée à la décimale d'écriture, comparaison portée sur la valeur
brute.

```
1194 controles, 0 hors tolerance, pire marge 0.9965 -> ACCORD
  DEV : non-inferiorite ETABLIE (borne basse +0.05007, marge -1.1375) | gain court +4.58548 -> ECHEC
  VALIDATION : non-inferiorite ETABLIE (borne basse +0.30960, marge -1.1375) | gain court +4.95379 -> ECHEC
```

**Une divergence a été trouvée, poursuivie jusqu'à sa cause, et elle n'en était pas une.** Le MARD par
sujet recalculé en float64 s'écartait du fichier de 1,3 à 2,6 × 10⁻⁸. Cause : `metriques`, la fonction
gelée de l'étape 5, forme `e = (pr - y).astype(float)` — la **soustraction est faite en float32**, pr et
y arrivant ainsi du GPU, et la conversion vient après. En reprenant cette conversion-là, et elle seule,
l'écart tombe à zéro exactement, pour les six réseaux :

```
(a) D      397 : ecart max sujet par sujet, float64 1.264e-08 | avec la conversion de metriques 0.000e+00
(a) D      541 : ecart max sujet par sujet, float64 1.851e-08 | avec la conversion de metriques 0.000e+00
(a) Pcal   659 : ecart max sujet par sujet, float64 2.344e-08 | avec la conversion de metriques 0.000e+00
(a) Pcal   829 : ecart max sujet par sujet, float64 2.557e-08 | avec la conversion de metriques 0.000e+00
(a) Pin    263 : ecart max sujet par sujet, float64 1.424e-08 | avec la conversion de metriques 0.000e+00
(a) Pin    727 : ecart max sujet par sujet, float64 2.344e-08 | avec la conversion de metriques 0.000e+00
```

Les deux variantes sont gardées dans `z_recalcul7.py`, la première tolérée à 1e-6 et la seconde exigée
nulle à 1e-12, parce que c'est leur comparaison qui établit la cause. Un premier passage, qui accumulait
aussi les moyennes en float32, donnait 1,269e-04 sur `D|397` : ce n'était que la précision de ma boucle.

**Chiffres du rapport.** `sorties\CHIFFRES_RAPPORT_7.json` : **284 chiffres du rapport vérifiés, 0 non
conformes**, chacun relu dans son CSV ou son JSON, avec la tolérance de la décimale d'écriture du rapport
et non de celle du fichier.

**Intégrité** (`sorties\INTEGRITE_7.json`) : verdict **COMPLÈTE**.

```
1. v3_core.py     chargee depuis 6C\code, identique a ETAPES_1_2 : True (e11f686f0221e0bc)
1. v5_final.py    chargee depuis 6C\code, identique a ETAPES_1_2 : True (966b9a4411dbb3bb)
2. reseaux intacts a VERROU_7 : 36 / 36 | egalement a VERROU_6C : 24 / 24 attendus
2. verrous de 6C : 8 fichiers, coherents 5 / 5 ; aucun verrou de l etape 7 ne s y trouve : True
3. verrous de l etape 7 : 6 / 6 coherents
4. modeles7.py : egal_a_la_derivation True, egal_au_protocole True, egal_au_code_sha256 True
5. les cinq livrables partages : propre True (aucune colonne ni valeur d identifiant, aucun nom de cohorte)
6. fichiers modifies hors du dossier de l etape 7 depuis le 26/12 13h00 : 0
```

Deux points de ce bloc méritent un mot, parce qu'ils ont d'abord été signalés comme des défauts et n'en
sont pas. L'étape 7 **n'a pas sa propre copie** de `v3_core.py` et `v5_final.py` : `modeles7` importe v5
par `commun6c`, qui est sur le `PYTHONPATH`, donc les sources effectivement chargées sont celles de
`6C\code` — et ce sont elles qui sont comparées à l'original. Et deux `.sha256` des verrous de 6C n'ont
pas de `.json` à côté d'eux, parce que `GRAINES_6C.json` et `CONTRASTES_PREVUS_6C.json` sont à la racine
de 6C : c'est la disposition de 6C, et les deux empreintes sont vérifiées contre ces fichiers-là.

Les quatre jeux scellés apparaissent dans le code de l'étape, mais **uniquement en commentaire** : aucun
`Path` n'y mène.

---

## 9. Ce que l'étape n'établit pas

- Elle ne dit pas que `Pin` est *meilleur* que `D` de façon utile : le surcroît vaut 0,64 % et 0,78 % de
  MARD relative sur la fenêtre longue, soit 0,13 et 0,16 point de MARD, sous le plancher de placebo au
  seuil conservateur.
- Elle ne dit pas que la physique apporte de l'information aux horizons longs. Elle dit que, **sous ce
  couplage**, elle cesse d'en retirer.
- Elle n'attribue pas l'effet à l'entrée plutôt qu'à λ = 0 (§6).
- Elle ne tire aucune conclusion sur la qualité de prévision clinique, et ne compare à aucun travail
  publié : les seules comparaisons faites ici sont avec la persistance et avec nos propres bras.
