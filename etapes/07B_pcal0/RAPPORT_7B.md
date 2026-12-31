# ÉTAPE 7B — `Pcal0`, LE COUPLAGE CONTRAINT SANS TERME DE PHYSIQUE

**Question, et la seule.** L'étape 7 avait changé deux choses à la fois entre `Pcal` et `Pin` : la façon
dont le prior entre, et le retrait du terme de physique de la perte (λ 0,003 → 0). Son §6 déclarait que
le gain de `Pin` ne pouvait pas être attribué à l'une plutôt qu'à l'autre. Cette étape-ci change **une
seule** des deux : `Pcal0` est `Pcal` à l'identique, avec λ = 0.

**Réponse.** Sur les deux partitions, la **lecture C** s'applique : λ compte pour **35,14 %** de l'excès
de `Pcal` sur `D` sur DEV, IC 95 % [18,65 ; 51,63], et pour **30,55 %** sur VALIDATION, IC [15,99 ;
45,11]. Le couplage compte pour le reste, 64,86 % et 69,45 %. **Les deux contribuent, et le couplage
davantage.** Le §8 de l'étape 7 n'est donc pas fermé : il est chiffré.

---

## 1. Ce qui a tourné

### 1.1 Le bras, et ce qui le distingue

`Pcal0` partage avec `Pcal` le prior de 3C (`theta_PCAL.npy`, au fichier près), le couplage
multiplicatif `Gp = prior · exp(1,2·tanh z)` borné dans [0,30119 ; 3,32012], la tête (h = 128, 24
sorties), l'opérateur capteur, l'encodeur, le régime, le découpage et les douze graines. **Seul λ
change.**

λ n'est pas un paramètre : il n'apparaît que dans `perte()` et dans `(ob + LAM[bras]·ph).backward()`.
Capacité mesurée **avant toute dérivation**, en instanciant `Pcal0` sous `modeles6c.py` tel quel :

| bras | paramètres | tête | encodeur | contexte |
|---|---|---|---|---|
| `D` | 110 303 | h = 168, 7 sorties | 94 336 | 23 colonnes |
| `Pcal` | 108 696 | h = 128, 24 sorties | 94 336 | 23 colonnes |
| **`Pcal0`** | **108 696** | h = 128, 24 sorties | 94 336 | **23 colonnes** |

`Pcal0` a donc **exactement** la capacité de `Pcal`, et **n'ajoute aucune entrée** — contrairement aux
48 colonnes de `Pin`. C'est la coupe la plus propre que ce projet ait pu faire : une seule constante
change, et elle n'entre ni dans le compte de paramètres, ni dans la passe avant, ni dans l'état initial.

### 1.2 La dérivation du code

`modeles7b.py` dérivé de `modeles6c.py` par `b_deriver_modeles7b.py`, **quatre substitutions** :

1. `from commun6c import *` → `from commun7b import *` ;
2. `LAM` reçoit `'Pcal0': 0.` et `BRAS` devient `('D', 'Pcal', 'Pord', 'Pcal0')` — *la seule différence
   de fond* ;
3. une assertion `assert bras in BRAS` dans `Reseau.__init__`, demandée par le mandant : les trois
   branches testent l'égalité à `'D'`, donc un nom mal orthographié recevrait silencieusement
   l'architecture de `Pcal` ;
4. `garde_validation_6c` → `garde_validation_7b`, deux occurrences.

Diff obtenu : **11 lignes retirées, 20 ajoutées**, dont 9 de docstring. Aucune non prévue.
`modeles7b.py` = `0bd2a09b45809d16…`, égal à la dérivation, au protocole et au `code_sha256` du
protocole. `NORMES.json` reprise de 6C, empreinte `678472786ff78a41…`, identique à celle de l'étape 5
et à celle de l'étape 7.

### 1.3 Le contrôle 2.1, qui autorisait d'entraîner

Chaque réseau rejoué **dans sa configuration de 6C** — `D` à λ = 0, `Pcal` à λ = 0,003 avec
`avec_q = True`, puisque `LAM['Pcal']` n'est pas touché :

| | λ employé | `obs` | `phys` | les 7 MARD de DEV | `DEV_long` |
|---|---|---|---|---|---|
| `D` graine 149 | 0,0 | 0,000e+00 | 0,000e+00 | 0,000e+00 | 0,000e+00 |
| `Pcal` graine 149 | 0,003 | 0,000e+00 | 0,000e+00 | 0,000e+00 | 0,000e+00 |

**`REGIME INCHANGE`** (`sorties\REPRISE_6C_SOUS_7B.json`). `phys` vaut 0,26548898220062256 pour `Pcal`
dans les deux lectures, et 0,0 pour `D` : le terme de physique est bien calculé là où λ ≠ 0.

### 1.4 La campagne

