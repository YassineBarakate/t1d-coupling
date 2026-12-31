# ÉTAPE 6C — phase 2 : entraînement avec le prior contraint

**Question de l'étape, et la seule :** un prior physiologiquement correct change-t-il la prévision, et en
particulier la perte aux horizons longs que l'étape 5 a établie ?

**Réponse :** non, et il l'aggrave. La lecture qui s'applique est la quatrième de la section 3 du mandat —
**« Pord < Pcal : la contrainte dégrade ; à rapporter tel quel »** — confirmée sur DEV et sur VALIDATION,
par les deux critères préenregistrés, sans qu'aucun des deux ne soit mesuré de justesse.

---

## 1. Contrôle du mandat avant de commencer

Les 23 chiffres de référence du mandat ont été vérifiés contre les livrables de 6B et de l'étape 5 avant
tout calcul. **Tous sont exacts**, y compris les moins évidents : l'écart-type du contraste apparié par
graine (0,8502 contre 0,85 annoncé), le déplacement visé (2,9354 contre 2,94), l'effet détectable à 80 %
de puissance à 12 graines (0,7551 contre 0,76), les corrélations de κI (−0,830 et −0,837) et la bascule
entre 15 et 30 minutes. C'est le premier mandat de la série dont aucun chiffre n'est faux. Le détail est
dans `verrous\PROTOCOLE_6C.json`, champ `controle_du_mandat`.

**Cinq écarts au mandat, consignés dans le verrou** (champ `ecarts_au_mandat`) :

| # | Mandat | Retenu | Motif |
|---|---|---|---|
| 1 | « 12 graines neuves » | **6 graines neuves** | contredit le tableau du §2, qui donne 6 + 6 + 12 = 24 entraînements neufs ; douze graines neuves en donneraient 36 |
| 2 | « de l'ordre de 11 heures » | **16,96 h mesurées** | 61 067 s chronométrées ; mon estimation d'avant campagne donnait 17,04 h, et l'étape 5 extrapolait 16,8 h |
| 3 | « 110 303 paramètres » | **110 303 (D) / 108 696 (bras à prior)** | la tête physique diffère de la tête directe ; écart 1,46 %, sous les 5 % qu'exigeait 3B |
| 4 | λ de Pord non donné | **0,003**, celui de Pcal | le contraste principal ne doit différer que par le contenu du prior, jamais par la force du couplage |
| 5 | réentraînement avant VALIDATION non précisé | **aucun**, comme à l'étape 5 | `OUVERTURE_VALIDATION_5.json`, champ `reentrainement` : « aucun : les poids ne dependent que de TRAIN » |

Les graines neuves, tirées et scellées avant le premier entraînement, sont **101, 647, 673, 727, 829,
983** (`GRAINES_6C.json`, empreinte `64bdd72a…`).

---

## 2. Régime, code et reproduction

Régime repris de l'étape 5 **sans modification** : contexte 24 h (288 pas), largeur 64, patch 12,
24 jetons, lot 2048, taux 0,003, budget 25 époques, époque choisie sur DEV. Découpage
`DECOUPAGE_3B_LOCK` : **TRAIN 696, DEV 77, VALIDATION 137**, vérifié intact.

`modeles6c.py` n'a pas été réécrit : il est **dérivé** de `modeles5.py` par quatre substitutions
textuelles, chacune vérifiée unique, avec le diff complet consigné dans `sorties\DERIVATION_MODELES.json`
— 15 lignes retirées, 13 ajoutées, dont 10 et 6 de docstring. Les cinq lignes fonctionnelles sont le
module commun, λ de Pord, le bras Pord, la source du prior passée en argument, et la garde de VALIDATION.

**Contrôle de reproduction, avant la campagne.** Une époque de Pcal à la graine 149 réentraînée sous
`modeles6c.py` redonne exactement l'époque 1 de l'étape 5 (`sorties\CONTROLE_PORD.json`) :

```
reproduction Pcal/149 : IDENTIQUE AU BIT
ecarts {'obs': 0.0, 'phys': 0.0, 'DEV': 0.0, 'DEV_long': 0.0}
```

**Contrôle de reproduction, après la campagne.** Les douze réseaux D et Pcal repris de l'étape 5 ont été
réévalués ici sur DEV complet et comparés sujet par sujet à leurs mesures de l'étape 5
(`sorties\EVALUATION_DEV_6C.json`) :

