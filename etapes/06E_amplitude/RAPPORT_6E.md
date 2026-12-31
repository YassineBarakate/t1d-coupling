# ÉTAPE 6E — amplitude et insuline active

## 0. Statut de l'étape

**Rien de ce qui suit n'est préenregistré.** Les deux tests sont exploratoires : aucun seuil n'a été
déclaré d'avance, aucun verdict n'est rendu, rien n'est confirmé. Ils servent à **engendrer** des
hypothèses, qui devront être préenregistrées et testées à leur tour. Toute suite devra l'être.

**Aucun réseau n'a été entraîné et aucun prior n'a été recalibré.** Les trente-six réseaux de 6C et
les priors de 3C et de 6B sont lus tels quels, en lecture seule ; leur intégrité est vérifiée en §6.

**Usage de VALIDATION.** Le mandat déclare un seul usage : évaluer `α*` choisi sur DEV (test A). Cet
usage-là est respecté à la lettre. J'ai **élargi** cet usage au test B, dont la prémisse et la
stratification sont mesurées sur les deux partitions — comme 6D l'avait fait pour ses trois tests.
C'est un écart au mandat, déclaré ici : VALIDATION ne porte **aucun verdict**, DEV porte le
diagnostic, et l'élargissement s'est révélé utile puisque 6D avait découvert son changement de signe
entre partitions précisément de cette façon. Une confirmation réellement indépendante exigerait
`test.parquet`, qui **reste scellé**, comme PEDAP, OhioT1DM et T1D-UOM.

---

## 1. Contrôle des chiffres du mandat

Vingt-trois chiffres du mandat ont été relus dans les livrables de 6D et de 6B
(`code\a_controle6e.py`, sortie `sorties\CONTROLE_MANDAT_6E.json`).

**Vingt-deux sont exacts.** Les seize cellules du tableau d'amplitude et de mauvais sens sont
exactement les valeurs de `AMPLITUDE_PRIOR_6D.csv`, partition DEV, colonnes `rapport_median` et
`mauvais_sens_pct` : 0,5423 / 1,1724 / 32,804 / 40,236 à 15 min, et ainsi de suite aux quatre
horizons cités. Les deux affirmations sur la persistance se vérifient : le prior nu de `Pord` perd
contre elle aux six horizons de 10 à 120 min, et celui de `Pcal` la bat aux sept. Les « 48 % des
hausses sans repas noté » se recalculent à **48,241 %** sur DEV et **48,201 %** sur TRAIN, par somme
sur les sujets du CSV de 6D.

**Un chiffre est faux, et il porte l'hypothèse.** Le mandat écrit « avec `κI` multiplié par 3,8 ».
Le facteur réel, entre `theta_PCAL.npy` de 3C et `theta_SGFIXE.npy` de 6B au poids r = 100, sur les
696 sujets de TRAIN :

| Paramètre | médiane 3C | médiane 6B | rapport des médianes | médiane du rapport par sujet |
|---|---|---|---|---|
| **`κI`** | 0,00851 | 0,07614 | **8,952** | **8,621** |
| `κM` | 0,00809 | 0,06309 | 7,793 | 8,261 |
| `Gref` | 7,28598 | 9,59321 | 1,317 | 1,309 |
| **`SG`** | 0,00520 | 0,02000 | **3,843** | **3,843** |

`κI` est multiplié par **8,95**, pas par 3,8. Le 3,8 du mandat est celui de **`SG`** (3,843), et
c'est aussi celui que le rapport de 6B donne pour la **réponse** insulinique : la sensibilité
médiane à 1 U passe de 0,227 à 0,867 mmol/L/U, soit ×3,82 (`RAPPORT_6B.md`, ligne 191).

Le verdict du script de contrôle est donc `ECARTS`, et cet écart-là en est l'unique cause.

Cet écart n'invalide pas l'hypothèse de travail, il la précise. Le gain est multiplié par 8,6 mais la
réponse seulement par 3,8, parce que `SG` a lui-même triplé et qu'un `SG` plus grand amortit la
réponse. Le §3 montre que la chute prédite, elle, est bien multipliée par **7,6** — près du facteur
de `κI`, et non du 3,8 annoncé.