12 entraînements neufs, **31 463 s = 8,74 h** (`sorties\CAMPAGNE_7B.json`). Époques retenues, dans
l'ordre du verrou : 14, 6, 8, 5, 2, 4, 4, 6, 10, 5, 10, 7.

Contrôle §2.2 du mandat, intégré à la campagne : **`12 reseaux, 300 epoques, max |phys| = 0.0`**. Le
terme de physique n'a jamais été calculé, à aucune époque d'aucun réseau — c'est la preuve que λ = 0
n'est pas seulement déclaré mais effectif. Le jeu de `Pcal0` est construit sans `q` (`avec_q = False`),
donc `v5.integral_defect` n'a jamais été appelée.

Avant de commencer, les **24 réseaux de `D` et `Pcal` repris de 6C** ont été vérifiés au bit contre
`VERROU_6C` : 24 / 24 intacts, ici et à chaque script suivant.

### 1.5 L'évaluation sur DEV, et les contrôles croisés

Un seul jeu DEV suffit, les trois bras partageant les 23 mêmes colonnes : **853 279 origines, 77
sujets**, prior dans [0,1000 ; 24,7509], part au plancher 0,1 nulle.

| contrôle croisé, MARD par sujet, **sujet par sujet** | écart max |
|---|---|
| `D`, 12 réseaux, contre 6C | **0,000e+00** |
| `Pcal`, 12 réseaux, contre 6C | **0,000e+00** |
| `D`, 12 réseaux, contre l'étape 7 | **0,000e+00** |
| `Pcal`, 12 réseaux, contre l'étape 7 | **0,000e+00** |
| persistance, contre l'étape 5 | **0,000e+00** |
| persistance, contre 6C | **0,000e+00** |
| persistance, contre l'étape 7 | **0,000e+00** |

Les mêmes sept contrôles sur VALIDATION donnent également **0,000e+00**
(`sorties\CONTROLE_VALIDATION_7B.json`). `D` et `Pcal` sont donc, à l'étape 7B, les réseaux de 6C et de
l'étape 7, au bit.

---

## 2. Le plancher de placebo, lu AVANT tout contraste entre bras

462 coupes 6 contre 6 — C(12,6)/2, nombre déclaré au verrou avant le premier entraînement — pour
**chacune des huit fenêtres**, sur les trois bras, le plancher retenu étant le pire des trois. Calculé
et écrit par `h_placebo7b.py` ; `i_contrastes7b.py` refuse de tourner tant que
`sorties\PLANCHER_7B.json` n'existe pas. L'ordre des fichiers l'atteste.

Plancher apparié 6c6 retenu, en points de pourcentage de gain relatif :

| fenêtre | 5 | 10 | 15 | 30 | 60 | 90 | 120 | **60-90-120** |
|---|---|---|---|---|---|---|---|---|
| DEV | 10,14 | 6,21 | 4,12 | 2,97 | 1,42 | 1,53 | 1,15 | **1,03** |
| VALIDATION | 10,58 | 5,26 | 3,80 | 2,26 | 1,57 | 1,27 | 1,40 | **1,16** |

Le plancher par bras n'est pas uniforme : sur la fenêtre longue de DEV il vaut 1,027 pour `D`, 0,672
pour `Pcal` et **0,593 pour `Pcal0`**. Le bras à λ = 0 est donc le plus stable des trois entre graines
— écart-type 0,084 point de MARD, contre 0,099 pour `Pcal` et 0,147 pour `D`.

---

## 3. Les résultats

### 3.1 MARD par sujet, moyenne des douze graines

**DEV** (77 sujets, 853 279 origines) :

| horizon | `D` | `Pcal` | **`Pcal0`** | persistance |
|---|---|---|---|---|
| 5 min | 2,032 | 1,805 | **1,772** | 2,770 |
| 10 min | 3,857 | 3,646 | **3,640** | 5,219 |
| 15 min | 5,685 | 5,544 | **5,573** | 7,461 |
| 30 min | 10,390 | 10,535 | **10,485** | 13,069 |
| 60 min | 16,991 | 17,360 | **17,151** | 21,123 |
| 90 min | 20,864 | 21,326 | **21,154** | 26,335 |
| 120 min | 23,134 | 23,691 | **23,584** | 30,025 |
| **60-90-120** | **20,330** | **20,792** | **20,630** | **25,828** |

**VALIDATION** (137 sujets, 1 498 564 origines) :

| horizon | `D` | `Pcal` | **`Pcal0`** | persistance |
|---|---|---|---|---|
| 5 min | 2,028 | 1,822 | **1,786** | 2,822 |
| 10 min | 3,848 | 3,695 | **3,674** | 5,315 |
| 15 min | 5,710 | 5,623 | **5,619** | 7,586 |
| 30 min | 10,494 | 10,722 | **10,629** | 13,339 |
| 60 min | 17,281 | 17,725 | **17,516** | 21,690 |
| 90 min | 21,209 | 21,776 | **21,579** | 27,092 |
| 120 min | 23,466 | 24,126 | **24,023** | 30,832 |
| **60-90-120** | **20,652** | **21,209** | **21,039** | **26,538** |