```
controle croise D : 6 reseaux de l etape 5, ecart max 0.000e+00
controle croise Pcal : 6 reseaux de l etape 5, ecart max 0.000e+00
persistance : MARD 60-90-120 25.8276 | ecart a l etape 5 0.000e+00
```

Les MARD par sujet sont identiques au bit. Le régime n'a pas bougé et la comparaison avec l'étape 5 tient.

---

## 3. Résultats sur DEV (853 279 origines, 77 sujets, 12 graines)

MARD moyenne sur les douze graines, en % :

| horizon | D | Pcal | **Pord** | persistance |
|---|---|---|---|---|
| 5 | 2,0322 | 1,8049 | 1,9174 | 2,7700 |
| 10 | 3,8566 | 3,6458 | 4,1274 | 5,2193 |
| 15 | 5,6854 | 5,5436 | 6,5441 | 7,4612 |
| 30 | 10,3903 | 10,5353 | 12,7260 | 13,0687 |
| 60 | 16,9913 | 17,3597 | 20,3984 | 21,1231 |
| 90 | 20,8641 | 21,3259 | 23,9999 | 26,3351 |
| 120 | 23,1338 | 23,6911 | 25,8996 | 30,0246 |
| **60-90-120** | **20,3297** | **20,7923** | **23,4327** | **25,8276** |

MAE 60-90-120 : 1,6816 / 1,7188 / 1,9872 / 1,9695 mmol/L. RMSE : 2,3174 / 2,3527 / 2,6746 / 2,6387.
Biais : −0,7573 / −0,7717 / **−1,0314** / +0,0073. MARD sous 3,9 mmol/L : 69,71 / 71,76 / 74,65 / 84,21.
Au-dessus de 10 : 26,43 / 27,60 / **32,53** / 23,72. (`RESULTATS_6C.csv`)

Pord dégrade toutes les mesures d'erreur à la fois, et son biais négatif est le plus marqué des trois
bras : il sous-estime la glycémie davantage, ce qui est cohérent avec un prior dont la réponse
insulinique a été rendue plus forte.

---

## 4. Critère 1 — plancher de placebo apparié, verdict officiel

**Le plancher a été calculé et écrit avant que le moindre contraste entre bras ne soit lu**, par un
script distinct (`t_placebo6c.py`), qui s'arrête avant tout contraste ; `u_contrastes6c.py` refuse de
tourner tant que `sorties\PLANCHER_6C.json` n'existe pas. Les **462 coupes** C(12,6)/2 déclarées dans
`CONTRASTES_PREVUS_6C.json` avant le premier entraînement ont toutes été parcourues, par bras et par
partition.

| partition | témoin | D | Pcal | Pord | comparaisons par bras |
|---|---|---|---|---|---|
| DEV | apparié 6c6 | **1,02736** | 0,67230 | 0,60500 | 462 |
| DEV | paires | 2,74822 | 1,68306 | 1,30155 | 66 |
| VALIDATION | apparié 6c6 | **1,15843** | 0,74203 | 0,70060 | 462 |
| VALIDATION | paires | 2,60557 | 1,61710 | 1,44738 | 66 |

Contrastes sur la fenêtre 60-90-120, bootstrap apparié par sujet, 5 000 tirages, règles de lecture de 3B
au seuil de 1 % :

| partition | contraste | gain % | IC 95 % | sujets améliorés | plancher | lecture |
|---|---|---|---|---|---|---|
| DEV | **Pord contre Pcal** (principal) | **−12,699** | −15,861 ; −9,980 | 7,79 % | 0,672 | **PERTE** |
| DEV | **Pord contre D** (secondaire) | **−15,263** | −18,812 ; −12,255 | 1,30 % | 1,027 | **PERTE** |
| DEV | Pcal contre D (reprise) | −2,275 | −3,226 ; −1,427 | 25,97 % | 1,027 | PERTE |
| DEV | Pord contre persistance | +9,273 | 6,005 ; 12,131 | 79,22 % | 1,027 | BÉNÉFICE |
| DEV | Pcal contre persistance | +19,496 | 18,299 ; 20,570 | 98,70 % | 1,027 | BÉNÉFICE |
| DEV | D contre persistance | +21,287 | 20,198 ; 22,213 | 98,70 % | 1,027 | BÉNÉFICE |
| VALIDATION | **Pord contre Pcal** | **−11,948** | −14,371 ; −9,825 | 8,76 % | 0,742 | **PERTE** |
| VALIDATION | **Pord contre D** | **−14,968** | −17,547 ; −12,744 | 3,65 % | 1,158 | **PERTE** |
| VALIDATION | Pcal contre D | −2,698 | −4,073 ; −1,650 | 29,93 % | 1,158 | PERTE |
| VALIDATION | Pord contre persistance | +10,531 | 8,095 ; 12,704 | 81,75 % | 1,158 | BÉNÉFICE |
| VALIDATION | Pcal contre persistance | +20,080 | 18,810 ; 21,136 | 98,54 % | 1,158 | BÉNÉFICE |
| VALIDATION | D contre persistance | +22,180 | 21,188 ; 22,979 | 99,27 % | 1,158 | BÉNÉFICE |