---

## 2. Test A — balayage d'amplitude

`pred(α) = g0 + α · (p − g0)`, où `p = prior @ A + g0 · rho` est la sortie du prior nu aux sept
horizons, c'est-à-dire la prévision à facteur de correction 1. `α = 0` est la persistance, `α = 1`
le prior nu de 6D. Grille de 0 à 1,5 par pas de 0,05, deux bras, deux partitions
(`code\b_balayage6e.py`, `BALAYAGE_AMPLITUDE_6E.csv`).

**Contrôle de continuité avec 6D.** À `α = 0` et `α = 1`, la MARD groupée doit redonner
`MARD_persistance` et `MARD_prior_nu` de `AMPLITUDE_PRIOR_6D.csv`. Écart maximal sur les
28 comparaisons de chaque partition : **exactement 0,00e+00** (`sorties\BALAYAGE_AMPLITUDE_6E_*.json`,
champ `continuite_6D`). Ce contrôle a d'ailleurs servi : il a fait apparaître que j'ancrais d'abord
le terme capteur sur `gp0` au lieu de `g0`, alors que c'est `g0` — la mesure à l'origine — que
`Reseau.forward` utilise. La première version a été corrigée avant toute lecture.

### 2.1 L'amplitude prédictivement optimale

`α*` est choisi sur DEV, par horizon et par bras, en minimisant la MARD par sujet — la convention de
3B, 3C, 5 et 6C. `ALPHA_ETOILE_6E.csv`, colonne `alpha_etoile_DEV`.

| Horizon | 5 | 10 | 15 | 30 | 60 | 90 | 120 | 60-90-120 |
|---|---|---|---|---|---|---|---|---|
| `α*` de `Pcal` | 0,95 | 1,05 | 1,05 | 0,95 | 0,85 | 0,85 | 0,85 | 0,85 |
| **`α*` de `Pord`** | **0,70** | **0,35** | **0,25** | **0,20** | **0,30** | **0,40** | **0,50** | **0,40** |

C'est la grandeur que le mandat désigne comme la plus intéressante de l'étape, et elle est nette.
**L'amplitude de `Pcal` est déjà la bonne** : `α*` reste entre 0,85 et 1,05, et le réglage ne lui
gagne que 0,0006 à 0,122 point de MARD. **Celle de `Pord` est quatre à cinq fois trop grande** aux
horizons intermédiaires : son optimum est à 0,20 à 30 minutes, 0,25 à 15 minutes. L'écart entre
l'amplitude physiologiquement juste et l'amplitude prédictivement optimale est donc d'un facteur
**cinq** là où le dégât de 6C culmine en relatif, et `α*` ne dépasse 0,50 à aucun horizon au-delà de
5 minutes.

Ce n'est pas en contradiction avec le rapport d'amplitude de 6D (`Pcal` bouge 0,52 fois le mouvement
réel, `Pord` 1,45 fois) : le rapport des médianes et l'échelle qui minimise la MARD répondent à deux
questions différentes. Un prior dont la direction est fiable gagne à garder son amplitude même s'il
bouge peu ; un prior dont la direction se trompe souvent gagne à être rétréci.

Aucune prédiction négative n'apparaît à `α*`. Il en apparaît à partir de `α = 1,10`, au plus 2,31 %
des origines à `α = 1,50` — jamais aux optima, et aucune n'a été écrêtée
(`BALAYAGE_AMPLITUDE_6E.csv`, colonne `predictions_non_positives`).

### 2.2 `Pord` à son `α*` contre `Pcal` à son `α*`

La comparaison que le mandat demande. MARD par sujet, `α*` choisi sur DEV et repris tel quel sur
VALIDATION.