`Pcal0` est **entre `Pcal` et `D` sur la fenêtre longue, aux deux partitions**, et plus près de `Pcal` :
0,163 point le sépare de `Pcal`, 0,300 point de `D` sur DEV ; 0,170 et 0,387 sur VALIDATION.

### 3.2 Contraste 1 — la non-infériorité de `Pcal0` contre `D` : **NON ÉTABLIE**

*Rapporté séparément, comme un fait déclaré. Le mandant a retiré le 2026-12-27 la double condition qui
liait ce contraste aux lectures : il n'est la condition d'**aucune** lecture.*

Test t apparié par graine, fenêtre 60-90-120, marge de non-infériorité **−1,1375 %** :

| | gain moyen | écart-type | IC 95 % | p brut | graines + / − | verdict |
|---|---|---|---|---|---|---|
| DEV | **−1,48097** | 0,91847 | [−2,06454 ; −0,89741] | 1,64e-04 | 1 / 11 | **NON ÉTABLIE** |
| VALIDATION | **−1,87987** | 0,92266 | [−2,46610 ; −1,29364] | 2,10e-05 | 0 / 12 | **NON ÉTABLIE** |

La borne basse tombe au-delà de la marge sur les deux partitions. `Pcal0` **perd encore à `D`** aux
horizons longs, à peu près de moitié moins que `Pcal`.

Au plancher : |−1,48| > 1,027 / 2 et |−1,87| > 1,158 / 2, donc **mesurable** au seuil préenregistré ;
mais au seuil conservateur de l'étape 5 (|effet| ≥ 2 × plancher), il faudrait 2,055 et 2,317 points, et
le contraste est **NON MESURABLE**. C'est le test t qui porte le verdict, conformément au §3 du verrou,
et les deux lectures sont écrites dans `CONTRASTES_7B.csv`.

### 3.3 Contraste 2 — `Pcal0` contre `Pcal`, ce que vaut λ : **+0,78 % et +0,80 %**

| | gain moyen | écart-type | IC 95 % | p brut | graines + / − | sujets améliorés |
|---|---|---|---|---|---|---|
| DEV | **+0,77992** | 0,57266 | [+0,41608 ; +1,14377] | 6,32e-04 | 11 / 1 | 96,10 % |
| VALIDATION | **+0,80070** | 0,59829 | [+0,42057 ; +1,18084] | 7,21e-04 | 11 / 1 | 96,35 % |

Les deux partitions donnent **le même chiffre à 0,02 point près**, avec 11 graines sur 12 favorables de
part et d'autre et 96 % des sujets améliorés. Retirer λ aide, et la mesure est reproductible.

Au plancher : mesurable au seuil préenregistré (0,78 > 0,672 / 2 ; 0,80 > 0,742 / 2), **NON MESURABLE**
au seuil conservateur, qui exigerait 1,345 et 1,484 points. Le bootstrap classe les deux lignes en
`EQUIVALENCE`, le test t apparié les sépare de zéro. Les deux sont rapportées ; aucune n'est choisie
après coup.

### 3.4 Contraste 3 — le profil : λ déplace le niveau, **pas la bascule**

Gain relatif par horizon, bootstrap, en pourcentage (signe + = le premier bras fait mieux) :

**DEV**

| contraste | 5 | 10 | 15 | 30 | 60 | 90 | 120 | 60-90-120 |
|---|---|---|---|---|---|---|---|---|
| `Pcal` contre `D` | +11,19 | +5,47 | +2,49 | −1,40 | −2,17 | −2,21 | −2,41 | −2,28 |
| **`Pcal0` contre `D`** | **+12,80** | **+5,63** | **+1,97** | **−0,91** | **−0,94** | **−1,39** | **−1,95** | **−1,48** |
| `Pcal0` contre `Pcal` | +1,82 | +0,17 | −0,53 | +0,48 | +1,20 | +0,81 | +0,45 | +0,78 |

**VALIDATION**

| contraste | 5 | 10 | 15 | 30 | 60 | 90 | 120 | 60-90-120 |
|---|---|---|---|---|---|---|---|---|
| `Pcal` contre `D` | +10,15 | +3,97 | +1,52 | −2,17 | −2,57 | −2,67 | −2,82 | −2,70 |
| **`Pcal0` contre `D`** | **+11,94** | **+4,53** | **+1,60** | **−1,29** | **−1,36** | **−1,74** | **−2,37** | **−1,87** |
| `Pcal0` contre `Pcal` | +1,99 | +0,58 | +0,08 | +0,87 | +1,18 | +0,91 | +0,43 | +0,80 |