### Une divergence de formulation sur le seuil, à déclarer

Le mandat §4 écrit « effet comparé à la **moitié du plancher** », et le préenregistrement a repris cette
formulation littéralement : *mesurable si |effet| > plancher / 2*. L'étape 5 appliquait l'inverse :
*NON MESURABLE si plancher > |effet| / 2*, soit mesurable si |effet| ≥ 2 × plancher — **quatre fois plus
exigeant**, et c'est ce second seuil que le mandat qualifie de conservateur. Les deux sont rapportés dans
`CONTRASTES_6C.csv` (colonnes `mesurable` / `lecture` et `mesurable_etape5` / `lecture_etape5`).

**Ils concordent** sur les deux contrastes et les deux partitions (`JUGEMENT_6C.json`, champ
`deux_seuils.concordent = true`) : l'effet vaut 11,9 à 15,3 points pour un plancher de 0,61 à 1,16, donc
entre 10 et 25 fois le plancher. La divergence de formulation ne change rien ici ; elle changerait tout
pour un effet de l'ordre du point, et doit donc être tranchée avant la prochaine étape qui en mesurerait un.

---

## 5. Critère 2 — test t apparié par graine

Pour chaque graine, gain = (MARD_référence − MARD_bras) / MARD_référence, puis test t sur les douze gains,
IC 95 %, correction de Holm sur les sept horizons, comptes de signes.

| partition | contraste | gain moyen % | écart-type | IC 95 % | t | graines négatives |
|---|---|---|---|---|---|---|
| DEV | Pord contre Pcal | −12,702 | 0,805 | −13,213 ; −12,191 | −54,66 | **12 / 12** |
| DEV | Pord contre D | −15,268 | 0,959 | −15,878 ; −14,659 | −55,18 | **12 / 12** |
| DEV | Pcal contre D | −2,282 | 1,147 | −3,011 ; −1,553 | −6,89 | 11 / 12 |
| VALIDATION | Pord contre Pcal | −11,950 | 0,735 | −12,417 ; −11,483 | −56,33 | **12 / 12** |
| VALIDATION | Pord contre D | −14,975 | 1,064 | −15,651 ; −14,299 | −48,75 | **12 / 12** |
| VALIDATION | Pcal contre D | −2,706 | 1,116 | −3,415 ; −1,996 | −8,40 | 12 / 12 |

**Les deux critères ne divergent pas** : même signe, même ordre de grandeur, même lecture. Il n'y a donc
rien à arbitrer entre « un maximum d'ordre sur 462 coupes » et « une erreur type sur 12 graines », et
aucune tentation de préférer le plus favorable. Le gain par graine est remarquablement stable — l'étendue
de Pord contre Pcal ne dépasse pas 2,5 points sur douze initialisations.

---

## 6. Profil par horizon : où la dégradation se situe

Gain relatif en %, moyenne des douze graines (`PROFIL_HORIZON_6C.csv`) :

| horizon | Pcal/D DEV | Pcal/D VAL | **Pord/D DEV** | **Pord/D VAL** | Pord/Pcal DEV | Pord/Pcal VAL |
|---|---|---|---|---|---|---|
| 5 | +11,185 | +10,154 | +5,653 | +3,871 | −6,230 | −6,993 |
| 10 | +5,465 | +3,970 | −7,022 | −9,492 | −13,210 | −14,019 |
| 15 | +2,493 | +1,516 | −15,104 | −16,708 | −18,046 | −18,505 |
| 30 | −1,396 | −2,174 | **−22,480** | **−23,494** | −20,794 | −20,866 |
| 60 | −2,168 | −2,570 | −20,052 | −20,001 | −17,504 | −16,994 |
| 90 | −2,213 | −2,673 | −15,029 | −14,727 | −12,539 | −11,740 |
| 120 | −2,409 | −2,816 | −11,956 | −11,481 | −9,322 | −8,428 |