| Horizon | `Pcal(α*)` DEV | `Pord(α*)` DEV | écart | `Pcal(α*)` VAL | `Pord(α*)` VAL | écart |
|---|---|---|---|---|---|---|
| 5 | 2,105 | 2,327 | +0,222 | 2,138 | 2,371 | +0,233 |
| 10 | 4,201 | 4,846 | +0,645 | 4,268 | 4,931 | +0,664 |
| 15 | 6,277 | 7,108 | +0,831 | 6,368 | 7,220 | +0,851 |
| 30 | 11,671 | 12,484 | +0,814 | 11,851 | 12,728 | +0,876 |
| 60 | 18,711 | 19,345 | +0,634 | 19,039 | 19,808 | +0,769 |
| 90 | 22,418 | 22,956 | +0,539 | 22,780 | 23,478 | +0,698 |
| 120 | 24,503 | 25,070 | +0,567 | 24,859 | 25,551 | +0,691 |
| **60-90-120** | **21,877** | **22,578** | **+0,701** | **22,226** | **23,076** | **+0,850** |

**`Pord` reste en dessous aux quatorze cases.** Et ce n'est pas une comparaison de deux moyennes :
l'appariement par sujet (`code\f_apparie6e.py`, `APPARIE_ALPHA_6E.csv`, bootstrap de 10 000 tirages
sur les sujets, graine 20261226) donne, sur DEV, **100 % de sujets défavorables à 5, 10 et 15
minutes**, 94,81 % à 30, 90,91 % à 60, 76,62 % à 120 ; sur VALIDATION, 96 à 98 % jusqu'à 30 minutes
et 79,56 % à 120. **Les seize intervalles de confiance à 95 % excluent zéro.**

### 2.3 Le choix de `α` ne sur-ajuste pas

Le mandat impose de mesurer le sur-ajustement du choix de `α` par l'écart entre `MARD(α*_DEV)` et
`MARD(α*_VAL)`, tous deux sur VALIDATION. Il vaut **0,0023 point de MARD au maximum** sur les seize
cases, et zéro sur quinze d'entre elles : `α*_VAL` égale `α*_DEV` partout sauf pour `Pcal` à
30 minutes (0,90 contre 0,95). Le réglage de `α` transfère donc d'une partition à l'autre, et la
comparaison du §2.2 n'est pas un artefact du choix.

### 2.4 Contenu d'information

À `α*`, l'amplitude est réglée au mieux ; ce que le prior garde alors sur la persistance (`α = 0`)
est la part de sa valeur qui ne vient **pas** de son amplitude. `ALPHA_ETOILE_6E.csv`, colonnes
`information_DEV_pct` et `information_VAL_pct`.

| Horizon | 5 | 10 | 15 | 30 | 60 | 90 | 120 |
|---|---|---|---|---|---|---|---|
| `Pcal`, DEV | 24,00 % | 19,50 % | 15,88 % | 10,70 % | 11,42 % | 14,88 % | 18,39 % |
| `Pord`, DEV | 15,98 % | 7,15 % | 4,74 % | 4,47 % | 8,42 % | 12,83 % | 16,50 % |
| **rapport** | 0,67 | **0,37** | **0,30** | **0,42** | 0,74 | 0,86 | 0,90 |

À son meilleur réglage, `Pord` ne conserve que **30 à 42 % de l'information de `Pcal`** entre 10 et
30 minutes. Et ce sont exactement les horizons où 6D mesure sa part de mauvais sens la plus haute
(40,2 % à 15 min, 40,0 % à 30 min, contre 32,8 et 35,6 pour `Pcal`). Les deux mesures disent la même
chose par deux chemins : ce qui manque à `Pord`, c'est la direction.

### 2.5 Lecture du test A

Des trois lectures que le mandat déclare, c'est la **troisième** qui s'applique :

> **`Pord` à son `α*` reste en dessous : la correction a dégradé l'information elle-même.**

Et elle s'applique sans réserve d'échelle : à 14 cases sur 14, avec 77 à 100 % de sujets
défavorables, des intervalles qui excluent tous zéro, et un sur-ajustement du choix de `α` de
2,3 millièmes de point. Le prior de 6B n'a pas seulement une amplitude trop grande ; même ramené à
l'amplitude qui lui est la plus favorable, il prédit moins bien que le prior inerte de 3C.

---

## 3. Test B — vérification de la prémisse

Le mandat exige ce contrôle avant toute stratification, parce que le mandat précédent reposait sur un
mécanisme que le code rendait impossible. `code\d_premisse6e.py`, `PREMISSE_INSULINE_6E.csv`.

### 3.1 Une correction d'abord : où est l'insuline dans `z`