**La bascule reste entre 15 et 30 minutes, pour les deux bras et sur les deux partitions**, et c'est le
seul changement de signe du profil dans les quatre cas. Retirer λ ne déplace pas le point où le
couplage contraint cesse d'aider : il réduit l'ampleur de la perte au-delà, sans rien changer à l'endroit
où elle commence. C'était la question du contraste 3, et la réponse est nette.

**Le gain court est conservé, et même un peu meilleur.** `Pcal0` gagne +12,80 % à 5 minutes sur DEV
(11 graines sur 12) et +11,94 % sur VALIDATION (**12 sur 12**), contre +11,19 % et +10,15 % pour
`Pcal`. λ ne portait donc rien du gain court — il le coûtait très légèrement.

**Où λ coûte, précisément.** `Pcal0` bat `Pcal` de façon séparable (test t, Holm sur les sept horizons)
à 60 min (+1,20 %, **12/12** graines, p Holm 1,9e-03 ; +1,18 %, 12/12, 1,9e-03 sur VALIDATION), à 90 min
(+0,81 %, 11/12, 1,9e-02 ; +0,91 %, 10/12, 1,3e-02) et à 120 min sur DEV seulement (+0,45 %, 11/12,
3,3e-02 ; sur VALIDATION p Holm vaut 0,123 à 120 min, donc non séparable). Aux quatre horizons de 5 à
30 minutes, p Holm vaut 0,48 à 1,00 : les deux bras y sont indiscernables.
**L'effet de λ est entièrement logé dans les horizons longs**, et son maximum est à 60 minutes — là même
où 6D avait mesuré le maximum du dégât de `Pord`.

### 3.5 Contraste 4 — la reprise de continuité : **concorde au neuvième chiffre**

| | attendu au verrou | obtenu | écart |
|---|---|---|---|
| DEV, bootstrap | −2,27501 | **−2,27501** | **+0,000000000** |
| DEV, test t | −2,28229 | **−2,28229** | **+0,000000000** |
| VALIDATION, bootstrap | −2,69843 | **−2,69843** | **+0,000000000** |
| VALIDATION, test t | −2,70561 | **−2,70561** | **+0,000000000** |

Et les deux moyennes qui servent de dénominateur au partage se retrouvent aux neuf décimales :
`D` 20,329747368 et `Pcal` 20,792250618 sur DEV, 20,651975918 et 21,209254671 sur VALIDATION, soit les
excès **0,462503250** et **0,557278753** inscrits au verrou, à 1e-11 près.

---

## 4. Le partage de λ, et la lecture qui s'applique

Formule du verrou, écrite avant tout entraînement, **sans aucune troncature** :

```
part de lambda   = (MARD_Pcal − X) / excès        part du couplage = (X − MARD_D) / excès
```

l'excès restant la **constante déclarée**.

| | points de λ | points du couplage | excès | **part de λ** | part du couplage |
|---|---|---|---|---|---|
| DEV | 0,162540 | 0,299963 | 0,462503 | **35,14 %** | 64,86 % |
| VALIDATION | 0,170250 | 0,387029 | 0,557279 | **30,55 %** | 69,45 % |

Les deux parts somment à 1 à 6e-11 près, par construction.

### 4.1 Les deux propagations, et pourquoi l'arbitrage du mandant était le bon

| | (i) dénominateur fixe — **porte le verdict** | (ii) dénominateur apparié — rapportée à côté |
|---|---|---|
| DEV | 35,14 %, écart-type 0,2595, IC [**18,65** ; **51,63**] | 10,25 %, écart-type **0,8355**, IC [**−42,83** ; **63,34**] |
| VALIDATION | 30,55 %, écart-type 0,2291, IC [**15,99** ; **45,11**] | 32,00 %, écart-type 0,2361, IC [17,00 ; 47,00] |

Le mandant a tranché pour (i) le 2026-12-27, **contre la proposition de l'assistant**, au motif du
problème de Fieller. La mesure lui donne raison de la façon la plus directe possible : sur DEV, où la
graine 829 a `Pcal_s − D_s = −0,029329`, donc un dénominateur **négatif**, (ii) s'effondre — écart-type
plus de trois fois celui de (i), IC large de 106 points, qui traverse zéro et dépasse 50 %. Sur
VALIDATION, où **aucun** dénominateur n'est négatif, (ii) revient à 32,00 % [17,00 ; 47,00], à moins de
1,5 point de (i). Une seule graine suffit, exactement comme annoncé.

Les douze valeurs de (i) et de (ii), et les douze dénominateurs de (ii), sont écrits graine par graine
dans `PARTAGE_LAMBDA_7B.json`, pour que l'écart ne soit pas masqué dans une moyenne.

### 4.2 La lecture, par la part de λ seule

`lecture_du_partage` est au verrou **avec son code source**, et `k_partage7b.py` vérifie au caractère
près que la fonction vivante lui est identique avant tout calcul. Elle rend, aux deux partitions :

> ## **LECTURE C** — *« part entre 25 et 75 % → les deux contribuent ; l'article rapporte le partage avec son IC »*