Trois lectures :

1. **Pcal reproduit l'étape 5.** Bénéfice court, bascule entre 15 et 30 minutes, perte longue de l'ordre
   de 2,4 %. Le passage de 6 à 12 graines ne déplace rien : le contraste Pcal/D sur 60-90-120 vaut
   −2,275 % ici contre **−2,30351 %** à l'étape 5 sur DEV, soit **0,028 point d'écart**.
2. **Pord bascule bien plus tôt**, entre 5 et 10 minutes, et son maigre bénéfice à 5 minutes (+5,65 %
   contre D) est deux fois moindre que celui de Pcal (+11,19 %).
3. **La pire zone de Pord est 30 minutes**, à −22,5 % contre D sur les deux partitions. Le prior
   physiologiquement juste nuit le plus précisément là où le prior inerte était encore à peu près neutre
   (−1,4 %). La dégradation s'atténue ensuite vers les horizons longs, sans jamais redevenir favorable.

Pord reste meilleur que la persistance (+9,3 % sur DEV, +10,5 % sur VALIDATION), mais il perd les deux
tiers de l'avance que D prenait sur elle (+21,3 % et +22,2 %).

---

## 7. Hypothèse déclarée et analyses 5a / 5b

Ces deux analyses étaient déclarées dans `CONTRASTES_PREVUS_6C.json` avant le premier entraînement, et
devaient être rapportées quel que soit le verdict. Le verdict étant défavorable, l'hypothèse qu'elles
testent prend tout son sens : *si la perte aux horizons longs persiste avec Pord, la réponse insulinique
sous-cliniquée en est la première cause.*

### 5a — corrélation par sujet entre la sensibilité à 1 U et le gain de Pord contre D

L'alignement entre les mesures de 6B et l'index des séries a été vérifié ligne à ligne contre
`theta_SGFIXE.npy` : écart maximal **5,0e-10** sur les quatre paramètres, pour les deux partitions.

| partition | horizon | Pearson | Spearman | p | sujets améliorés |
|---|---|---|---|---|---|
| DEV | 15 | **+0,336** | +0,164 | 0,0028 | 6,49 % |
| DEV | 30 | +0,299 | +0,145 | 0,0083 | 0,00 % |
| DEV | 60-90-120 | **+0,235** | +0,132 | 0,0400 | 1,30 % |
| VALIDATION | 60 | +0,305 | +0,267 | 0,00029 | 0,73 % |
| VALIDATION | 120 | **+0,326** | +0,287 | 0,00010 | 8,03 % |
| VALIDATION | 60-90-120 | **+0,319** | +0,292 | 0,00015 | 3,65 % |

**L'hypothèse tient dans son signe** : la corrélation est positive à tous les horizons et sur les deux
partitions, donc les sujets dont la réponse à 1 U est la plus forte sont bien ceux qui s'en tirent le
mieux. Elle est significative sur VALIDATION (p ≤ 1,5e-4 aux horizons longs) et plus faiblement sur DEV.

**Mais l'hypothèse n'explique pas la perte.** Un Pearson de 0,24 à 0,32 représente 6 à 10 % de la variance
du gain par sujet ; et surtout, le gain reste négatif pour tout le monde : à 30 minutes, **aucun sujet sur
77 ni sur 137** n'est amélioré, quelle que soit sa sensibilité. La sensibilité insulinique module
l'ampleur du dégât, elle n'en est pas la cause.

### 5b — la corrélation de κI a-t-elle faibli ?

Corrélation, sur les sept horizons, entre la part de sensibilité de chaque paramètre (4A, jeu
`population_3B`, lecture seule) et le gain :

| variable | Pcal/D DEV | Pcal/D VAL | Pord/D DEV | Pord/D VAL |
|---|---|---|---|---|
| part de κI | **−0,862** | **−0,842** | **−0,531** | **−0,437** |
| part de τC | +0,933 | +0,916 | +0,674 | +0,589 |
| part de κM | −0,853 | −0,830 | −0,532 | −0,436 |
| part bien déterminée | +0,859 | +0,840 | +0,524 | +0,430 |