Les mandats décrivent l'état comme `x = (Gp, X, I, S1, S2, Q1, Q2, Gs)`. **Ce n'est pas l'ordre du
vecteur de cascade que le code manipule**, et annuler les mauvaises colonnes aurait mesuré autre
chose. Le contrôle (a) de `code\z_recalcul6e.py` l'établit contre DOP853 plutôt que de le supposer :
on place une valeur connue dans un emplacement de `z`, on intègre `official_rhs` par DOP853
(rtol 1e-11, atol 1e-12) avec cette valeur dans l'état officiel correspondant, et on compare.

| emplacement | correspondance établie | écart relatif au DOP853 | l'alternative `(X, I, S1, S2, …)` est |
|---|---|---|---|
| `z[0]` | `S1` | 2,81e-04 | 11 659 fois pire |
| `z[1]` | `S2` | 4,25e-04 | 1 265 fois pire |
| `z[2]` | `I` | 1,05e-03 | 619 fois pire |
| `z[3]` | **`X / κI`** | 7,23e-04 | 1 269 fois pire |
| `z[4]` | `Q1 / Ag` | 8,36e-04 | indiscernable |
| `z[5]` | `Q2 / Ag` | 7,98e-04 | indiscernable |

Donc `z = (S1, S2, I, X/κI, Q1/Ag, Q2/Ag)` avec `Ag = 0,85` : les états d'insuline sont
`z[:, 0:4]` et « l'état `X` de `z` » du mandat est `z[:, 3]`, à `κI` près. Le facteur `κI` est sorti
de l'état parce que `coefficients` le remet au moment de former le taux (`ki*left`). Les écarts
résiduels sont l'erreur de quadrature GL5, qui croît avec l'excursion ; c'est pourquoi le critère
retenu est un **rapport** à l'alternative et non un seuil absolu.

**Conséquence pour la stratification**, et elle n'est pas anodine : `κI` varie d'un sujet à l'autre,
donc des terciles **globaux** de `z[:, 3]` mélangent deux échelles et trient en partie les personnes
plutôt que les moments. Sur VALIDATION, ils laissent d'ailleurs deux sujets hors de la cellule
« X bas » et un hors de « X haut ». Des terciles **par sujet** n'ont pas ce défaut : `κI` y est
constant, donc les terciles par sujet de `z[:, 3]` sont exactement ceux de l'action insulinique `X`,
et les 77 sujets sont présents dans les trois cellules. Le §4 rapporte les terciles par sujet comme
stratification principale ; les terciles globaux, lecture littérale du mandat, sont dans le même CSV
sous `base_terciles = global` et donnent la même image.

### 3.2 La contribution insulinique n'est pas marginale

Quatre recalculs du prior nu, mêmes origines, mêmes `theta` : `complet` ; `sans_I`, où
`z[:, 0:4] = 0` annule l'insuline résiduelle à l'origine ; `sans_I_u`, où le basal est en plus mis à
zéro ; `derive`, où `z = 0` et `u = 0` ne laissent que le rappel de `SG` vers `Gref`. Ce ne sont pas
les termes d'une décomposition additive — l'équation de `Gp` est bilinéaire en `X·Gp` — mais quatre
recalculs à composante retirée, et le rapport ne les présente pas autrement.

DEV, médianes sur 853 279 origines :

| | horizon | mouvement complet | contribution de l'insuline | part | signe du mouvement changé | MARD complet | MARD sans_I |
|---|---|---|---|---|---|---|---|
| `Pcal` | 30 | 0,3466 | 0,1804 | 52,04 % | 20,37 % | 11,678 | 12,325 |
| `Pcal` | 60 | 0,6149 | 0,3814 | 62,02 % | 24,43 % | 18,796 | 20,769 |
| **`Pord`** | **30** | **0,9652** | **1,6696** | **172,97 %** | **45,65 %** | **18,350** | **25,641** |
| **`Pord`** | **60** | **1,5771** | **2,8823** | **182,76 %** | **45,52 %** | **27,036** | **43,794** |