Les deux partitions concordent. Et, puisque le mandant a demandé que la condition attachée aux anciennes
lectures A et B soit dite en toutes lettres même si elle ne les conditionne plus : `Pcal0` **perd encore
à `D`** (contraste 1, non-infériorité non établie aux deux partitions), ce qui est la situation que
l'ancienne rédaction associait à A. La part de λ, elle, désigne C. **Aucun recours à une lecture hors
des quatre n'a été nécessaire**, contrairement à l'étape 7 : la réécriture du §5 a fermé le trou.

---

## 5. tau — où chaque bras se situe entre `D` et le prior nu

```
tau = (MARD_bras − MARD_D) / (MARD_prior_nu_Pcal − MARD_D)
```

`D`, `Pcal`, `Pord`, `Pin` et le prior nu de `Pcal` sont **relus** dans `TABLEAU_HORIZONS.csv`, mesure
`moyenne` — aucun recalcul, comme le verrou l'exige. Contrôle : les colonnes `D` et `Pcal` de l'étape 7B
redonnent celles du tableau consolidé sur les **32 cases**, écart max **0,000e+00**
(`sorties\TAU_CONTROLE_7B.csv`). `Pcal0` est la seule quantité neuve.

**DEV**

| horizon | `Pcal` | `Pord` | `Pin` | **`Pcal0`** | dénominateur |
|---|---|---|---|---|---|
| 5 | −3,0859 | −1,5594 | −1,3978 | **−3,5312** | **+0,0737** |
| 10 | −0,6078 | +0,7810 | −0,5053 | **−0,6258** | +0,3467 |
| 15 | −0,2381 | +1,4426 | −0,2656 | **−0,1885** | +0,5952 |
| 30 | +0,1126 | +1,8140 | −0,0857 | **+0,0733** | +1,2876 |
| 60 | +0,2041 | +1,8878 | −0,0352 | **+0,0887** | +1,8048 |
| 90 | +0,2771 | +1,8816 | −0,0928 | **+0,1737** | +1,6666 |
| 120 | +0,3737 | +1,8547 | −0,1150 | **+0,3020** | +1,4913 |
| **60-90-120** | **+0,2796** | **+1,8757** | **−0,0785** | **+0,1813** | +1,6543 |

**VALIDATION**

| horizon | `Pcal` | `Pord` | `Pin` | **`Pcal0`** | dénominateur |
|---|---|---|---|---|---|
| 5 | −1,8580 | −0,7084 | −0,9992 | **−2,1852** | **+0,1108** |
| 10 | −0,3629 | +0,8676 | −0,3550 | **−0,4142** | +0,4210 |
| 15 | −0,1311 | +1,4446 | −0,2270 | **−0,1381** | +0,6604 |
| 30 | +0,1668 | +1,8021 | −0,0735 | **+0,0986** | +1,3681 |
| 60 | +0,2398 | +1,8661 | −0,0607 | **+0,1265** | +1,8522 |
| 90 | +0,3339 | +1,8395 | −0,1115 | **+0,2176** | +1,6980 |
| 120 | +0,4276 | +1,7431 | −0,1171 | **+0,3606** | +1,5455 |
| **60-90-120** | **+0,3281** | **+1,8200** | **−0,0948** | **+0,2279** | +1,6985 |

**LE SIGNE DE TAU EST LISIBLE AUX SEPT HORIZONS, SA VALEUR SEULEMENT À PARTIR DE 30 MINUTES.** À 5
minutes, le même tau vaut −3,0859 sur DEV et −1,8580 sur VALIDATION pour la même quantité, parce que le
dénominateur y vaut 0,0737 et 0,1108 point : une variation de 0,01 point au numérateur y déplace tau de
0,14 et de 0,09. Ni filtré, ni tronqué ; le dénominateur est imprimé dans `TAU_7B.csv` à chaque ligne.

Ce que tau ajoute : `Pcal0` est **à mi-chemin entre `Pcal` et `D`** aux horizons longs — tau passe de
0,2796 à 0,1813 sur DEV, de 0,3281 à 0,2279 sur VALIDATION — alors que `Pin` est le seul des quatre à
rester **négatif** à tous les horizons, c'est-à-dire meilleur que `D` et que le prior nu. Retirer λ
rapproche de `D` ; changer la façon dont le prior entre fait passer de l'autre côté.

---

## 6. La prédiction écrite d'avance, et les deux versions fausses

Le §6 du mandat a été **remplacé mot pour mot par le mandant le 2026-12-27, avant la campagne**, après
que deux formulations successives de sa prémisse se sont révélées fausses. Les deux sont consignées dans
`PROTOCOLE_7B.json`, et le mandant a demandé qu'elles figurent ici, *« pour que le lecteur voie que la
prédiction a été affaiblie AVANT la campagne, et pourquoi »*.