Deux constats. D'abord, la mesure de l'étape 5 est **reproduite** : −0,862 et −0,842 ici, contre −0,830 et
−0,837 rapportés au complément 3 de l'étape 5, l'écart venant du passage de 6 à 12 graines. Ensuite, la
réponse à la question posée est **oui, elle a faibli** : de −0,862 à −0,531 sur DEV et de −0,842 à −0,437
sur VALIDATION. Libérer κI de ses bornes a donc bien changé quelque chose à la structure du gain.

**Réserve qui doit accompagner ces chiffres, et qui vaut aussi pour l'étape 5.** Ces corrélations portent
sur sept points, et les parts de sensibilité sont presque colinéaires par construction : la part de τC
décroît monotonement avec l'horizon (19,8 % à 5 min, 2,0 % à 120) tandis que celles de κI et κM croissent
(9,7 → 12,9 % et 3,9 → 5,7 %). Une corrélation avec « la part de κI » n'est donc pas séparable d'une
corrélation avec « ce qui croît avec l'horizon ». Les Spearman le montrent crûment : ils valent
exactement ±1,0 pour Pcal/D et exactement ∓0,3929 pour les quatre paramètres de Pord/D, c'est-à-dire que
le rang du gain ne distingue pas les paramètres entre eux. Ces lignes situent la bascule, elles
n'identifient pas un coupable.

---

## 8. Ouverture de VALIDATION

`VERROU_6C.json` a été écrit **avant** l'ouverture, empreinte
`f6889ce8e6ba8ea868aca5b2f73ded6cd23603b9c2e3a018df191f2a02eb79e5`, et fige sans exception : les **36
réseaux** (empreintes comparées à celle inscrite dans chaque `fini.json`), les **27 fichiers de résultats
sur DEV**, et les **34 scripts** rangés en trois classes — 23 verrouillés avant le premier entraînement,
2 consignés dans `CODE_HORS_VERROU_6C.json`, 9 postérieurs à l'entraînement et à l'évaluation sur DEV,
donc incapables par construction d'avoir influencé les poids. `verrou()` refuse une seconde écriture :
l'ouverture est unique. Tant que ce fichier n'existait pas, `garde_validation_6c` levait une exception à
toute lecture d'un tableau de VALIDATION — la garde est mécanique, pas seulement procédurale.

**Aucun réentraînement**, comme à l'étape 5 : `entrainer()` ne calcule de gradient que sur TRAIN, DEV
n'intervenant qu'au choix de l'époque.

**Complétion après le gel, consignée.** Les livrables qui portent les deux partitions — placebo,
contrastes, profil — ont reçu leurs lignes VALIDATION après l'ouverture, ce qui change leur empreinte.
L'état figé de DEV est conservé sous `sorties\gel_DEV\` et `AJOUTS_APRES_GEL_6C.json` compare les deux
versions cellule par cellule :

```
PLACEBO_APPARIE_6C.csv : 1584 lignes DEV figées, 1584 courantes, identiques — 1584 ajoutées
CONTRASTES_6C.csv      :   48 lignes DEV figées,   48 courantes, identiques —   48 ajoutées
PROFIL_HORIZON_6C.csv  :   21 lignes DEV figées,   21 courantes, identiques —   21 ajoutées
sorties/PLANCHER_6C.json : 6 clefs DEV identiques
sorties/JUGEMENT_DEV_6C.json : a577735a… = a577735a… (identique au bit)
verdict : CONFORME | figés intacts : 23 sur 27
```

Aucun chiffre de DEV n'a été réécrit après l'ouverture de VALIDATION.

**VALIDATION a déjà été ouverte en 3B, en 3C et à l'étape 5, et mesurée sans verdict en 6B. Ce n'est pas
un test indépendant.** Une confirmation réellement indépendante exigera `test.parquet`, qui reste scellé,
de même que PEDAP, OhioT1DM et T1D-UOM. Les chiffres de VALIDATION valent ici comme reproduction sur une
autre partition de sujets, rien de plus.

### Mesures descriptives sur VALIDATION (137 sujets, 1 498 564 origines)