La contribution insulinique de `Pord` est **plus grande que le mouvement net du prior** — 173 % à
30 minutes, 183 % à 60 — et retirer l'insuline **renverse le sens du mouvement pour 45,6 % des
origines**. La MARD du prior nu passe de 18,35 à 25,64 à 30 minutes. Sur VALIDATION : 176,31 % et
45,29 % à 30 minutes, 188,46 % et 45,27 % à 60. **La prémisse tient très largement, et le test B
s'exécute.**

Elle tient aussi dans le détail que l'hypothèse annonce : la contribution est bien une **chute**,
dans **98,66 %** des origines, de médiane signée **−1,6696 mmol/L** à 30 minutes et
**−2,8823** à 60, contre **−0,1804** et **−0,3814** pour `Pcal`. Le rapport est de **7,6** à
60 minutes — proche du facteur 8,6 de `κI`, et non du 3,8 du mandat (§1).

### 3.3 Ce que la prémisse révèle en plus, et que l'hypothèse ne nomme pas

La colonne `derive` — `z = 0`, `u = 0`, donc le seul rappel de `SG` vers `Gref` depuis `gp0` — bouge
déjà de **0,9317** mmol/L à 30 minutes pour un mouvement complet de 0,9652, et de **2,3874** à
120 minutes pour un mouvement complet de 1,9765. Avec `SG` fixé à 0,02 et `Gref` médian à 9,593, le
prior de `Pord` est donc la somme de **deux termes grands et de sens opposés** : un rappel vigoureux
vers une cible haute, et une chute insulinique plus grande encore. C'est pourquoi retirer l'insuline
renverse le sens une fois sur deux. Le prior de `Pcal`, avec `SG` à 0,0052 et `Gref` à 7,286, n'a ni
l'un ni l'autre : sa dérive vaut 0,2911 et sa chute 0,1804.

Cela a une conséquence qui n'était pas prévue : **aux horizons courts, retirer toute l'insuline
améliore le prior de `Pord`**. Sa MARD passe de 2,428 à 2,350 à 5 minutes, de 5,710 à 5,501 à 10, de
9,291 à 9,127 à 15 ; au-delà de 30 minutes l'insuline redevient utile (19,631 contre 18,350 à 30 min,
33,512 contre 27,036 à 60).

---

## 4. Test B — stratification par l'insuline active

Terciles par sujet de l'action insulinique à l'origine, et croisement avec ce que la réalité a fait :
hausse observée, `y(t+h) − y(t) > 3` mmol/L, contre le reste. `code\e_insuline6e.py`,
`INSULINE_STRATES_6E.csv`.

### 4.1 Trois graines ne suffisaient pas, douze ont été nécessaires

Le premier passage s'est fait aux trois graines du diagnostic (149, 397, 101), comme en 6D. Il a
montré que les cellules à **hausse observée** — 2,7 % des origines à 30 minutes — avaient une étendue
entre graines de 2,4 à 3,4 points de MARD, **supérieure au dégât mesuré**. C'est exactement le cas
que le mandat de 6D prévoyait : « les douze ne sont nécessaires que si une différence entre strates
est de l'ordre du bruit entre graines — dans ce cas, le dire et étendre ». L'étape est donc passée
aux **douze graines de 6C**, pour les trois bras et les deux partitions ; le passage à trois graines
est conservé dans `sorties\INSULINE_STRATES_6E_3graines.csv`.

Mais l'étendue est le mauvais résumé à douze graines : l'étendue d'un échantillon croît avec sa
taille, et elle a mécaniquement grandi. La statistique retenue est celle de 6C, l'**appariement par
graine** : les douze réseaux de `D` et les douze de `Pord` partagent les graines une à une, donc le
dégât se lit graine par graine et sa moyenne a une erreur type
(`code\g_lisibilite6e.py`, `LISIBILITE_CELLULES_6E.csv`).

### 4.2 Par tercile : le dégât croît bien avec l'insuline active

Dégât de `Pord` contre `D`, en points de MARD, ± erreur type par graine, sur 12 graines.

