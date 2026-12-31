# ÉTAPE 8 — PROPOSITION, AVANT TOUT VERROU

**Rien n'est verrouillé. DEV n'a pas été mesuré.** Ce document répond au §11 : le contrôle des chiffres,
l'implémentation, **le coût mesuré**, et les cinq points qui demandent votre arbitrage.

Fichiers écrits à ce stade, tous sous `T1D_V6_ETAPE_8\` : ce document, `code\{commun8, ukf8, serie8,
a_controle8, b_verifier8, c_sanite8}.py`, et `sorties\{CONTROLE_MANDAT_8, VERIFICATION_8, SANITE_8}.json`.
Aucun verrou, donc aucun fichier dans `verrous\`.

---

## 1. Contrôle du mandat — 26 pièces, **0 écart**

`sorties\CONTROLE_MANDAT_8.json`. Tous vos chiffres se retrouvent :

| pièce | annoncé | lu |
|---|---|---|
| §5 Φ à 5 min sur DEV | 2,106 | **2,1059** |
| §5 Φ à 10 min sur DEV | 4,203 | **4,2033** |
| §6 persistance 60-90-120 sur DEV | 25,828 | **25,827594** |
| §6 D 60-90-120 sur DEV | — | **20,329747** |
| dénominateur actuel de tau, 60-90-120 | — | **1,654253** (Φ 21,984 − D 20,329747) |
| §3 `SS` | [1, 1, 1, 0,10, 50, 50] | **identique**, et à l'octet près dans 3B, 3C et l'étape 5 |
| §3 TRAIN, origines | 885 890 | **885 890** |
| §4 DEV, origines | 853 279 | **853 279** |
| §4 points sigma | 17 | **17** = 2×8+1 |
| §1 `tauC` | — | **8,2237** |

**Une précision sur les comptes de TRAIN**, qui n'est pas un écart mais mérite d'être dite : 885 890 est
le nombre d'origines **retenues** (`retenu.npy`), celui qu'emploient les réseaux. `patients.pkl` en
stocke **1 620 981** ; le plafond de `d_plafond.py` ne s'applique qu'à TRAIN, DEV garde ses 853 279.
Et le découpage compte **696** sujets dans TRAIN, dont **691** ont au moins une origine.

### Ce que Φ fait exactement à l'origine, vérifié dans le code

Votre §Objet est exact, et plus précisément qu'il ne le dit. Dans `v5.initial_states` (lignes 196-199)
et `c_series.variables` (lignes 142-143) :

```python
back  = p["y"][idx[:, None] + np.array([-3, -2, -1, 0])]
slope = back @ np.array([-.06, -.02, .02, .06])
gp = np.clip(g + physical.K.tauC * slope, .1, 30.)
```

**Seul `gp0` vient de quatre points.** Les six états de cascade viennent de la récursion déterministe
`cascade5` sur **tout** l'historique déclaré, et le huitième (Gs) est la mesure elle-même. L'attaque du
rapporteur porte donc sur un seul des huit états — ce qui ne la rend pas inoffensive, puisque c'est
l'état dont dépend toute la trajectoire de Gp.

---

## 2. La coupe est propre, et c'est **prouvé à la précision machine**

Φ ne résout pas l'EDO par un intégrateur générique. Il fait, pour chacun des 24 pas :

```
rate_j = q[j,0] + q[j,1]      src_j = q[j,2]
Gp_{j+1} = exp(-rate_j)·Gp_j − expm1(-rate_j)·src_j/rate_j
```

où `q` vient d'une quadrature de Gauss-Legendre à 5 points de X et de Q2 sur l'intervalle, la cascade
étant propagée **exactement** par exponentielle de matrice, repas et bolus futurs **nuls**.

Comme cette quadrature est **linéaire** en l'état de cascade `z` et en le basal `u`, un pas se réduit à
trois produits scalaires avec des vecteurs précalculés une fois :

```
left = z·A_L + u·b_L     right = z·A_R + u·b_R     meal = z·A_M + u·b_M
rate = 5·sg + ki·(left+right)        src = 5·sg·Gref + km·meal
```

et le capteur de `v5.sensor_matrix` se lit comme une récurrence à un pas :
`Gs_{j+1} = ρ·Gs_j + (1−ρ−c)·Gp_j + c·Gp_{j+1}`.

**Preuve.** `b_verifier8.py` recompose les 24 pas de Φ par 24 appels au pas du filtre, sur **2 000
origines réelles de DEV**, et compare à `v5.prior_and_sensor` :

| | écart max |
|---|---|
| sur les 25 valeurs de Gp | **8,882e-15** (relatif 9,744e-16) |
| sur les 24 valeurs de Gs | **8,882e-15** |

Un pas du filtre **est** un pas de Φ, pas une approximation. La seule chose qui changera est l'état à
l'origine, comme votre §1 l'exige. Mêmes `theta` (le `theta_PCAL.npy` de 3C, au fichier près), même
EDO, même opérateur capteur relu et non réinventé, même propagation sur 24 pas, mêmes repas et bolus
futurs nuls.

### Les entrées par pas, reconstruites depuis `serie.npy`

Le filtre a besoin du basal, des bolus et des glucides à **chaque** pas de la fenêtre. Ils sont dans les
canaux 3, 4 et 5 de la série, en `log1p` et en float32. La convention d'indice est vérifiée en refaisant
`cascade5` depuis le début de la série et en comparant à `z.npy` aux origines, sur 6 sujets et 1 200
origines :

| état | S1 | S2 | I | X/κI | Q1/Ag | Q2/Ag |
|---|---|---|---|---|---|---|
| écart **relatif** | 2,19e-08 | 1,51e-08 | 1,85e-08 | 2,55e-08 | 1,04e-08 | 1,11e-08 |

C'est la précision du stockage float32 du `log1p`, pas une erreur de convention.

---

## 3. **Le coût : votre §4 part d'une prémisse qui ne tient pas**

Vous écrivez : « *853 279 origines sur DEV, 17 points sigma, une fenêtre de filtrage, puis 24 pas de
propagation. Cela peut représenter des milliards d'évaluations de l'EDO.* » Le compte d'évaluations est
juste. Mais **il n'y a pas d'évaluation d'EDO** : la dynamique est analytique, trois produits scalaires
de longueur 6 et deux exponentielles par point sigma et par pas. Mesuré :

| fenêtre | minutes | 20 000 origines | **DEV complet extrapolé** |
|---|---|---|---|
| 12 pas | 60 | 3,55 s | **0,04 h** |
| 24 pas | 120 | 6,47 s | **0,08 h** |
| 48 pas | 240 | 13,02 s | **0,15 h** |
| 96 pas | 480 | 25,17 s | **0,30 h** |
| **144 pas** | **720** | **37,09 s** | **0,44 h — 26 min** |
| 288 pas | 1 440 | 77,49 s | **0,92 h — 55 min** |

**Aucun sous-échantillon d'origines n'est nécessaire sur DEV**, même à la fenêtre de 288 pas que voient
les réseaux. Votre point 4(b) est sans objet. Le point 4(a) reste utile, et voici sa réponse.

### 3.1 La longueur de fenêtre : **144 pas (12 h)**

Vérification empirique demandée au §4(a), avec un **P0 diffus** (trace initiale ≈ 9 387) pour que la
trace **descende** vers son plateau au lieu d'y monter :

| fenêtre | 12 | 24 | 48 | 96 | **144** | 288 |
|---|---|---|---|---|---|---|
| trace finale de P | 560,97 | 145,55 | 16,99 | 10,949 | **10,927** | **10,927** |

La trace a cessé de décroître à partir de 96 pas, et elle est **identique à la sixième décimale** entre
144 et 288.

Et sur ce qui compte vraiment — l'état à l'origine, pas la covariance :

| comparaison | écart moyen | médian | p99 | max |
|---|---|---|---|---|
| Gp posterieur, W=12 contre W=24 | 0,00911 | 0,00458 | 0,06585 | 0,31161 |
| W=24 contre W=48 | 0,00946 | 0,00444 | 0,07820 | 0,24953 |
| W=48 contre W=96 | 0,00427 | 0,00144 | 0,04675 | 0,21205 |
| **W=144 contre W=288** | **0,00000** | **0,00000** | **0,00003** | **0,00015** |

Le Gp postérieur à 144 pas et à 288 pas diffèrent d'au plus **1,5e-04 mmol/L**. Je propose **W = 144**,
qui coûte 26 minutes sur DEV ; mais comme 288 n'en coûte que 55, je le ferai aussi si vous préférez que
le filtre voie exactement la fenêtre des réseaux — **dites-le, c'est une demi-heure**.

---

## 4. Deux défauts trouvés dans mon propre code, et consignés

Ils sont dans les docstrings de `ukf8.py`, pas seulement ici.

**(a) `P = Σ wc·d·dᵀ + Qd` ajoutait le vecteur Q à chaque *ligne* de P**, au lieu de sa diagonale. La
symétrie et la positivité étaient détruites. Symptôme : la trace passait de 19,5 à **2,6e6** en 288 pas,
Cholesky échouait à chaque pas (860 724 jitters pour 500 origines), et le filtre divergeait
silencieusement — exactement le cas que votre §5 demande de signaler. Corrigé en `+ np.diag(Qd)`. Après
correction : **0 jitter, 0 repli spectral, 0 état non fini** sur les six fenêtres.

**(b) La pondération « scaled UKF » α = 1e-3** donne λ = −7,999992 et donc wm[0] ≈ **−1e6**. La
reconstruction de P devenait indéfinie et la factorisation échouait dès le premier lot. Je propose
**α = 1, β = 2, κ = 0** : alors λ = 0, wm[0] = 0 et **tous les poids de covariance sont positifs**, donc
P est semi-définie positive **par construction** — la propriété qu'il faut sur 853 279 origines qu'on ne
surveillera pas une par une.

Forme numérique : **Joseph**, `P = (I−KH)·P·(I−KH)ᵀ + K·R·Kᵀ`, jamais `P − K·S·Kᵀ`. Symétrisation et
plancher spectral **relatif à la trace** en repli. Positivité imposée par écrêtage à ≥ 0 sur les points
sigma après propagation.

---

## 5. R, le bruit de mesure — **mesuré sur TRAIN, et il faut que vous tranchiez**

Votre §3 dit que R n'est pas un degré de liberté : « la variance du capteur CGM, estimée sur TRAIN ou
reprise d'une valeur déjà employée dans le projet ». **Aucune valeur de ce genre n'existe dans le
dépôt** — j'ai cherché ; le « bruit A » de 4B est un bootstrap de signes sur les résidus, pas un σ. Elle
est donc estimée sur TRAIN, sur 3 309 370 triplets de mesures valides consécutives tirés avec la graine
20261228, par la différence seconde (variance 6σ² sous bruit blanc) :

| estimateur | σ_CGM | **R** |
|---|---|---|
| MAD × 1,4826 / √6 — robuste aux repas et aux bolus, où la courbure est forte | 0,0336 mmol/L | **1,129e-03** |
| écart-type / √6 | 0,0950 mmol/L | 9,024e-03 |
| quantification 1 mg/dL | — | 2,568e-04 (négligeable) |

Un facteur 8 sépare les deux R. **Je propose la version MAD (R = 1,129e-03)** et je dois dire pourquoi
c'est discutable : ce que ce chiffre mesure est le bruit **haute fréquence** de la série telle que le
capteur la livre, or le capteur lisse déjà son propre signal. L'écart réel entre la CGM et le glucose
plasmatique est bien plus grand — un capteur courant annonce une MARD d'environ 9 %, soit ~0,8 mmol/L à
9 mmol/L. Mais dans **ce** modèle d'état, Gs **est** le signal du capteur, pas le plasma : l'écart
capteur-plasma est déjà porté par l'équation `(gp−gs)/tauC`. La variance pertinente pour l'innovation
est donc bien celle du bruit haute fréquence, et non la MARD du capteur. Je retiens la MAD, et je
rapporterai le résultat à R = 9,024e-03 **en un point de la grille**, déclaré d'avance, pour que la
sensibilité soit visible.

---

## 6. La grille de Q, à déclarer avant d'être lancée

Deux scalaires, comme votre §3 l'impose, mise à l'échelle de la cascade par `SS` :

```
sigma_G ∈ {0,075 ; 0,15 ; 0,30 ; 0,60 ; 1,20}   mmol/L par pas de 5 min   (Gp et Gs)
sigma_z ∈ {0,005 ; 0,010 ; 0,020 ; 0,040 ; 0,080}  avant mise à l'échelle par SS
```

Échelle logarithmique de raison 2, **25 points**, centrée sur le couple provisoire (0,30 ; 0,020).
Critère : **MARD par sujet sur la fenêtre 60-90-120**, **sur TRAIN seulement**, comme vous le demandez —
et je note que ce critère donne au filtre sa meilleure chance sur la grandeur même où nous le comparons,
ce qui est voulu.

**Sous-échantillon de TRAIN pour la grille, déclaré d'avance** : 100 000 origines sur les 885 890
retenues, tirage stratifié par sujet (part proportionnelle, au moins une origine par sujet), graine
20261228. Coût mesuré : ~3,1 min par point à W = 144, soit **≈ 1,3 h pour les 25 points**. La grille est
sur TRAIN ; DEV n'est évalué qu'une fois, au couple retenu.

---

## 7. Un résultat provisoire sur TRAIN — **pas le résultat**

Pour montrer que le filtre fait quelque chose de sensé avant de dépenser une grille dessus, il tourne au
couple provisoire (σ_G = 0,30 ; σ_z = 0,020), R = 1,129e-03, sur **20 000 origines de TRAIN** chez 690
sujets. **DEV n'est pas touché** : votre §5 est un contrôle d'après-réglage, et mesurer DEV maintenant
reviendrait à regarder le jeu de comparaison avant le verrou.

MARD par sujet, en pourcentage, mêmes origines et mêmes `theta` pour les deux :

| horizon | 5 | 10 | 15 | 30 | 60 | 90 | 120 |
|---|---|---|---|---|---|---|---|
| Φ | 2,1647 | 4,3171 | 6,4184 | **11,8951** | 19,2937 | 22,8235 | 24,9586 |
| **UKF, W = 144** | **1,9894** | **4,1806** | **6,3539** | 11,9366 | **19,2894** | **22,7931** | **24,9353** |
| gain | **+8,1 %** | **+3,2 %** | **+1,0 %** | −0,35 % | +0,02 % | +0,13 % | +0,09 % |

Le filtre déplace le Gp initial de **0,171 mmol/L** en moyenne. Trois choses à en dire, sans les
atténuer :

- **Le contrôle de validité du §5 va dans le bon sens** : l'UKF bat Φ à 5 et 10 minutes, nettement. Je
  ne le déclare pas passé pour autant — il porte sur DEV, après réglage, et il sera mesuré là.
- **À 30 minutes l'UKF est un peu moins bon que Φ** (11,9366 contre 11,8951). Au couple provisoire,
  donc peut-être un artefact de réglage ; à surveiller, et à rapporter tel quel s'il persiste.
- **Au-delà de 60 minutes, les deux sont à 0,1 % l'un de l'autre.** C'est le motif de votre lecture B, et
  la raison que vous en donnez — l'erreur longue vient des glucides et de l'insuline futurs, qu'aucun
  filtre ne devine — est exactement ce que ces chiffres montrent. Mais c'est TRAIN, et c'est provisoire.

---

## 8. Ce qui demande votre arbitrage

**8.1 L'ancrage du capteur.** Φ ancre la sortie sur `g0`, la mesure : `prior @ A + g0·rho`. L'UKF estime
Gs lui-même. Utiliser le Gs du filtre est la lecture honnête de « l'état à l'origine vient du filtre » ;
garder `g0` change une chose de moins. **Les deux sont mesurés, et l'écart est négligeable** : à 5 min
1,9894 contre 1,9842, et moins de 0,0002 point au-delà de 30 min. Je propose **le Gs du filtre**, avec la
variante `g0` rapportée à côté. Si vous préférez l'inverse, cela ne change aucun chiffre au-delà du
deuxième horizon.

**8.2 La longueur de fenêtre.** 144 pas (26 min sur DEV) ou 288 pas (55 min), identiques à 1,5e-04 mmol/L
près sur le Gp postérieur. Je propose **144**.

**8.3 R.** 1,129e-03 (MAD) ou 9,024e-03 (écart-type), avec l'argument du §5 ci-dessus. Je propose la
**MAD**, et la seconde rapportée en un point.

**8.4 Le sous-échantillon de la grille.** 100 000 origines de TRAIN, stratifiées, graine 20261228. Si
vous voulez la grille sur TRAIN complet, c'est ~11 h — faisable en une nuit, mais je ne le propose pas :
le critère est une moyenne par sujet sur 690 sujets, et 100 000 origines en donnent déjà ~145 par sujet.

**8.5 Ce que je ne ferai pas sans votre accord.** VALIDATION reste fermée, sans condition : il n'y a dans
`commun8.py` aucun verrou qui l'ouvre, contrairement à 7B. Si le résultat sur DEV est ambigu, je vous
écrirai et j'attendrai. Ce serait la **septième** ouverture.

---

## 9. Ce que je lancerai, dans l'ordre, sur votre accord

1. `d_verrous8.py` — `REGLAGE_PREVU_8.json` (la grille, le critère, le sous-échantillon, R, P0, Q0, α/β/κ,
   la fenêtre), `CONTRASTES_PREVUS_8.json` (les 4 contrastes et les 4 lectures du §7, avec le code de la
   règle de décision), `PROTOCOLE_8.json`. **Sous `T1D_V6_ETAPE_8\verrous`, chemin absolu imprimé**, et
   `verrous_bien_places()` vérifié.
2. `e_grille8.py` — les 25 points sur le sous-échantillon de TRAIN. ≈ 1,3 h. → `REGLAGE_Q_8.json`.
3. `f_ukf_dev8.py` — l'UKF au couple retenu sur **DEV complet**, 853 279 origines. ≈ 26 min.
   → `RESULTATS_UKF_8.csv`, `DIAGNOSTIC_FILTRE_8.json`.
4. **Le contrôle de validité du §5, avant tout verdict long.** S'il échoue, j'arrête et je vous le dis.
5. `g_contrastes8.py` — les 4 contrastes, bootstrap apparié par sujet 5 000 tirages pour 1 et 3, test t
   sur les 12 différences appariées pour 2, et la sensibilité de tau pour 4, les deux dénominateurs
   imprimés côte à côte. → `CONTRASTES_8.csv`, `TAU_SENSIBILITE_8.csv`.
6. `VERROU_8.json`, puis recalcul indépendant sujet par sujet, intégrité, rapport.

`test.parquet`, PEDAP, OhioT1DM et T1D-UOM **restent scellés**. Aucune lecture, à aucun moment. Aucun
paquet installé : l'UKF fait 120 lignes de numpy dans `ukf8.py`.