| horizon | D | Pcal | Pord | persistance |
|---|---|---|---|---|
| 5 | 2,0283 | 1,8223 | 1,9497 | 2,8215 |
| 30 | 10,4943 | 10,7224 | 12,9598 | 13,3387 |
| 60 | 17,2813 | 17,7255 | 20,7377 | 21,6904 |
| 120 | 23,4656 | 24,1264 | 26,1597 | 30,8320 |
| **60-90-120** | **20,6520** | **21,2093** | **23,7433** | **26,5381** |

Seuils descriptifs, **jamais optimisés** : part des sujets sous 7 % de MARD à 30 min — D 3,71 %,
Pcal 3,41 %, Pord 1,03 %, persistance 0,73 % ; sous 12 % à 60 min — D 4,75 %, Pcal 3,83 %, Pord 2,19 %,
persistance 1,46 %.

---

## 9. Contrôles et recalculs

**Recalcul indépendant, sujet par sujet, deux niveaux** (`sorties\RECALCUL_6C_*.json`) :

- *Niveau 1*, les chiffres des tableaux refaits par un autre chemin — groupby pandas au lieu de
  `np.bincount`, gains et test t réécrits sans scipy, plancher des 462 coupes recalculé sans bootstrap.
- *Niveau 2*, l'inférence elle-même refaite sur six réseaux par partition, MARD par sujet reconstruits et
  comparés aux npz qui ont servi aux tableaux.

```
DEV        : 692 lignes comparees | hors tolerance 0 | VERDICT ACCORD
VALIDATION : 692 lignes comparees | hors tolerance 0 | VERDICT ACCORD
niveau 2, ecart max par sujet : 3,14e-08 (DEV) et 4,86e-08 (VALIDATION)
```

**Une erreur de critère, signalée.** Le premier passage appliquait une tolérance uniforme de 1e-6 et
concluait à une « DIVERGENCE » de 4,805e-3. Ce chiffre était exactement la précision d'écriture d'une
colonne arrondie à deux décimales. Le critère juste compare chaque valeur à un demi-ulp de la décimale à
laquelle sa colonne est écrite ; sous ce critère, la pire marge vaut 0,9974 — c'est-à-dire tout juste sous
l'arrondi, comme attendu. C'est le même type d'erreur qu'en 6B : le critère était faux, pas le calcul.
Aucun chiffre n'a été régénéré.

**Le plancher de 0,1 mmol/L du prior ne joue aucun rôle** (`sorties\PLANCHER_PRIOR_6C.json`). J'avais
relevé au contrôle d'avant campagne que le minimum du prior de Pord valait exactement 0,1000000015, et
posé qu'un prior plus réactif pourrait y buter plus souvent. Mesure :

```
TRAIN Pcal :  5 valeurs au plancher sur 22 147 250 (0,000023 %), 5 origines sur 885 890
TRAIN Pord :  5 valeurs au plancher sur 22 147 250 (0,000023 %), 5 origines sur 885 890
DEV   Pcal :  2 valeurs sur 21 331 975        DEV Pord : 2 valeurs sur 21 331 975
```

Identique pour les deux priors, au nombre près. **L'hypothèse est écartée par la mesure.**

**Intégrité** (`sorties\INTEGRITE_6C.json`, verdict `INTEGRITE COMPLETE`) : les 5 verrous de 6C intacts ;
les 5 verrous lus en amont intacts (`DECOUPAGE_3B_LOCK`, `TAUX_LOCK`,
`PARAMETRES_POPULATION_LOCK`, `PROTOCOLE_6B`, `OUVERTURE_VALIDATION_5`) ; `v3_core.py` et `v5_final.py`
identiques aux sources de `T1D_V6_ETAPES_1_2\code2` ; les 36 réseaux identiques au gel ; 23 des 27
résultats DEV inchangés et les 4 autres consignés comme ci-dessus ; **aucun nom de cohorte ni identifiant
de sujet** dans les livrables partagés de la racine ; aucune lecture des jeux scellés dans le code.

**Chaque chiffre clé du rapport relu dans son fichier** (`sorties\CHIFFRES_6C.json`, verdict
`TOUS CONFORMES`) : 41 valeurs — MARD par bras et partition, gains, intervalles, planchers, profil,
corrélations 5a et 5b, contrôles croisés — comparées à la source qui les produit, chacune à la précision
de sa colonne. La vérification ne dépend donc pas de la lecture du rapport.

**Trois corrections de script, signalées.**