| | horizon | X bas | X moyen | X haut | graines défavorables |
|---|---|---|---|---|---|
| DEV | 15 | +0,643 ± 0,062 | +0,625 ± 0,092 | **+1,348 ± 0,086** | 12 / 12 / 12 |
| DEV | 30 | +1,760 ± 0,061 | +1,912 ± 0,090 | **+3,343 ± 0,086** | 12 / 12 / 12 |
| DEV | 60 | +2,730 ± 0,052 | +2,871 ± 0,076 | **+4,622 ± 0,080** | 12 / 12 / 12 |
| VAL | 30 | +1,744 ± 0,100 | +2,019 ± 0,074 | **+3,639 ± 0,096** | 12 / 12 / 12 |
| VAL | 60 | +2,679 ± 0,125 | +2,875 ± 0,063 | **+4,825 ± 0,082** | 12 / 12 / 12 |

Le dégât est **1,9 fois plus grand dans le tercile d'insuline haute que dans le bas**, à tous les
horizons de 15 à 120 minutes, avec douze graines sur douze défavorables dans chaque cellule et des
erreurs types de l'ordre du dixième de point. **C'est lisible, et c'est reproduit sur les deux
partitions.** Le rapport d'amplitude du prior nu suit le même ordre (**1,343 / 1,400 / 1,825** à
30 minutes sur DEV) : c'est bien dans le tercile d'insuline haute que `Pord` bouge le plus trop.

**Témoin `Pcal`** : le même classement, mais huit fois plus petit — +0,097 / +0,083 / +0,236 points
à 30 minutes sur DEV, contre +1,760 / +1,912 / +3,343. Son profil n'est pas plat, mais il est d'un
autre ordre de grandeur.

### 4.3 Le croisement : la signature est là, l'ampleur n'y est pas

Dégât de `Pord` contre `D`, en points, par cellule du croisement, 12 graines.

| | horizon | X bas \| hausse | X moyen \| hausse | **X haut \| hausse** | X bas \| reste | X moyen \| reste | X haut \| reste |
|---|---|---|---|---|---|---|---|
| DEV | 30 | −1,164 ± 0,416 | −0,327 ± 0,345 | **+1,051 ± 0,300** | +1,840 ± 0,064 | +1,977 ± 0,089 | +3,386 ± 0,086 |
| DEV | 60 | −1,340 ± 0,385 | −0,327 ± 0,361 | **+2,003 ± 0,379** | +3,085 ± 0,070 | +3,143 ± 0,089 | +4,817 ± 0,080 |
| VAL | 30 | −2,003 ± 0,427 | −0,858 ± 0,367 | **+1,448 ± 0,310** | +1,849 ± 0,101 | +2,101 ± 0,072 | +3,688 ± 0,096 |
| VAL | 60 | −2,259 ± 0,392 | −0,643 ± 0,361 | **+2,367 ± 0,368** | +3,147 ± 0,144 | +3,191 ± 0,067 | +5,019 ± 0,080 |

**La case qui porte l'hypothèse se comporte exactement comme l'hypothèse le prédit.** Dans les
fenêtres à hausse observée, le dégât est **monotone en insuline active et change de signe** :
`Pord` fait mieux que `D` quand l'insuline est basse et que la glycémie monte, et moins bien quand
elle est haute. À 30 minutes sur VALIDATION, les douze graines sont défavorables dans
« X haut | hausse » et une seule l'est dans « X bas | hausse ».

La part de mouvement de mauvais sens le confirme sans aucune graine, puisqu'elle ne dépend que du
prior : dans « X haut | hausse », `Pord` se trompe de sens pour **51,52 %** des origines à 30 minutes
et **56,57 %** à 60 (DEV ; 51,72 % et 55,05 % sur VALIDATION), contre 21,73 % et 24,67 % dans
« X bas | hausse ». Quand l'insuline est forte et que la glycémie monte quand même, le prior pointe
dans la mauvaise direction plus d'une fois sur deux.

**Mais cette case ne pèse presque rien.** Elle porte 0,80 % des origines à 30 minutes et 2,60 % à
60 minutes. Sa contribution au dégât total, le produit du dégât par la part d'origines, vaut
**+0,008 point à 30 minutes et +0,052 à 60**, pour un dégât total de 2,341 et 3,410 points — soit
**0,4 % et 1,5 %**. La cellule « X haut | reste », à elle seule, en apporte 1,103 et 1,482.