**Version 1, du mandat.** *« Aux horizons longs le prior dérive dans le mauvais sens (6E) et un facteur
borné ne peut pas le rattraper. »* — Fausse : elle décrit `Pord`, pas `Pcal`. 6D mesure pour le prior de
`Pcal` un rapport d'amplitude médian de 0,55 à 0,63, donc une **sous-réaction**, un mauvais sens dans 34
à 36 % des origines à 60-120 min, et un prior nu qui **bat la persistance aux sept horizons sur les deux
partitions**. C'est `Pord` qui sur-réagit (1,42 à 1,45) et se trompe de sens avec une grande amplitude.

**Version 2, de l'assistant.** *« Un facteur borné ne peut pas transformer un prédicteur inférieur en
prédicteur supérieur. »* — Fausse aussi, et contredite par `TABLEAU_HORIZONS.csv` produit la veille : à
5 minutes, le prior nu de `Pcal` vaut 2,106 contre 2,032 pour `D` (prior **inférieur**) tandis que `Pcal`
vaut 1,805 contre 2,032 (hybride **supérieur**) ; 2,139 contre 2,028 et 1,822 contre 2,028 sur
VALIDATION. C'est le gain court de +11 % sur lequel l'étape 7 a été bâtie. Le facteur borné fait donc
exactement ce que la phrase déclarait impossible. Cet argument n'est repris nulle part dans ce rapport.

**Version 3, retenue au verrou.** *« J'attends la lecture A ou C, avec `Pcal0` entre `Pcal` et `D`, plus
près de `Pcal`. Je n'ai PAS d'argument structurel pour la soutenir. […] Ce qui reste est plus faible :
λ vaut 0,003 sur un terme secondaire, là où la perte principale est le Huber sur les observations ; et
tau est positif et croissant aux horizons longs pour les DEUX bras contraints, dont les priors diffèrent
d'un facteur 5 en handicap. C'est une attente d'ordre de grandeur, pas une démonstration. »*

**Elle est vérifiée, sur les trois points et sur les deux partitions** : la lecture est C ; `Pcal0` est
entre `Pcal` et `D` ; et il est plus près de `Pcal` (0,163 contre 0,300 point sur DEV, 0,170 contre 0,387
sur VALIDATION). Il faut dire aussitôt ce que cela vaut : une attente qui admettait deux lectures sur
quatre et dont la seule partie précise — « plus près de `Pcal` » — portait sur un partage entre 50 et
100 %, alors que la mesure donne 30 à 35 %. **`Pcal0` est plus près de `Pcal` en MARD, mais la part de
λ est inférieure à la moitié.** Les deux énoncés ne sont pas contradictoires ; ils ne mesurent pas la
même chose, et c'est le second qui décide de la lecture.

---

## 7. Ce que cette étape ne tranche pas

- **La coupe inverse n'est pas implémentable.** « `Pin` avec λ = 0,003 » exigerait d'ajouter un résidu
  physique à une tête qui a sept sorties et un seul retour, donc de changer l'architecture, et
  détruirait la propriété qui porte l'argument de l'étape 7 — poids nuls sur les 25 colonnes ⇒ `Pin`
  **est** `D` au bit près. Le partage mesuré ici l'est donc **du côté du couplage contraint**. Rien
  n'établit que λ pèse la même fraction sous le couplage informatif.
- **Le partage est une décomposition linéaire d'un effet qui n'a aucune raison d'être additif.** Les
  deux parts somment à 1 par construction, pas par mesure. La quantité réellement mesurée est l'unique
  nombre `MARD_Pcal0`, et tout le reste en découle.
- **`Pcal0` perd encore à `D`.** Retirer λ réduit la perte longue de moitié environ et conserve le gain
  court, mais ne suffit pas à rendre le couplage contraint non inférieur. Ce que l'étape 7 obtenait avec
  `Pin` — gain aux sept horizons, plus de bascule — n'est pas atteint ici.
- **Les deux contrastes neufs ne passent pas le seuil conservateur.** Au critère de l'étape 5
  (|effet| ≥ 2 × plancher), `Pcal0` contre `D` et `Pcal0` contre `Pcal` sont tous deux NON MESURABLES
  sur les deux partitions. C'est le test t apparié qui porte le verdict, comme le verrou le prévoit, et
  il sépare les deux contrastes de zéro avec p ≤ 7,3e-04 ; mais le lecteur doit savoir que le plancher
  de bruit entre graines est du même ordre que les effets mesurés.
- **VALIDATION n'est pas un test indépendant.** C'est la **sixième ouverture du projet** — 3B, 3C,
  étape 5, 6C, étape 7, puis celle-ci — et elle a de plus été mesurée sans verdict en 6B, 6D et 6E.
  C'est une reproduction sur d'autres sujets. Une confirmation propre exigera `test.parquet`, scellé.

---

## 8. Écarts entre le mandat et le dépôt