1. Le témoin par paires de `t_placebo6c.py` était d'abord écrit comme une coupe en deux groupes de un,
   ce qui ne produisait aucune comparaison pour douze graines (`0 paires` dans la sortie). Corrigé en
   toutes les paires, C(12,2) = 66. Le **plancher apparié, qui porte le verdict officiel, est inchangé au
   chiffre près** : 1,02736 / 0,67230 / 0,60500 avant comme après, vérifié par comparaison des deux
   fichiers, conservés tous deux sous `sorties\`.
2. `zz_integrite6c.py` signalait comme « modifiés » les quatre livrables complétés avec VALIDATION.
   Corrigé pour reconnaître une complétion consignée dans `AJOUTS_APRES_GEL_6C.json` et prouvée ligne à
   ligne ; un fichier changé sans cette preuve reste signalé `MODIFIE HORS CONSIGNATION`.
3. `zx_chiffres6c.py` comparait la corrélation 5a de la fenêtre 60-90-120 à la valeur de l'horizon 60
   seul (0,2504 au lieu de 0,2346). C'était la requête du contrôle qui visait la mauvaise grandeur, non le
   chiffre du rapport ; les deux valeurs sont maintenant vérifiées séparément.

---

## 10. Conclusion : laquelle des quatre lectures s'applique

**La quatrième : « Pord < Pcal — la contrainte dégrade ; à rapporter tel quel ».**

Le contraste principal, Pord contre Pcal sur la fenêtre 60-90-120, vaut **−12,699 %** sur DEV et
**−11,948 %** sur VALIDATION, soit une PERTE au sens des règles de 3B par les deux seuils du critère 1 et
par le test t du critère 2, avec **zéro graine favorable sur douze** à chaque fois. Le contraste
secondaire, Pord contre D, vaut **−15,263 %** et **−14,968 %** : la physique sous contrainte ne cesse pas
de nuire, elle nuit sept fois plus que la physique inerte, dont la perte était de 2,3 à 2,7 %.

Ce que cela établit, et c'est la portée de l'étape : **la plausibilité physiologique du prior et son
utilité prédictive ne sont pas seulement dissociées, elles sont ici opposées.** 6B avait produit le
premier prior du projet qui soit physiologiquement correct — 100 % des sujets respectant l'ordre, 100 % de
sensibilité dans l'intervalle clinique, réponse à 50 g de +3,93 contre une référence UOM de 3,41. C'est
précisément ce prior-là qui dégrade le plus la prévision. Le prior inerte de 3C, dont la réponse à 50 g
valait +0,95 et dont 22,8 % des sujets seulement avaient une sensibilité plausible, fait nettement mieux.

Une explication cohérente avec les mesures, et qui reste à établir : le prior de 6B s'ajuste cinq à six
fois moins bien aux glycémies observées que celui de 3C (facteur 5,74 sur le coût de données, mesuré en
6B), parce que la contrainte d'ordre l'a éloigné des données pour le rapprocher de la physiologie. Le
terme physique vaut 2,04 contre 0,27 pour Pcal à la première époque, soit 7,7 fois plus. Le réseau est
donc tiré vers une trajectoire plus juste physiologiquement et plus fausse empiriquement, et c'est
l'empirique qui est noté. Le défaut n'est pas dans la physique ni dans la contrainte : il est dans le fait
que le couplage traite le prior comme une cible à suivre et non comme une information à pondérer. C'est
cette piste, et non un réglage de la marge ou du poids, que la suite devrait examiner.

**Rien n'est décidé ici au-delà de ce constat.** Le mandat 6C s'arrête aux livrables ; aucune phase
suivante n'est engagée.

---

## Livrables

`GRAINES_6C.json`, `CONTRASTES_PREVUS_6C.json`, `verrous\PROTOCOLE_6C.json`, `verrous\VERROU_6C.json`,
`RESULTATS_6C.csv`, `VALIDATION_6C.csv`, `CONTRASTES_6C.csv`, `PLACEBO_APPARIE_6C.csv`,
`PROFIL_HORIZON_6C.csv`, `LIEN_INSULINE_6C.csv`, `AJOUTS_APRES_GEL_6C.json`, `JUGEMENT_6C.json`,
`RAPPORT_ETAPE_6C.md`, `DECISION_6C.md`, et sous `sorties\` les journaux de contrôle, de recalcul et
d'intégrité. Le code est dans `code\`, chaque chiffre du rapport étant produit par un script nommé dans
ce document.
