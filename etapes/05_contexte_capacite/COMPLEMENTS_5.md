# COMPLÉMENTS À L'ÉTAPE 5 — placebo apparié, profil par horizon, lien avec 4A, part de sujets améliorés

Quatre compléments demandés après la livraison de `RAPPORT_ETAPE_5.md`, sans réentraînement : tout est
recalculé depuis les métriques par sujet déjà écrites. **Aucune donnée n'est rouverte** et aucun réseau
n'est retouché — les 24 empreintes figées avant l'ouverture de VALIDATION sont intactes.

**Ces compléments sont écrits dans `T1D_V6_ETAPE_5\`**, et non dans `T1D_V6_ETAPE_4B\`, parce que les
compléments 1 et 2 sont des chiffres de l'étape 5, vérifiés contre ses verrous. Le complément 3 croise 4A
et l'étape 5 ; il lit 4A en lecture seule et n'y modifie rien.

**Le complément 2 corrige une affirmation du rapport livré.** Elle est reprise en fin de document, section 4.

Scripts : `code/o_placebo_apparie.py`, `code/p_profil_horizon.py`, `code/q_lien_4a.py`,
`code/r_placebo_sujets.py`.
Sorties : `PLACEBO_APPARIE_5.csv`, `CONTRASTES_APPARIE_5.csv`, `PROFIL_HORIZON_5.csv`,
`LIEN_4A_HORIZON_5.csv`, `PLACEBO_SUJETS_5.csv`, et les quatre JSON correspondants dans `sorties/`.

**La section 5 retire un argument** que le rapport et la décision avançaient : la part de sujets améliorés.

---

## 1. Placebo apparié — le témoin qui correspond au contraste

Le placebo de la phase 2 comparait **deux graines isolées**. Or un contraste Pcal contre D compare deux
**moyennes de six graines**. Le témoin correspondant est donc : couper les six graines en deux groupes de
trois, moyenner chaque groupe par sujet, contraster les deux moyennes. Il y a **10 coupes distinctes**, et
toutes sont parcourues, avec les mêmes 5 000 tirages de bootstrap qu'en phase 2.

**Planchers côte à côte**, en points de pourcentage de gain relatif, sur la fenêtre 60/90/120
(`PLACEBO_APPARIE_5.csv`) :

| Partition | Cellule | Témoin par paires (15) | **Témoin apparié 3 c. 3 (10)** | Médiane appariée |
|---|---|---|---|---|
| DEV | D 60 min / 24 | 4,086 | **1,945** | 1,040 |
| DEV | Pcal 60 min / 24 | 1,244 | **0,762** | 0,315 |
| DEV | D 24 h / 64 | 1,098 | **0,770** | 0,293 |
| DEV | Pcal 24 h / 64 | 0,610 | **0,308** | 0,126 |
| VALIDATION | D 60 min / 24 | 1,806 | **1,127** | 0,389 |
| VALIDATION | Pcal 60 min / 24 | 1,341 | **0,799** | 0,357 |
| VALIDATION | D 24 h / 64 | 1,400 | **0,803** | 0,354 |
| VALIDATION | Pcal 24 h / 64 | 1,237 | **0,586** | 0,257 |

Le plancher apparié vaut **40 à 70 % du plancher par paires**, ce qui est attendu : moyenner trois graines
réduit la dispersion d'environ √3, et le témoin par paires surestimait donc le bruit d'un contraste calculé
sur des moyennes.

**Le verdict préenregistré ne change pas, mais il cesse d'être limite.** Le contraste principal garde sa
lecture **PERTE** ; ce qui change est la marge :

| | Plancher | Moitié de l'effet | Marge |
|---|---|---|---|
| Témoin par paires (préenregistré) | 1,0976 | 1,1518 | **4,7 %** |
| Témoin apparié | 0,7701 | 1,1518 | **33,1 %** |

Le verdict de l'étape 5 reste celui de `sorties/JUGEMENT_5.json`, calculé avec le témoin déclaré avant la
lecture. Le témoin apparié ne le remplace pas : il montre que la conclusion ne tenait pas au choix du témoin.

**Ce que le plancher apparié ne sauve pas.** Relecture de tous les contrastes de la phase 2
(`CONTRASTES_APPARIE_5.csv` ; `CONTRASTES_5.csv`, qui porte le verdict préenregistré, n'est pas touché) :
**4 lignes sur 57 changent de verdict**, aucune parmi les contrastes principaux sur 60/90/120.

| Contraste, fenêtre 60/90/120 | Gain | Plancher paires | Plancher apparié | Verdict apparié |
|---|---|---|---|---|
| Pcal 24 h/64 contre D 24 h/64 | −2,304 % | 1,098 | 0,770 | **PERTE** |
| D 24 h/64 contre D 60 min/24 | +2,676 % | 4,086 | 1,945 | **NON MESURABLE** |
| Pcal 24 h/64 contre Pcal 60 min/24 | +0,720 % | 1,244 | 0,762 | **NON MESURABLE** |
| Pcal 60 min/24 contre D 60 min/24 | −0,288 % | 4,086 | 1,945 | **NON MESURABLE** |
| Interaction entre régimes | −2,016 pts | 4,086 | 1,945 | **NON MESURABLE** |

**La première question du mandat reste sans réponse mesurable**, même avec le témoin correct : le gain de
contexte et de capacité vaut 2,676 %, sa moitié 1,338, et le plancher apparié de la configuration de 3C
reste à 1,945. Le témoin plus juste rapproche sans franchir.

---

## 2. Profil du gain du prior par horizon

Même contraste qu'en phase 2 — Pcal contre D, bootstrap apparié par sujet, 5 000 tirages — repris aux sept
horizons, sur les deux partitions (`PROFIL_HORIZON_5.csv`).

**Une correction de méthode s'imposait.** `CONTRASTES_5.csv` appliquait à **tous** les horizons le plancher
mesuré sur la fenêtre 60/90/120. C'est trop indulgent aux horizons courts : le MARD y vaut 1,8 % contre 21 %
à 90 minutes, et le bruit relatif entre graines y est bien plus grand. Le plancher est donc **recalculé
horizon par horizon** ci-dessous, sous les deux témoins.

### Cellule retenue, 24 h / largeur 64

**DEV** (77 sujets) :

| Horizon | MARD Pcal | MARD D | Gain | IC 95 % | Sujets améliorés | Plancher apparié | Lecture |
|---|---|---|---|---|---|---|---|
| 5 | 1,796 | 2,006 | **+10,49 %** | [+6,36 ; +15,58] | 98,7 % | **9,39** | NON MESURABLE |
| 10 | 3,640 | 3,859 | **+5,69 %** | [+2,87 ; +9,79] | 93,5 % | **4,65** | NON MESURABLE |
| 15 | 5,516 | 5,617 | +1,80 % | [+0,77 ; +3,17] | 75,3 % | 2,15 | NON MESURABLE |
| 30 | 10,561 | 10,323 | −2,30 % | [−3,87 ; −1,14] | 29,9 % | 1,90 | NON MESURABLE |
| 60 | 17,399 | 16,943 | −2,69 % | [−3,70 ; −1,77] | 23,4 % | 0,96 | **PERTE** |
| 90 | 21,298 | 20,820 | −2,30 % | [−3,25 ; −1,43] | 22,1 % | 0,99 | **PERTE** |
| 120 | 23,647 | 23,179 | −2,02 % | [−3,30 ; −0,65] | 26,0 % | 1,22 | NON MESURABLE |
| **60/90/120** | 20,782 | 20,314 | **−2,30 %** | [−3,27 ; −1,44] | 22,1 % | **0,77** | **PERTE** |

**VALIDATION** (137 sujets) :

| Horizon | MARD Pcal | MARD D | Gain | IC 95 % | Sujets améliorés | Plancher apparié | Lecture |
|---|---|---|---|---|---|---|---|
| 5 | 1,815 | 1,981 | **+8,40 %** | [+6,10 ; +11,09] | 97,1 % | **6,96** | NON MESURABLE |
| 10 | 3,694 | 3,841 | +3,82 % | [+2,49 ; +5,38] | 92,0 % | **3,56** | NON MESURABLE |
| 15 | 5,608 | 5,657 | +0,86 % | [+0,04 ; +1,67] | 70,8 % | 2,11 | NON MESURABLE |
| 30 | 10,730 | 10,442 | −2,76 % | [−3,97 ; −1,79] | 28,5 % | 1,96 | NON MESURABLE |
| 60 | 17,745 | 17,192 | −3,22 % | [−4,53 ; −2,25] | 21,9 % | 1,02 | **PERTE** |
| 90 | 21,742 | 21,123 | −2,93 % | [−4,33 ; −1,91] | 27,0 % | 0,80 | **PERTE** |
| 120 | 24,091 | 23,450 | −2,74 % | [−4,33 ; −1,47] | 29,2 % | 1,27 | **PERTE** |
| **60/90/120** | 21,193 | 20,588 | **−2,94 %** | [−4,33 ; −1,92] | 27,7 % | **0,80** | **PERTE** |

### Configuration de 3C, 60 min / largeur 24

| Horizon | Gain DEV | Lecture DEV | Gain VALIDATION | Lecture VALIDATION |
|---|---|---|---|---|
| 5 | +4,48 % | NON MESURABLE | +3,80 % | NON MESURABLE |
| 10 | +2,33 % | NON MESURABLE | +1,12 % | NON MESURABLE |
| 15 | +1,03 % | NON MESURABLE | −0,38 % | NON MESURABLE |
| 30 | +0,18 % | NON MESURABLE | −1,08 % | NON MESURABLE |
| 60 | −0,42 % | NON MESURABLE | −0,97 % | NON MESURABLE |
| 90 | −0,26 % | NON MESURABLE | −0,77 % | NON MESURABLE |
| 120 | −0,22 % | NON MESURABLE | −1,08 % | NON MESURABLE |
| **60/90/120** | **−0,29 %** | NON MESURABLE | **−0,94 %** | NON MESURABLE |

### Ce que ce profil établit, et ce qu'il n'établit pas

**Établi.** Le prior **dégrade** la prévision aux horizons longs, au régime retenu, sur les deux partitions :
PERTE à 60 et 90 minutes sur DEV, à 60, 90 et 120 minutes sur VALIDATION, et sur la fenêtre 60/90/120 dans
les deux cas. Le signe est le même aux deux partitions, aux deux régimes, et sur les six graines.

**Non établi.** Le **bénéfice apparent aux horizons courts n'est séparable du bruit entre graines à aucun
horizon, sur aucune partition, sous aucun des deux témoins** (`benefice_lu` est vide dans les quatre blocs
de `sorties/PROFIL_HORIZON.json`). À 5 minutes, +10,49 % représente 0,21 point de MARD, tandis que
l'initialisation seule en déplace 0,19. La **direction** est pourtant constante — gain aux horizons courts,
perte aux longs, bascule entre 15 et 30 minutes sur DEV comme sur VALIDATION au régime retenu — et ce n'est
pas rien ; mais une direction constante n'est pas une amplitude mesurée.

**Conséquence pour l'article.** Présenter le renversement comme le résultat central demanderait de le rendre
mesurable, ce qui veut dire réduire le plancher à ces horizons : il faudrait **plus de graines**. Le plancher
apparié décroît comme la racine du nombre de graines moyennées ; passer de 6 à 24 graines le diviserait par
2 environ, ce qui ne suffirait pas encore à 5 minutes (9,39 → ≈ 4,7 contre une moitié d'effet à 5,24 : tout
juste). Rendre le bénéfice court mesurable est donc un objectif atteignable, mais il coûte un ordre de
grandeur de plus en calcul, et il n'a pas été fait ici.

---

## 3. Lien avec 4A — quels paramètres dominent, et sont-ils identifiables ?

**Sensibilité.** Relue telle quelle dans `4A/SENSIBILITE.csv`, lignes `type='jacobien'`. Ces colonnes sont
déjà des dérivées par rapport au **logarithme** du paramètre (`f_sensibilite.py` : `a_[i] *= exp(d)`, divisé
par `2d`), donc en mmol/L par variation relative unité : c'est exactement la sensibilité relative demandée.
Les six scénarios de 4A sont agrégés par la racine de la moyenne des carrés, puis exprimés en part du total.

**Part de la sensibilité totale, en %, jeu `population_3B`** (`LIEN_4A_HORIZON_5.csv`) :

| Horizon | **tauC** | **SG** | **kappa_I** | **kappa_M** | Gref | ke | p2 | tauI | tauG |
|---|---|---|---|---|---|---|---|---|---|
| 5 | **19,80** | 18,16 | 9,70 | 3,90 | 30,47 | 9,38 | 2,25 | 4,79 | 1,56 |
| 10 | **16,78** | 18,61 | 10,07 | 4,05 | 31,60 | 9,75 | 2,31 | 4,92 | 1,91 |
| 15 | **14,20** | 18,91 | 10,38 | 4,20 | 32,52 | 10,06 | 2,34 | 5,01 | 2,39 |
| 30 | **8,83** | 19,17 | 11,03 | 4,63 | 34,38 | 10,69 | 2,35 | 5,03 | 3,88 |
| 60 | **4,38** | 18,30 | 11,79 | 5,33 | 36,06 | 11,42 | 2,34 | 5,00 | 5,39 |
| 90 | **2,80** | 16,98 | 12,35 | 5,63 | 37,18 | 12,01 | 2,50 | 5,31 | 5,24 |
| 120 | **2,01** | 15,83 | 12,86 | 5,65 | 38,84 | 12,60 | 2,49 | 5,30 | 4,41 |

**Identifiabilité mesurée en 4A**, par paramètre :

| Paramètre | Poids dans v8 + v9 | Bien déterminé (structurel) | Estimé en 3C | Intervalle fermé sur 30 sujets |
|---|---|---|---|---|
| **tauC** | **0,0003** | **oui** | non, cinétique fixée | sans objet |
| Gref | 0,0001 | oui | oui | **29 / 30** |
| **SG** | **0,0001** | **oui** | oui | 14 / 30 |
| tauG | 0,071 | oui | non | sans objet |
| **kappa_M** | **0,078** | oui, de justesse | oui | 13 / 30 |
| tauI | 0,197 | non | non | sans objet |
| ke | 0,414 | non | non | sans objet |
| **kappa_I** | **0,434** | **non** | oui | 15 / 30 |
| p2 | 0,805 | non | non | sans objet |

`v8` et `v9` sont les deux directions singulières les plus faibles de la matrice empilée, de valeurs
singulières médianes 1,2e-2 et 8,7e-4 sur 60 sujets : un poids élevé signifie que le paramètre vit dans une
direction que les sorties ne voient presque pas. Les cinétiques, `tauC` compris, sont **fixées** : elles ne
portent aucune erreur d'estimation par sujet, et c'est pourquoi elles n'ont jamais été profilées au point (g).

### Réponse à la question posée

**Oui, et le lien est net pour deux paramètres sur quatre.** Corrélation entre la part de sensibilité et le
gain du prior, sur les sept horizons (`sorties/LIEN_4A.json`) :

| Part de sensibilité | Pearson, DEV | Pearson, VALIDATION | Spearman, DEV | Robuste au jeu `reactif` |
|---|---|---|---|---|
| **tauC** | **+0,914** | **+0,919** | +0,679 | **oui** (+0,918) |
| **kappa_I** | **−0,830** | **−0,837** | −0,679 | oui |
| SG | +0,277 | +0,290 | −0,107 | non |
| Agrégat « bien déterminés » | +0,824 | +0,832 | +0,679 | **non** (+0,268) |

Le gain du prior suit la part de **tauC**, le paramètre le mieux déterminé de tous — poids 3e-4 dans les
directions faibles — et de surcroît **fixé**, donc sans erreur d'estimation par sujet. Sa part s'effondre
d'un facteur dix entre 5 et 120 minutes, exactement là où le prior passe de gain à perte. Symétriquement,
le gain suit en négatif la part de **kappa_I**, le plus mal déterminé des quatre paramètres estimés, à la
fois structurellement (0,434, en échange avec `ke` — c'est la symétrie démontrée au point f de 4A) et
pratiquement (intervalle fermé chez 15 sujets sur 30). Les deux corrélations tiennent sur les deux
partitions et sur les deux jeux de paramètres.

**Mais l'agrégat ne tient pas, et SG non plus.** La part des paramètres bien déterminés décroît de 73,9 % à
66,7 % avec l'horizon dans le jeu `population_3B`, ce qui corrèle à +0,82 avec le gain — mais la même
quantité ne corrèle qu'à +0,27 dans le jeu `reactif`. Quant à `SG`, bien déterminé structurellement et
pourtant fermé chez 14 sujets sur 30 seulement, sa part est presque plate (18,2 % à 5 min, 15,8 % à 120) et
ne porte aucune relation avec le gain. **L'explication n'est donc pas « les paramètres bien déterminés »
en général** : elle tient à `tauC` et à `kappa_I` en particulier.

Une lecture cohérente, mais qui reste une hypothèse : aux horizons courts, la sortie est dominée par
l'opérateur capteur `tauC`, exact et sans paramètre à estimer — le point (c) de 4A mesure son erreur à
4,5e-12 mmol/L sur un Gp affine par morceaux. Le prior y apporte une dynamique juste. Aux horizons longs,
la sortie dépend de plus en plus de `kappa_I`, mal identifié par sujet, et le prior y transporte l'erreur de
calibration au lieu d'une information.

**Trois réserves.** La corrélation porte sur **sept points**. Les parts de sensibilité sont celles des
scénarios synthétiques de 4A, non des trajectoires réelles sur lesquelles les réseaux sont entraînés. Et
surtout — c'est le complément 2 — **l'effet corrélé n'est pas établi là où il est le plus fort** : le gain
aux horizons courts n'est pas séparable du bruit entre graines.

---

## 4. Correction au rapport livré

`RAPPORT_ETAPE_5.md` (section 3) et `DECISION_5.md` (section 2) affirmaient :

> « Aux horizons de 5 et 10 minutes le prior est un **BÉNÉFICE** franc, loin du plancher »

**C'est faux, et le complément 2 l'établit.** Ce jugement utilisait le plancher de la fenêtre 60/90/120,
soit 1,098, appliqué à des horizons où le MARD est dix fois plus petit. Recalculé à l'horizon même, le
plancher vaut **9,39 à 5 minutes et 4,65 à 10 minutes** sous le témoin apparié — davantage encore sous le
témoin par paires — contre des moitiés d'effet de 5,24 et 2,85. Les deux horizons sont donc
**NON MESURABLE**, et aucun horizon n'est lu BÉNÉFICE sur aucune partition.

Ce qui subsiste de cette observation : le **signe** du gain s'inverse entre les horizons courts et longs, de
façon constante sur les deux partitions, les deux régimes et les six graines. C'est une direction
reproductible, pas une amplitude mesurée.

Les deux fichiers ont été amendés en conséquence, avec renvoi à ce document. Le contraste principal, les
verdicts sur 60/90/120 et tous les autres chiffres du rapport sont inchangés.

---

## 5. Part de sujets améliorés dans les contrastes placebo

Question posée : la part de sujets améliorés — 98,7 % à 5 minutes pour le contraste réel — établit-elle le
**signe** du gain court, même si son amplitude n'est pas mesurable ? Pour y répondre il faut la même part
dans les contrastes placebo, où rien ne diffère que l'initialisation.

Chaque contraste placebo est donc repris aux sept horizons, sous les deux témoins, sur les deux partitions
(`PLACEBO_SUJETS_5.csv`, `sorties/PLACEBO_SUJETS.json`, script `code/r_placebo_sujets.py`). Le sens d'un
placebo étant arbitraire — échanger les deux groupes remplace x par 100 − x —, on compare les **écarts à
50 %**, soit max(x, 100 − x), qui ne dépendent pas de l'orientation.

**Régime retenu, 24 h / largeur 64 :**

| | | DEV | | | | VALIDATION | | |
|---|---|---|---|---|---|---|---|---|
| Horizon | Réel, % améliorés | Écart réel | Placebo paires, max | Placebo apparié, max | Réel, % améliorés | Écart réel | Placebo paires, max | Placebo apparié, max |
| 5 | 98,7 | 98,7 | **100,0** | 97,4 | 97,1 | 97,1 | **99,3** | **98,5** |
| 10 | 93,5 | 93,5 | **97,4** | **97,4** | 92,0 | 92,0 | **96,3** | **94,2** |
| 15 | 75,3 | 75,3 | **94,8** | **97,4** | 70,8 | 70,8 | **96,3** | **94,2** |
| 30 | 29,9 | 70,1 | **94,8** | **93,5** | 28,5 | 71,5 | **92,7** | **92,0** |
| 60 | 23,4 | 76,6 | **90,9** | **85,7** | 21,9 | 78,1 | **89,0** | **90,5** |
| 90 | 22,1 | 77,9 | **87,0** | **89,6** | 27,0 | 73,0 | **89,8** | **83,9** |
| 120 | 26,0 | 74,0 | **75,3** | 74,0 | 29,2 | 70,8 | **76,6** | **75,9** |
| 60/90/120 | 22,1 | 77,9 | **85,7** | **85,7** | 27,7 | 72,3 | **89,8** | **86,9** |

Médianes des placebos, régime retenu, témoin apparié : 78,6 à 5 min, 76,6 à 10, 70,1 à 15, 70,8 à 30,
64,9 à 60, 65,6 à 90, 60,4 à 120 sur DEV ; 77,0 / 78,8 / 75,5 / 69,7 / 63,5 / 63,5 / 58,4 sur VALIDATION.

### Conclusion : la constance du signe ne prouve rien de plus que le plancher

**Les placebos ne donnent pas 50 %.** Leur écart médian à 50 % va de 58 à 96 % selon l'horizon et le régime,
et leur maximum atteint **97 à 100 %**. À 5 minutes sur DEV, le contraste réel donne 98,7 % de sujets
améliorés, mais deux graines du seul bras D en donnent **100,0 %**, et deux moyennes de trois graines
**97,4 %**. Sur VALIDATION, 97,1 % pour le réel contre 99,3 % et 98,5 % pour les placebos.

**Le contraste réel ne dépasse tous les placebos à aucun horizon, sur aucune partition, sous aucun témoin :
zéro cas sur les 32 lignes** (colonne `reel_depasse_tous_les_placebos`, fausse partout). C'est donc la
seconde branche de la lecture demandée qui s'applique : **la part de sujets améliorés ne distingue pas le
prior du bruit, et la constance du signe n'ajoute rien au plancher.**

Le mécanisme est transparent une fois vu : cette part ne mesure que le **signe** de l'écart par sujet, jamais
sa taille. Deux modèles qui diffèrent d'un rien, pourvu que ce rien soit de même sens chez tous les sujets,
font basculer presque tous les sujets. Or deux graines du même bras diffèrent déjà ainsi : à 5 minutes,
l'écart médian à 50 % des placebos vaut 78,6 %, et son maximum 100 %. La décroissance de cette médiane avec
l'horizon — 78,6 % à 5 minutes contre 60,4 % à 120 — dit la même chose autrement : plus l'horizon est court,
plus deux initialisations ordonnent les sujets de la même façon, et moins cette part est informative.

**Ce que cela ne change pas.** Les verdicts préenregistrés restent intacts : `sorties/JUGEMENT_5.json` et
`CONTRASTES_5.csv` ne sont pas touchés. Le verdict PERTE sur 60/90/120 ne reposait pas sur la part de sujets
améliorés mais sur l'amplitude du gain comparée au plancher — 2,304 % contre 0,770 sous le témoin apparié,
soit 33,1 % de marge (section 1) —, et ce raisonnement tient. Ce qui tombe est un argument que je n'aurais
pas dû avancer : la part de sujets améliorés, citée dans `RAPPORT_ETAPE_5.md` et `DECISION_5.md` à l'appui
du renversement aux horizons courts, ne soutient rien.

**Ce qui reste du renversement.** La direction est reproductible — gain aux horizons courts, perte aux longs,
bascule entre 15 et 30 minutes, sur les deux partitions, les deux régimes et les six graines. Mais ni son
amplitude (section 2) ni la part de sujets qu'elle touche (ici) ne sont séparables du bruit entre graines.
L'établir demande plus de graines, comme la section 2 le chiffre ; rien d'autre dans les données présentes
ne peut y suppléer.