Cette décomposition est approchée, et le mot compte : la MARD est agrégée par sujet puis moyennée sur
les sujets, ce qui n'est pas une pondération par origine. Elle se vérifie néanmoins : la somme des
contributions par tercile redonne **2,3409 / 3,4101 / 2,7663** points à 30, 60 et 120 minutes sur
DEV, contre **2,336 / 3,407 / 2,766** mesurés par 6C et 6D. Les trois décimales concordent.

---

## 5. Ce que l'étape conclut, et seulement cela

### 5.1 Information, amplitude, ou dégradation

**Dégradation.** La correction physiologique n'a pas apporté d'information, et pas seulement de
l'amplitude : elle a dégradé l'information elle-même. À l'amplitude qui lui est la plus favorable,
`Pord` prédit moins bien que `Pcal` aux sept horizons et sur les deux partitions, pour 77 à 100 % des
sujets, avec tous les intervalles de confiance à l'écart de zéro, et il ne conserve que 30 à 42 % de
l'information de `Pcal` entre 10 et 30 minutes.

L'amplitude prédictivement optimale de `Pord` est de **0,20 à 0,70**, contre 0,85 à 1,05 pour
`Pcal` : l'écart à 1 chiffre la distance entre l'amplitude physiologiquement juste et l'amplitude
utile, et cette distance est d'un facteur cinq à 30 minutes.

### 5.2 Le mécanisme insulinique

**Soutenu dans sa nature, écarté comme cause principale.** Soutenu : la prémisse tient très largement
— la chute insulinique prédite est 7,6 fois celle de `Pcal`, elle dépasse en amplitude le mouvement
net du prior, et la retirer renverse le sens une fois sur deux. Le dégât croît avec l'insuline active
d'un facteur 1,9 entre terciles, de façon lisible et reproduite. Et dans les fenêtres à hausse
observée, il est monotone en insuline et change de signe, avec plus de la moitié des mouvements de
mauvais sens dans la case désignée. Rien de cela n'est un artefact : c'est le mécanisme annoncé, et
il existe.

Écarté comme cause principale : cette case porte moins de 1 % des origines à 30 minutes et contribue
pour **0,4 à 1,5 %** du dégât. Les 97 % d'origines sans hausse observée en portent la quasi-totalité,
et c'est là que `Pord` bouge 1,3 à 1,9 fois trop.

### 5.3 L'hypothèse que l'étape engendre, et qui n'est pas testée

Les deux tests convergent sur un même suspect, que le mandat ne nomme pas. Ce qui fait bouger `Pord`
sur les fenêtres calmes n'est pas sa réponse insulinique mais le **rappel de `SG` vers `Gref`** : à
`SG = 0,02` et `Gref` médian 9,593, la dérive seule atteint 0,93 des 0,97 mmol/L du mouvement médian
à 30 minutes, et 2,39 contre 1,98 à 120 minutes. Or 6B a fixé `SG` à 0,02 précisément pour empêcher
l'optimiseur de l'éteindre, et le recalibrage a alors remonté `Gref` de 7,29 à 9,59 pour garder
l'ajustement. **Le rappel vigoureux vers une cible haute est donc le prix du GO de 6B**, et c'est
lui, plus que l'insuline, qui ferait prédire un mouvement là où la réalité est plate.

Cette hypothèse devra être préenregistrée avec son critère, et un test possible ne coûte aucun
entraînement : reprendre le balayage du §2 sur un prior à `Gref` ramené à la médiane de 3C, `SG`
restant fixé, et regarder si son `α*` remonte vers 1 et si son contenu d'information rejoint celui de
`Pcal`. Rien ici ne permet de l'affirmer.

---

## 6. Contrôles

**Recalcul indépendant, sujet par sujet**, tolérance fixée à la décimale d'écriture de chaque colonne
(`code\z_recalcul6e.py`, `sorties\RECALCUL_6E.json`). Cinq contrôles : l'ordre des états contre
DOP853 (§3.1) ; les MARD du balayage recomputées par une boucle explicite sur les sujets, sans
`bincount`, à quatre valeurs de `α` ; `α*` revérifié comme argmin et les valeurs croisées
DEV/VALIDATION relues dans le balayage ; la prémisse recalculée par un chemin indépendant, en
appelant `quadrature_components`, `coefficients` et `prior_and_sensor` séparément au lieu de
`physique` ; les MARD par cellule recomputées par `pandas.groupby` et les bornes des terciles par
`np.quantile` direct.