| pièce | constat | décision |
|---|---|---|
| §1, ordre des graines | le mandat les donne triées ; l'ordre employé depuis 6C est 149, 263, 397, 541, 659, 787, 101, 647, 673, 727, 829, 983 | ordre du verrou conservé, sur accord du mandant ; sans conséquence, les tests sont appariés par graine |
| §11, durée | la médiane de `Pcal` en 6C vaut 2 535,0 s, soit **8,45 h** pour 12, et non 9 h | annoncé 8,45 h ; **mesuré 8,74 h** (31 463 s), soit 0,29 h de plus |
| §6, la prémisse | **deux versions fausses**, détaillées au §6 ci-dessus | §6 remplacé mot pour mot par le mandant avant la campagne ; les deux versions consignées au protocole et ici |
| §4.1, l'IC du partage | l'assistant proposait (ii) comme IC principal | **arbitrage du mandant contre cette proposition** : (i) porte le verdict, (ii) rapportée à côté. La mesure confirme l'arbitrage (§4.1) |
| §6 du mandat (numérotation) | l'assistant avait proposé une réparation de la prémisse | **également fausse**, et écartée par le mandant ; non reprise dans ce rapport |

Deux écarts se sont ajoutés en cours de route et sont consignés plutôt que corrigés en silence :

- **`f_campagne7b.py` a été écrit 42 secondes après les quatre verrous** (15:24:21 contre 15:23:39) et ne
  figure donc pas dans `code_sha256` du protocole, alors que c'est lui qui a conduit les douze
  entraînements. Consigné comme **ajout** dans `verrous\CORRECTIONS_APRES_VERROU_7B.json`, avec son
  empreinte et sa date, et classé `consigne` au gel. Le script de lancement ne fixe aucun élément du
  protocole : régime, graines, λ, bras et capacité viennent de `modeles7b.py` et `commun7b.py`,
  verrouillés tous deux et vérifiés inchangés. Le même écart s'était produit à l'étape 7 et y avait été
  consigné de la même façon.
- **Le recalcul indépendant a signalé 15 lignes hors tolérance à son premier passage**, toutes sur
  `(f) tau … | numerateur`, pire marge 1,996. Cause : `TAU_7B.csv` écrit `numerateur` comme
  `round(MARD_bras − MARD_D, 9)` tandis que le script le recalculait comme
  `round(MARD_bras, 9) − round(MARD_D, 9)` — un écart d'ordre des opérations pouvant atteindre 1e-9 pour
  une tolérance de 5,01e-10. Les colonnes `MARD`, elles, concordaient. La tolérance d'une colonne
  dérivée de colonnes déjà arrondies reçoit désormais le demi-pas de chaque entrée. C'est **la cinquième
  fois** que le piège de l'arrondi se présente dans ce projet (6B, 6C, 6E, étape 7), vu cette fois de
  l'autre côté. Le premier passage est consigné dans `sorties\RECALCUL_7B.json`, clé `premier_passage`.

---

## 9. Contrôles, empreintes, et ce qui reste scellé

### 9.1 Le gel, et ce qui a bougé ensuite

`VERROU_7B.json` = **`a61beb47b297303b…`**, posé avant l'ouverture de VALIDATION : **36 réseaux** figés
(24 repris de 6C, 12 entraînés ici), **31 fichiers de résultats sur DEV**, et tout le code en quatre
classes — **6 verrouillés, 0 corrigé, 1 consigné, 9 postérieurs**. Les scripts postérieurs n'analysent
que des poids déjà figés.

Après le gel, sept fichiers ont changé, et `m_ajouts_apres_gel7b.py` prouve que **les lignes DEV n'ont
pas bougé** dans chacun :

| fichier | lignes DEV au gel | total après | DEV |
|---|---|---|---|
| `PLACEBO_APPARIE_7B.csv` | 12 672 | 25 344 | **INCHANGÉ** |
| `CONTRASTES_7B.csv` | 48 | 96 | **INCHANGÉ** |
| `PROFIL_HORIZON_7B.csv` | 21 | 42 | **INCHANGÉ** |
| `TAU_7B.csv` | 32 | 64 | **INCHANGÉ** |
| `PARTAGE_LAMBDA_7B.json` | 101 entrées | — | **INCHANGÉ** |
| `sorties\PLANCHER_7B.json` | 24 planchers | — | **INCHANGÉ** |

Le septième, `sorties\TAU_CONTROLE_7B.csv`, passe de 16 à 32 lignes ; sa copie au gel n'avait pas été
prévue, mais c'est une table dont chaque valeur doit être nulle, et elle l'est : écart max **0,000e+00**
sur les 32 lignes, les 16 de DEV comprises. Aucun fichier disparu.

### 9.2 Le recalcul indépendant

`sorties\RECALCUL_7B.json` : chaîne entièrement distincte de celle de l'évaluation, sujet par sujet,
tolérance fixée à la décimale d'écriture et comparaison portée sur la **valeur brute**.

Six réseaux rejoués, deux par bras, MARD par sujet recalculé par une **boucle explicite** sans
`bincount` :

| bras, graine | boucle float64 | boucle + conversion de `metriques` |
|---|---|---|
| `D` 829 | 1,576e-08 | **0,000e+00** |
| `D` 983 | 1,214e-08 | **0,000e+00** |
| `Pcal` 541 | 2,344e-08 | **0,000e+00** |
| `Pcal` 727 | 3,141e-08 | **0,000e+00** |
| `Pcal0` 647 | 2,344e-08 | **0,000e+00** |
| `Pcal0` 983 | 2,344e-08 | **0,000e+00** |

La seconde variante reprend la conversion de `metriques` (`e = (pr - y).astype(float)`, soustraction en
float32 **puis** conversion) : elle tombe à zéro exactement, la première laisse 1e-8. La cause de l'écart
résiduel est donc cette conversion-là, et rien d'autre — le même constat qu'à l'étape 7, reproduit ici
sur un troisième bras.

**1 476 contrôles, 0 hors tolérance, pire marge 0,997** sur l'ensemble : les 48 + 48 lignes de contraste
des deux partitions, les 24 + 24 lignes `moyenne`, 30 coupes de placebo tirées avec une graine fixe, les
deux parts du partage avec leurs 2 × 24 valeurs par graine, et les 64 lignes de tau.

### 9.3 Chaque chiffre du rapport, relu dans son fichier

`sorties\CHIFFRES_RAPPORT_7B.json` : **395 chiffres vérifiés, 0 non conforme**. Chaque valeur écrite
ci-dessus a été cherchée dans son CSV ou son JSON et comparée sur la valeur brute, avec une tolérance
fixée à la décimale d'écriture **du rapport**, pas à celle du fichier. Les dix empreintes du §9.5 sont
vérifiées de la même façon.

### 9.4 Intégrité

`sorties\INTEGRITE_7B.json` : **COMPLÈTE**.

- `v3_core.py` (`e11f686f0221e0bc…`) et `v5_final.py` (`966b9a4411dbb3bb…`) identiques à leurs originales
  de ETAPES_1_2, **telles que le code les importe** : l'étape 7B n'a pas de copie locale, `modeles7b`
  charge v5 par `commun6c`, donc ce sont les fichiers de `6C\code` qui sont comparés.
- 36 / 36 réseaux intacts à `VERROU_7B`, dont 24 / 24 également à `VERROU_6C`.
- verrous de 6C : 8 fichiers, 5 / 5 cohérents ; verrous de l'étape 7 : 12 fichiers, 6 / 6 cohérents ;
  **aucun verrou `*_7B.*` chez eux**. L'incident de l'étape 7, où `verrou()` se refermait sur le `V` de
  6C, ne s'est pas répété : `verrou()` et `verifier()` sont redéfinies dans `commun7b.py` pour viser le
  `V` de l'étape 7B, elles impriment le chemin absolu de ce qu'elles écrivent, et
  `verrous_bien_places()` balaie dix dossiers à chaque script.
- verrous de l'étape 7B : 6 / 6 cohérents avec leurs `.sha256`.
- 6 livrables partagés relus : aucune colonne ni valeur suspecte, aucun identifiant de sujet.
- **0 fichier modifié hors du dossier de l'étape 7B** depuis le 2026-12-27 15:00.

### 9.5 Empreintes

| | sha-256 |
|---|---|
| `PROTOCOLE_7B.json` | `bf78428efc1454fc…` |
| `GRAINES_7B.json` | `3a19697185693f67…` |
| `CONTRASTES_PREVUS_7B.json` | `f2c2aa4c2be45314…` |
| `CAPACITE_7B.json` | `1dfef9192a891ef5…` |
| `CORRECTIONS_APRES_VERROU_7B.json` | `ed68e3c466fe4c63…` |
| `VERROU_7B.json` | `a61beb47b297303b…` |
| `modeles7b.py` | `0bd2a09b45809d16…` |
| `NORMES.json` | `678472786ff78a41…` |

### 9.6 Ce qui reste scellé

`test.parquet`, PEDAP, OhioT1DM et T1D-UOM : **aucune lecture, à aucun moment**. Les quatre noms
apparaissent dans les commentaires de `commun7b.py` et `modeles7b.py` ; aucun `Path` n'y mène.

---

## 10. En une phrase

Le terme de physique dans la perte explique **un tiers** de ce que le couplage contraint coûte aux
horizons longs — 35,14 % sur DEV [18,65 ; 51,63], 30,55 % sur VALIDATION [15,99 ; 45,11] —, son effet est
entièrement logé au-delà de 60 minutes et culmine à 60 minutes, il ne déplace pas la bascule et il ne
porte rien du gain court ; **les deux tiers restants tiennent à la façon dont le prior entre**, et c'est
cette part-là que l'étape 7 avait levée.