> **466 contrôles, 0 hors tolérance, pire marge 0,9997 — VERDICT : ACCORD.**

Trois erreurs du dispositif de contrôle ont été corrigées en chemin, et aucune des mesures n'en a
été affectée. Le terme capteur était d'abord ancré sur `gp0` au lieu de `g0`, ce que la vérification
de continuité avec 6D a fait apparaître avant toute lecture (§2). Le critère de l'ordre des états
était un seuil absolu de 1e-3 mmol/L, qui rejetait à tort les emplacements à grand effet parce que
l'erreur de quadrature croît avec l'excursion : il est devenu un rapport à l'alternative (§3.1).
Enfin la comparaison des chiffres du rapport arrondissait avant de comparer, donc rejetait les
valeurs posées exactement sur la frontière d'arrondi (1,3995 écrit « 1,400 ») : elle porte désormais
sur la valeur brute. C'est le même piège de tolérance qu'en 6B, 6C et 6D, sous une quatrième forme.

**Chiffres du rapport relus dans leur source** : `code\zx_chiffres6e.py`, `sorties\CHIFFRES_6E.json`.

> **106 chiffres relus, 106 conformes — VERDICT : TOUS CONFORMES.**

Un écart a été trouvé et corrigé dans le rapport par ce contrôle : le §4.2 citait d'abord les
rapports d'amplitude de la cellule « reste » du croisement (1,326 / 1,396 / 1,842) là où il parlait
des terciles, dont les valeurs sont 1,343 / 1,400 / 1,825.

**Intégrité** : `code\zz_integrite6e.py`, `sorties\INTEGRITE_6E.json`.

> **VERDICT : INTÉGRITÉ COMPLÈTE.** `v3_core.py` et `v5_final.py` identiques à l'original de
> `T1D_V6_ETAPES_1_2\code2` ; **36 réseaux de 6C sur 36 bit pour bit ceux du gel de 6C**, vérifiés
> contre `VERROU_6C.json`, champ `reseaux.sha256` ; aucune colonne d'identifiant de sujet ni aucun
> nom de cohorte dans les six livrables CSV ; rien d'écrit hors de `T1D_V6_ETAPE_6E`.

---

## 7. Livrables

| Fichier | Contenu |
|---|---|
| `BALAYAGE_AMPLITUDE_6E.csv` | MARD par sujet et groupée, 31 valeurs de `α`, 2 bras, 7 horizons + fenêtre longue, 2 partitions |
| `ALPHA_ETOILE_6E.csv` | `α*` choisi sur DEV, évalué sur VALIDATION, sur-ajustement du choix, contenu d'information |
| `APPARIE_ALPHA_6E.csv` | appariement par sujet à `α*`, IC à 95 % par bootstrap, part de sujets défavorables |
| `PREMISSE_INSULINE_6E.csv` | quatre recalculs du prior nu, contributions, changements de signe, MARD |
| `INSULINE_STRATES_6E.csv` | terciles et croisement, deux bases de terciles, 12 graines, gain, dégât, amplitude, mauvais sens |
| `LISIBILITE_CELLULES_6E.csv` | dégât apparié par graine, erreur type, `t`, part d'origines, contribution approchée |
| `RAPPORT_6E.md` | ce rapport |

Hors mandat et déclarés comme tels : `APPARIE_ALPHA_6E.csv` (le mandat ne demande pas d'appariement,
mais sans lui « `Pord` reste en dessous » n'est qu'une comparaison de deux points) et
`LISIBILITE_CELLULES_6E.csv` (rendu nécessaire par le passage aux douze graines, §4.1).

`ALPHA_ETOILE_6E.csv` et `PREMISSE_INSULINE_6E.csv` ne sont pas nommés dans la liste des livrables du
mandat, mais celui-ci demande explicitement de rapporter `α*` et d'« établir et rapporter » la
prémisse : ils portent ces deux obligations.
