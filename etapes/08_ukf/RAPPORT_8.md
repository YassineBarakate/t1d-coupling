# RAPPORT — ÉTAPE 8 : UKF, l'alternative classique à l'estimation d'état

**Partition mesurée : DEV uniquement. VALIDATION n'a pas été ouverte.**
Date : 2026-12-28. Verrous : `REGLAGE_PREVU_8`, `CONTRASTES_PREVUS_8`, `PROTOCOLE_8` (prévision,
posés à 14:41 avant tout balayage), `VERROU_8` (clôture).
Toutes les tables de ce rapport sont produites par `code\i_tables8.py` et déposées dans
`sorties\TABLES_8.md` ; aucun chiffre n'y est recopié à la main.

---

## 1. Ce que l'étape répond, et la portée exacte de l'attaque

L'attaque à fermer : « votre prior est artificiellement faible, et toute la prémisse de l'article
repose sur une initialisation à quatre points. » La réponse est un UKF à huit états qui estime l'état
à l'origine depuis **toute** la fenêtre d'observation, puis propage exactement la même dynamique que
Φ, avec les mêmes `theta`, le même opérateur capteur, les mêmes 24 pas et les mêmes hypothèses sur
les repas et bolus futurs.

**La prémisse de l'attaque est plus étroite que son énoncé, et il faut le dire avant de produire le
moindre chiffre.** Sur les huit états de Φ, un seul vient de quatre points :

- `gp0` : extrapolation des quatre dernières mesures CGM — `pente = y[k-3:k+1] @ [-.06,-.02,.02,.06]`
  puis `gp0 = clip(y[k] + tauC·pente, .1, 30)` (`c_series.variables` l. 142-143,
  `v5.initial_states` l. 196-199) ;
- les **six** états de cascade (S1, S2, I, X/kI, Q1/Ag, Q2/Ag) : récursion déterministe `cascade5`
  sur **tout l'historique déclaré** du sujet, pas sur quatre points ;
- `Gs` : la mesure elle-même.

L'attaque porte donc sur **un état sur huit**. Ce rapport mesure ce que l'estimation optimale de ces
huit états change, et le mesure sans rien concéder sur le réglage du filtre.

---

## 2. Écarts entre le mandat et le dépôt

**(a) Le §4(b) du mandat tombe.** Le mandat prévoyait « des milliards d'évaluations de l'EDO ». Il
n'y en a aucune : la dynamique de Φ est **analytique**. Le pas de Gp est
`Gp_{j+1} = exp(−rate_j)·Gp_j − expm1(−rate_j)·src_j/rate_j`, la cascade est résolue en forme fermée
par exponentielle de matrice sur 5 minutes, et le capteur est l'opérateur affine
`Gs_{j+1} = ρ·Gs_j + (1−ρ−c)·Gp_j + c·Gp_{j+1}`. Le mandant a reconnu cette erreur de prémisse ;
elle est consignée ici comme le mandat le demandait. Conséquence pratique : le coût du filtre tient
en quelques dizaines de microsecondes par origine, et la campagne complète sur DEV a pris 96 minutes
pour 853 279 origines sur une fenêtre de 288 pas.

**(b) Les huit chiffres de référence du mandat sont exacts.** `sorties\CONTROLE_MANDAT_8.json` :
**26 pièces vérifiées, 0 écart, verdict CONFORME**. Φ vaut 2,1059 à 5 min et 4,2033 à 10 min sur DEV
(mandat : 2,106 et 4,203) ; l'écart Φ → D sur 60-90-120 vaut **1,654253** point (mandat : 1,654) ;
1,17 % de cet écart vaut 0,019355 point. C'est la première fois dans la série que tous les chiffres
d'un mandat se vérifient.

Une précision sur ce dénominateur, pour qu'on ne lise pas une incohérence là où il n'y en a pas : il
vaut **1,654253** quand on le calcule depuis les MARD publiées de `TABLEAU_HORIZONS` (arrondies à
quatre décimales) et **1,654224** quand on le recalcule depuis les MARD par sujet. L'écart, 2,9e-05
point, est celui de l'arrondi de publication. Le §2 cite la première valeur parce qu'elle sert à
vérifier le mandat ; les §8 et 9 citent la seconde parce qu'elle sert à calculer. Les deux sont dans
les livrables, et aucune conclusion ne dépend du choix.

**(c) Trois écarts à la lettre des verrous**, tous sur la règle d'extension de grille, tous
documentés code avant / code après dans `CORRECTIONS_APRES_VERROU_8.json` : voir le §5. Les sept
fichiers dont l'empreinte figure au verrou sont restés intacts (`fichiers_du_verrou_intacts: true`).

---

## 3. Le filtre

- **État** : les huit mêmes que Φ, dans le même ordre, `(Gp, S1, S2, I, X/kI, Q1/Ag, Q2/Ag, Gs)`.
- **Propagation** : `pas_phi`, c'est-à-dire exactement le pas de Φ, appliqué à chaque point sigma.
- **Mesure** : `Gs`, scalaire, une mise à jour par pas où la mesure existe.
- **Points sigma** : 17, avec `alpha = 1`, `beta = 2`, `kappa = 0`, donc `lambda = 0`,
  `wm[0] = 0` et **tous les poids de covariance positifs**. Le réglage `alpha = 1e-3` de la
  littérature donnait `lambda = −7,999992`, donc `wm[0] ≈ −1e6` et une covariance indéfinie ; il a
  été écarté pour cette raison, mesurée et non supposée.
- **Mise à jour** : forme de Joseph.
- **Contrainte** : les points sigma sont projetés sur l'orthant positif avant propagation. Le §10
  rapporte ce que cette contrainte coûte et ce qu'elle rapporte, et le résultat principal n'a pas
  été décidé d'avance.
- **Q** : diagonale, **deux scalaires** seulement — `sigma_G` sur Gp et Gs, `sigma_z` sur les six
  états de cascade mis à l'échelle par `SS = [1, 1, 1, .10, 50, 50]` (le vecteur de 3B, identique à
  l'octet près dans 3B, 3C, l'étape 5 et `STATE_SCALE` de `data_g2.py`).
- **R** : scalaire, estimé sur TRAIN par deux estimateurs également fondés — MAD (1,129e-03) et
  écart-type (9,024e-03) —, puis étendu au plancher de quantification du capteur (voir §5).
- **P0** : diffuse, `[25, (2·SS)², 25]`.
- **Aucun paquet installé** : le filtre est écrit dans `code\ukf8.py`, 13,5 ko, sans `filterpy` ni
  rien d'autre.

### Identité avec Φ, prouvée et non affirmée

| preuve | mesure | fichier |
|---|---|---|
| un pas du filtre **est** le pas de Φ (2 000 origines, 24 pas recomposés contre `v5.prior_and_sensor`) | écart **8,88e-15** mmol/L sur Gp et sur Gs, pour un Gp max de 20,56 | `VERIFICATION_8.json`, preuve 1 |
| les entrées par pas reproduisent `cascade5` aux origines (6 sujets) | écart max **2,99e-05** sur Q1/Ag pour une amplitude de 33,3 ; 4,95e-08 sur I | `VERIFICATION_8.json`, preuve 2 |
| la dynamique analytique **est** `official_rhs` intégrée (DOP853, rtol 1e-11, atol 1e-12, 120 min) | écart max **3,460e-04** mmol/L sur Gp, médian 3,866e-05 | `RECALCUL_8.json`, (b) |

La troisième ligne appelle une mise au point, parce que sa première version était fausse : voir §12.

### L'unité du basal, et d'où vient le facteur 60

Le facteur de conversion du basal avait d'abord été établi en balayant le contrôle DOP853, ce qui est
une identification mais pas une preuve : un contrôle qui ne s'accorde qu'après qu'on a choisi sa propre
conversion vaut moins qu'un contrôle qui s'accorde d'emblée. Le facteur est en réalité **inscrit dans
le code du modèle**, et la chaîne tient en cinq lignes :

### T14 — L'unité du basal, sur le chemin du modèle

| fichier:ligne | code | ce que la ligne fixe |
|---|---|---|
| `c_series.py:68` | `bk = np.where(i >= 0, b[np.maximum(i, 0)], 0.)` | bk : forward-fill du basal declare, une valeur par pas de 5 min |
| `c_series.py:48` | `w[:] = Z[k]; w[0] += B[k]; w[4] += nu * C[k]; Z[k + 1] = Phi @ w + Gam * (b[k] / 5.)` | cascade5 : u = bk / 5 entre par Gam |
| `c_series.py:145` | `u=(bk[k - 1] / 5).astype(np.float32), gp0=gp0.astype(np.float32),` | la ligne notee par le mandant : u = bk[k-1] / 5, rangee dans le jeu de donnees |
| `v3_core.py:155` | `M=np.zeros((7,7)); M[:6,:6]=cascade_matrix(k); M[0,6]=1.` | operators : M[0,6] = 1. — u entre dans S1 sans facteur, donc u est en U/min |
| `v3_core.py:175` | `u/60-S1/k.tauI,(S1-S2)/k.tauI,-Q1/k.tauG,` | official_rhs : dS1/dt = u/60 - S1/tauI — official_rhs attend un debit en U/h |

| facteur testé | écart max sur les six états de cascade |
|---|---|
| u_edo = 60 × u_cascade | 5.329e-15 — **accord** |
| u_edo = 12 × u_cascade | 1.325e+00 |
| u_edo = 5 × u_cascade | 1.518e+00 |
| u_edo = 1 × u_cascade | 1.628e+00 |

`bk` médian sur 40 sujets de TRAIN : **0.0833**, soit u_edo = 1.0000 U/h et **24.0 U/jour** de basal. Lu comme un débit horaire, `bk` donnerait 2.0 U/jour.

`operators` augmente la matrice de cascade d'une ligne `M[0,6] = 1.`, donc l'état augmenté intègre
`dS1/dt = −S1/tauI + 1·u` : **u entre dans S1 sans aucun facteur, c'est un débit en U par minute**.
`official_rhs`, lui, écrit `dS1/dt = u/60 − S1/tauI` : **il attend un débit en U par heure**. Les deux
désignent la même grandeur dans deux unités, et `u_edo = 60·u_cascade` est la conversion entre elles,
pas un réglage. La vérification le confirme sur le chemin du modèle lui-même — un pas de `cascade5`
contre `official_rhs` intégré par DOP853 — et non sur le contrôle : seul le facteur 60 donne
l'exactitude machine, les autres se trompent de plus d'une unité d'état.

**La ligne notée par le mandant n'est pas une convention concurrente.** `u = bk[k-1]/5`
(`c_series.py:145`) est la même expression que celle de `cascade5` (`c_series.py:48`) : c'est l'entrée
de l'opérateur, pas une seconde convention. Rien ne se compense.

**Ce que cela dit de l'unité de `bk`, et qui mérite d'être posé.** Puisque `u_edo = 60·bk/5 = 12·bk`, le
modèle traite `bk` comme une **dose par pas de 5 minutes**, et non comme un débit horaire. La mesure
tranche : `bk` médian sur 40 sujets de TRAIN vaut **0,0833**, soit exactement 1/12, donc `u_edo = 1,0000`
U/h et **24,0 U/jour** de basal — plausible pour un adulte type 1. Lu comme un débit horaire, `bk`
donnerait 2,0 U/jour, ce qui ne l'est pas. La convention du code est donc cohérente avec les données.
Cela ne change rien au contraste de l'étape 8 — l'UKF et Φ emploient le même code, donc la même
convention — mais le point est consigné pour l'article.

---

## 4. Fenêtre d'observation : le réglage à 144 pas, la mesure à 288

Le réglage a été fait sur une fenêtre de 144 pas (12 h) et la mesure sur 288 (24 h), ce que le
mandant avait approuvé à condition de vérifier que le classement ne s'en trouve pas changé.
`sorties\CONTROLE_FENETRE_8.json`, sur 20 000 origines de 690 sujets, graine 20261229, les cinq
meilleurs points de l'étage 3 : **même tête de classement : true, même ordre complet : true**,
verdict `CLASSEMENT STABLE`.

Le contrôle dit plus que ce qui était demandé : l'écart maximal entre MARD_long à 144 et à 288 pas
vaut **7e-06 point**, et 1e-06 à 5 minutes. Doubler la fenêtre ne change ni le classement ni les
MARD elles-mêmes, pour un coût qui double (29,5 s → 58,5 s par point de grille). La trace de la
covariance le confirme : 9465,86 à l'entrée, **468,66 à mi-fenêtre**, 467,21 à la fin — l'estimée
est convergée bien avant 144 pas. `SANITE_8.json` mesurait déjà la même chose sur l'état lui-même :
écart moyen entre 144 et 288 pas de **3e-06** mmol/L sur Gp, contre 9,1e-03 entre 12 et 24 pas.

**C'est un résultat à verser au dossier de l'attaque** : si l'estimation d'état était bornée par la
longueur de la fenêtre, 288 pas vaudraient mieux que 144. Ce n'est pas le cas.

### Une réserve, posée par nous

Le haut de la grille est un **plateau**. Sur le sous-échantillon de 20 000 origines du contrôle de
fenêtre, la tête est `(0,075 ; 0,08 ; 2,568e-04)` à 22,191469 et le point retenu n'est que second à
22,196274 ; sur les 100 000 origines du protocole, l'ordre s'inverse (22,157907 contre 22,161112), et
les rangs des cinq points ne coïncident pas entre les deux échantillons. L'étendue des cinq meilleurs
vaut 0,0156 point sur 20 000 et 0,0195 sur 100 000. Le point retenu reste celui du protocole
verrouillé ; mais l'ordre **à l'intérieur** du plateau n'est pas résolu à cette résolution. Reporté
sur la part comblée, ce flou vaut ±0,0195 / 1,654224 ≈ **±0,012**, soit l'ordre de grandeur de f
lui-même, et deux ordres sous ce que la lecture C exigerait.

---

## 5. Le réglage de Q et R : trois étages, et une règle épuisée

Le verrou impose qu'un point retenu touchant un bord de grille ne soit pas un optimum mais une limite,
et que la grille soit étendue d'un cran dans cette direction. La règle a été appliquée **trois fois**,
jusqu'à épuisement.

### T6 — La règle de bord, étage par étage

| étage | points | calculés | σ_z | R | retenu (σ_G ; σ_z ; R) | MARD_long | bords de grille | contrôle de reprise |
|---|---|---|---|---|---|---|---|---|
| 1 | 50 | 50 | 0.005–0.08 | 1.129e-03–9.024e-03 | 0.15 ; 0.08 ; 1.1290e-03 | 22.180570 | sigma_z haut, R bas | — |
| 2 | 90 | 41 | 0.005–0.16 | 2.568e-04–9.024e-03 | 0.15 ; 0.16 ; 2.5676e-04 | 22.157907 | sigma_z haut | écart max 0.000e+00 |
| 3 | 105 | 16 | 0.005–0.32 | 2.568e-04–9.024e-03 | 0.15 ; 0.16 ; 2.5676e-04 | 22.157907 | aucun | écart max 0.000e+00 |

Dégradation de MARD_long au-delà de σ_z = 0,16, par niveau de R : 2.567600e-04 → +0.178274, 1.129000e-03 → +0.176731, 9.024000e-03 → +0.169991.

**L'axe R, et la condition posée avant de voir le chiffre.** Le mandant a fixé une règle de décision
avant la mesure : mesurer l'écart de MARD_long entre les deux niveaux de R au couple retenu, et
n'étendre R que si cet écart atteint 0,08 point. Mesure : **22,180570** à R = 1,129e-03 contre
**22,306745** à 9,024e-03, soit un écart de **0,126175 point ≥ 0,08**. R est donc matériel, et il a
été étendu **une fois**, au plancher de quantification du capteur `(1 mg/dL)²/12 = 2,5676e-04`
(avec 1 mmol/L = 18,0156 mg/dL), et pas plus bas. La règle du verrou aurait divisé par 8, soit
1,411e-04 : c'est **sous** le plancher, où R affirmerait que la mesure est plus précise que le nombre
que le capteur écrit. Le plancher n'est qu'à 4,3996× sous la MAD : le pas de 8 saute par-dessus, et ce
dernier pas est donc **tronqué par une borne physique**. À l'étage 3, R étant déjà au plancher, il n'a
pas été étendu une seconde fois.

**L'axe σ_z, lui, est un vrai bord de grille**, et la règle s'y applique pleinement. Elle s'est
arrêtée d'elle-même : au-delà de σ_z = 0,16, MARD_long **remonte** aux trois niveaux de R
(+0,178274, +0,176731, +0,169991), et le meilleur point à σ_z = 0,32 tombe au rang 33 sur 105.
L'optimum est intérieur sur cet axe.

**Le point retenu : σ_G = 0,15 ; σ_z = 0,16 ; R = 2,5676e-04**, MARD_long 22,157907 sur le
sous-échantillon de 100 000 origines de TRAIN. Le seul bord qu'il touche est `R bas`, qui est la
borne physique. Verdict inscrit au verrou :
*« règle de bord ÉPUISÉE : le point retenu n'est plus à aucun bord de grille ; le seul bord restant
est la borne physique de R. »*

**La reprise des points déjà calculés est exacte.** Chaque étage réutilise les points de l'étage
précédent (même sous-échantillon, même graine, même découpage en lots) et rejoue l'un d'eux en
contrôle : **écart maximal 0,000e+00** aux deux étages, sur les neuf grandeurs comparées. Sans cela,
les trois étages auraient coûté 5,2 h au lieu de 3,4 h (173,7 + 131,1 + 39,7 min).

**Un réglage qui ne nous arrange pas.** À σ_z = 0,32, MARD_5 (1,911007) et MARD_30 (11,632439)
continuent de **s'améliorer** pendant que MARD_long se dégrade. Le critère verrouillé étant la
fenêtre longue, le filtre mesuré ci-dessous n'est pas réglé pour les horizons courts, qui sont
précisément ceux où le §5 du mandat l'attendait. C'est l'inverse d'un réglage complaisant.

---

## 6. Le contrôle de validité du §5 : PASSÉ

Le mandat posait une condition d'arrêt : si l'UKF ne bat pas Φ à 5 et 10 minutes, le filtre est mal
implémenté ou mal réglé, et il faut s'arrêter avant de rapporter quoi que ce soit aux horizons longs.

| variante | MARD 5 min (seuil 2,1059) | MARD 10 min (seuil 4,2033) | verdict |
|---|---|---|---|
| **UKF** (principal) | **1,880515** | **3,939264** | passe |
| UKF, ancrage g0 | 1,876772 | 3,937374 | passe |
| UKF libre | 1,857157 | 3,886975 | passe |
| UKF libre, ancrage g0 | 1,853812 | 3,885320 | passe |

Les quatre passent. Le contrôle est évalué dans `f_ukf_dev8.py` avant tout verdict long, et le script
s'arrête sur `SystemExit(2)` s'il échoue.

---

## 7. Résultats sur DEV

### T1 — MARD par horizon sur DEV, en %

| horizon | Φ | UKF | UKF (ancrage g0) | UKF libre | UKF libre (g0) |
|---|---|---|---|---|---|
| 5 | 2.105919 | 1.880515 | 1.876772 | 1.857157 | 1.853812 |
| 10 | 4.203284 | 3.939264 | 3.937374 | 3.886975 | 3.885320 |
| 15 | 6.280589 | 6.026228 | 6.025306 | 5.946786 | 5.945996 |
| 30 | 11.677857 | 11.387631 | 11.387514 | 11.264107 | 11.264012 |
| 60 | 18.796117 | 18.542145 | 18.542143 | 18.513880 | 18.513879 |
| 90 | 22.530715 | 22.439902 | 22.439902 | 22.532702 | 22.532702 |
| 120 | 24.625083 | 24.635602 | 24.635602 | 24.770894 | 24.770894 |
| 60-90-120 | 21.983971 | 21.872550 | 21.872549 | 21.939159 | 21.939158 |

77 sujets, 853279 origines, fenêtre 288 pas. « libre » = sans la contrainte de positivité sur les points sigma ; « g0 » = Gs ancré sur la mesure à l'origine au lieu du Gs du filtre.

### T2 — UKF contre Φ : ce que l'estimation d'état apporte

| horizon | MARD UKF | MARD référence | gain relatif % | IC95 | sujets améliorés % | lecture |
|---|---|---|---|---|---|---|
| 5 | 1.880515 | 2.105919 | +10.703 | [+9.416 ; +11.954] | 98.70 | BENEFICE |
| 10 | 3.939264 | 4.203284 | +6.281 | [+5.213 ; +7.261] | 90.91 | BENEFICE |
| 15 | 6.026228 | 6.280589 | +4.050 | [+3.131 ; +4.882] | 84.42 | BENEFICE |
| 30 | 11.387631 | 11.677857 | +2.485 | [+1.486 ; +3.292] | 81.82 | BENEFICE |
| 60 | 18.542145 | 18.796117 | +1.351 | [-0.012 ; +2.293] | 79.22 | INDETERMINE |
| 90 | 22.439902 | 22.530715 | +0.403 | [-1.139 ; +1.406] | 68.83 | INDETERMINE |
| 120 | 24.635602 | 24.625083 | -0.043 | [-1.611 ; +0.957] | 63.64 | INDETERMINE |
| 60-90-120 | 21.872550 | 21.983971 | +0.507 | [-1.001 ; +1.481] | 68.83 | INDETERMINE |

### T3 — UKF contre le réseau D

| horizon | MARD UKF | MARD référence | gain relatif % | IC95 | sujets améliorés % | lecture |
|---|---|---|---|---|---|---|
| 5 | 1.880515 | 2.032236 | +7.466 | [+1.968 ; +14.982] | 63.64 | BENEFICE |
| 10 | 3.939264 | 3.856552 | -2.145 | [-6.438 ; +3.919] | 23.38 | INDETERMINE |
| 15 | 6.026228 | 5.685377 | -5.995 | [-8.913 ; -1.945] | 10.39 | PERTE |
| 30 | 11.387631 | 10.390267 | -9.599 | [-11.326 ; -7.614] | 2.60 | PERTE |
| 60 | 18.542145 | 16.991279 | -9.127 | [-10.841 ; -7.506] | 3.90 | PERTE |
| 90 | 22.439902 | 20.864128 | -7.553 | [-9.439 ; -5.804] | 6.49 | PERTE |
| 120 | 24.635602 | 23.133834 | -6.492 | [-8.412 ; -4.843] | 6.49 | PERTE |
| 60-90-120 | 21.872550 | 20.329747 | -7.589 | [-9.422 ; -5.944] | 6.49 | PERTE |

### T5 — UKF contre la persistance (contrôle de santé)

| horizon | MARD UKF | MARD référence | gain relatif % | IC95 | sujets améliorés % | lecture |
|---|---|---|---|---|---|---|
| 5 | 1.880515 | 2.770005 | +32.111 | [+30.330 ; +33.774] | 100.00 | BENEFICE |
| 10 | 3.939264 | 5.219320 | +24.525 | [+23.341 ; +25.631] | 100.00 | BENEFICE |
| 15 | 6.026228 | 7.461242 | +19.233 | [+18.317 ; +20.116] | 100.00 | BENEFICE |
| 30 | 11.387631 | 13.068729 | +12.864 | [+11.892 ; +13.705] | 98.70 | BENEFICE |
| 60 | 18.542145 | 21.123134 | +12.219 | [+10.935 ; +13.231] | 98.70 | BENEFICE |
| 90 | 22.439902 | 26.335068 | +14.791 | [+13.314 ; +15.951] | 98.70 | BENEFICE |
| 120 | 24.635602 | 30.024579 | +17.949 | [+16.394 ; +19.205] | 98.70 | BENEFICE |
| 60-90-120 | 21.872550 | 25.827594 | +15.313 | [+13.883 ; +16.453] | 98.70 | BENEFICE |

**Lecture.** Le filtre améliore Φ **franchement et significativement aux horizons courts** — +10,70 %
à 5 min avec 98,70 % des sujets améliorés, +6,28 % à 10 min, +4,05 % à 15 min, +2,49 % à 30 min, tous
avec un IC95 strictement positif. Puis le gain s'éteint : indéterminé à 60 et 90 min, et **négatif à
120 min** (−0,043 %, IC95 [−1,611 ; +0,957]). Sur la fenêtre 60-90-120, le gain vaut +0,507 % et son
IC95 **enjambe zéro** : INDÉTERMINÉ, alors même que 68,83 % des sujets sont améliorés.

C'est exactement la forme attendue si le handicap du prior aux horizons longs n'est pas un problème
d'estimation d'état : mieux connaître l'état à l'origine aide à prévoir dans dix minutes, et n'aide
plus à prévoir dans deux heures.

**Un résultat qui n'était pas demandé : à 5 minutes, l'UKF bat le réseau D** (+7,466 %, IC95
[+1,968 ; +14,982], 10 graines de D sur 12 défavorables au réseau). Aux autres horizons, D reprend
l'avantage, et de 6 à 10 %.

**Mais à 5 minutes, Pcal bat encore l'UKF** : 1,804921 contre 1,880515, soit **4,0 %** de mieux pour le
réseau couplé au prior. Le classement à cet horizon est donc Pcal, puis l'UKF, puis D : le couplage
réseau-prior fait mieux que le filtrage mécaniste seul, qui fait lui-même mieux que le réseau seul.

---

## 8. La part comblée — le chiffre qui ferme l'attaque

```
f = (MARD_Φ − MARD_UKF) / (MARD_Φ − MARD_D)   sur 60-90-120
  = (21,983971 − 21,872550) / (21,983971 − 20,329747)
  = 0,111422 / 1,654224 = 0,067356
```

**f = 6,736 %, IC95 [−13,465 % ; +19,025 %], borne haute à 0,7098 du seuil 0,90.** C'est ainsi que f
s'écrit dans ce rapport, et il ne s'y écrit jamais autrement : l'estimation ponctuelle seule serait
trompeuse.

### T11 — La part comblée f et son intervalle de confiance

| variante | f | IC95 de f | enjambe zéro | Φ − UKF, en points | IC95 de la différence | distance de la borne haute à 0,90 |
|---|---|---|---|---|---|---|
| contrainte active (principale) | 6.736 % | [-13.465 ; +19.025] % | oui | +0.111422 | [-0.218960 ; +0.326710] | 0.7098 |
| sans contrainte | 2.709 % | [-10.544 ; +13.194] % | oui | +0.044813 | [-0.165301 ; +0.221905] | 0.7681 |

Bootstrap apparié par sujet, 77 sujets tirés avec remise, 5000 tirages, graine 20261225 — la matrice d'indices des contrastes verrouillés de l'étape 8. Dénominateur (Φ − D) : point 1.654224, IC95 [1.351027 ; 1.944691], minimum sur les tirages **1.013470**, tirages non positifs **0**.

**Contrôle à réponse connue.** À dénominateur tenu fixe à 1.654253, la transposition de l'IC du gain donne f ∈ [-0.1324 ; +0.1975] contre [-0.133 ; +0.197] annoncé : écart de 0.0006 et 0.0005, **accord**. Laisser varier le dénominateur ne déplace les bornes que de +0.0023 et +0.0072 : sa variabilité pèse peu.

**Sensibilité aux graines.** f recalculé avec D pris à chacune de ses douze moyennes par graine : étendue **0.025652**, contre ±0,006 attendu. L'explication est dans MARD_long(D), dont l'étendue sur douze graines vaut 0.5681 point pour un écart-type de 0.1470 — soit 3,9 écarts-types. Avec l'écart-type au lieu de l'étendue, on retrouve 0,0060, exactement la valeur attendue.

**Lecture B** (0 < f < 0,90), celle que le mandant attendait : l'UKF est entre Φ et D, encore moins bon
que D. Le démenti que le mandant s'était fixé — un UKF comblant plus de la moitié de l'écart — **ne
s'est pas produit** : la borne haute de l'IC95 vaut 0,1903, soit moins de la moitié du seuil de démenti.

**L'intervalle enjambe zéro, et il faut le dire.** Le numérateur de f est le gain UKF contre Φ sur
60-90-120, que le bootstrap déclare INDÉTERMINÉ ; f hérite de cette indétermination. La différence
Φ − UKF, grandeur simple et toujours bien définie, vaut **+0,111422 point, IC95
[−0,218960 ; +0,326710]** : elle enjambe zéro elle aussi. **La frontière entre les lectures A et B
n'est donc pas tranchée par les données.** Cela ne change rien à la conclusion : A et B disent la même
chose — le filtre ne remplace pas le réseau — et c'est la distance de la borne haute au seuil 0,90 de
la lecture C qui porte le résultat, pas le signe de f.

**Le piège du dénominateur, celui de l'étape 7B.** Un rapport dont le dénominateur peut s'annuler n'a
pas d'intervalle de percentiles interprétable. Le compte est donc rapporté et non masqué : sur les
5 000 tirages, **aucun** n'a (Φ* − D*) ≤ 0, et le minimum du dénominateur vaut **1,013470**. Le piège
ne se matérialise pas ici ; l'intervalle de percentiles est légitime. L'intervalle de la différence
est donné quand même, puisqu'il reste défini quoi qu'il arrive au dénominateur.

**Le contrôle à réponse connue est passé.** À dénominateur tenu fixe à 1,654253, la transposition de
l'IC du gain donne f ∈ [−0,1324 ; +0,1975] contre [−0,133 ; +0,197] annoncé avant le calcul : écart de
0,0006 et 0,0005. Et laisser varier le dénominateur ne déplace les bornes que de +0,0023 et +0,0072 —
**sa variabilité pèse moins que prévu**, non plus. Le bootstrap complet et la transposition disent la
même chose.

**La sensibilité aux graines dépasse l'attente, et l'écart s'explique.** f recalculé avec D pris à
chacune de ses douze moyennes par graine donne une étendue de **0,025652**, contre ±0,006 attendu. La
cause est arithmétique : MARD_long(D) a un écart-type de 0,1470 point entre graines, mais une
**étendue** de 0,5681 point sur douze tirages, soit 3,9 écarts-types. En transposant l'écart-type au
lieu de l'étendue, on retrouve **0,0060**, exactement la valeur attendue. Rien n'échappait au
mandant : les deux chiffres mesurent deux choses différentes.

**Ce que l'intervalle du rapport précédent était, et n'était pas.** L'étape 8 présentait
[2,709 % ; 6,736 %] comme un intervalle. C'est l'intervalle du **choix d'implémentation** — contrainte
de positivité active ou non — et il vaut 0,0403 en unités de f, soit quatre fois moins que
l'incertitude statistique. Les deux sont rapportés ci-dessous, dans la même unité, avec les deux autres.

**Contre la prédiction du mandant.** Le mandat estimait que « le filtre comblerait 1,17 % de cet
écart » et demandait de calculer exactement ce rapport sur DEV. Mesure : **6,736 %**, soit 5,8 fois son
estimation ponctuelle — mais 1,17 % tombe **dans** l'IC95, donc l'écart entre sa prédiction et la
mesure n'est pas significatif. Les deux sont très loin des 90 % qu'exigerait la lecture C.

### Toutes les incertitudes, dans la même unité

Elles étaient dispersées dans le rapport, et dispersées elles donnent l'impression de réserves qui
s'accumulent. Rassemblées, elles se mesurent :

### T12 — Toutes les incertitudes sur f, dans la même unité

| source | en unités de f | ce que c'est |
|---|---|---|
| statistique (bootstrap apparié par sujet) | 0.1624 | demi-largeur de l'IC95 de f |
| choix d'implémentation (contrainte de positivité) | 0.0403 | écart entre les deux variantes |
| graines du réseau D (dénominateur) | 0.0257 | étendue de f sur les douze graines |
| plateau de réglage de Q | 0.0118 | étendue des cinq meilleurs points (0.019513 point) rapportée au dénominateur |
| **somme des quatre** | **0.2402** | majorant grossier : elles s'additionnent ici sans être indépendantes |
| **distance au seuil 0,90 de la lecture C** | **0.7098** | ce qu'il faudrait franchir pour que l'UKF soit « au niveau de D » |

La somme vaut 0.34 fois la distance au seuil, c'est-à-dire que les quatre incertitudes réunies restent 3.0 fois plus petites que l'écart qui resterait à combler. Aucune combinaison de ces réserves ne fait passer l'UKF en lecture C.

---

## 9. τ, avec les deux dénominateurs

Le dénominateur de τ est l'écart Φ → D, que ce rapport recalcule pour lui-même plutôt que de le
reprendre d'un livrable antérieur :

### T4 — Φ contre D, le dénominateur de τ

| horizon | MARD Φ | MARD référence | gain relatif % | IC95 | sujets améliorés % | lecture |
|---|---|---|---|---|---|---|
| 5 | 2.105919 | 2.032236 | -3.626 | [-10.349 ; +5.012] | 27.27 | INDETERMINE |
| 10 | 4.203284 | 3.856552 | -8.991 | [-13.982 ; -2.204] | 10.39 | PERTE |
| 15 | 6.280589 | 5.685377 | -10.469 | [-13.652 ; -6.010] | 7.79 | PERTE |
| 30 | 11.677857 | 10.390267 | -12.392 | [-14.068 ; -10.269] | 1.30 | PERTE |
| 60 | 18.796117 | 16.991279 | -10.622 | [-12.052 ; -9.087] | 2.60 | PERTE |
| 90 | 22.530715 | 20.864128 | -7.988 | [-9.420 ; -6.415] | 5.19 | PERTE |
| 120 | 24.625083 | 23.133834 | -6.446 | [-7.804 ; -5.007] | 9.09 | PERTE |
| 60-90-120 | 21.983971 | 20.329747 | -8.137 | [-9.518 ; -6.652] | 2.60 | PERTE |

### T8 — τ sur la fenêtre 60-90-120, avec les deux dénominateurs

| bras | MARD du bras | numérateur | τ (référence Φ) | τ (référence UKF) |
|---|---|---|---|---|
| Pcal | 20.792251 | +0.462503 | +0.279589 | +0.299781 |
| Pcal0 | 20.629711 | +0.299963 | +0.181332 | +0.194428 |
| Pin | 20.199853 | -0.129895 | -0.078523 | -0.084194 |

Dénominateurs : Φ → D = 1.654224 point, UKF → D = 1.542802 point.

Remplacer Φ par l'UKF au dénominateur resserre l'écart de 1,654224 à 1,542802 point, donc **gonfle τ
de 7,2 %** : Pcal passe de 0,2796 à 0,2998, Pcal0 de 0,1813 à 0,1944, Pin de −0,0785 à −0,0842.
L'article rapportera les deux, comme la règle de lecture verrouillée l'impose pour la lecture B.

---

## 10. La contrainte de positivité : les deux variantes, et le principal désigné par la mesure

Le résultat principal n'a pas été décidé d'avance : c'est la variante au MARD_long le plus bas sur
DEV. **C'est la variante contrainte qui l'emporte, de 0,066609 point** (21,872550 contre 21,939159).

| | contrainte active | sans contrainte |
|---|---|---|
| MARD_long sur DEV | **21,872550** | 21,939159 |
| MARD 5 min | 1,880515 | **1,857157** |
| f | **6,736 %** | 2,709 % |
| états négatifs | — | 26,62 % des origines |
| Gp négatif | — | 3 sur 853 279 |

La contrainte améliore la fenêtre longue et **dégrade** les horizons courts : elle n'est pas
uniformément bénéfique, et c'est pourquoi les deux chiffres sont rapportés.

### T7 — Écrêtage des points sigma sur DEV, par état

| état | points écrêtés | % des points sigma vus | % des événements | après propagation |
|---|---|---|---|---|
| Gp | 1 488 574 | 0.0356 | 0.17 | 0 |
| S1 | 113 068 770 | 2.7065 | 12.58 | 0 |
| S2 | 105 034 129 | 2.5142 | 11.69 | 0 |
| I | 238 801 883 | 5.7162 | 26.57 | 0 |
| X_sur_kI | 60 142 445 | 1.4396 | 6.69 | 0 |
| Q1_sur_Ag | 200 563 016 | 4.8009 | 22.32 | 0 |
| Q2_sur_Ag | 178 688 017 | 4.2772 | 19.89 | 0 |
| Gs | 815 422 | 0.0195 | 0.09 | 0 |
| **ensemble** | 888 166 490 | 21.2599 | 100,00 | 0 |

4 177 653 984 points sigma vus, 100.000 % des origines touchées. La colonne « % des événements » rapporte chaque état au total des 898 602 256 écrêtages comptés état par état ; ce total dépasse le nombre de points sigma écrêtés, puisqu'un même point peut être écrêté sur plusieurs états à la fois.

**Les faits, sans interprétation, comme le mandant l'a demandé.** L'écrêtage touche 21,26 % des points
sigma et 100 % des origines. Il n'est pas concentré sur S1, S2 et X (12,58 %, 11,69 % et 6,69 % des
événements) : ce sont **I, Q1/Ag et Q2/Ag qui en portent 68,78 %**. Il n'est pas non plus étalé sur
les huit états : Gp et Gs en portent **0,26 % à eux deux**, et leurs parts des points sigma vus
(0,0356 % et 0,0195 %) sont constantes quel que soit σ_z, de 0,005 à 0,32, donc elles ne viennent pas
de Q. L'écrêtage **après** propagation est exactement nul partout : la dynamique de Φ ne produit
jamais d'état négatif. Sans contrainte, le déplacement d'état se concentre sur les compartiments de
repas — Q2/Ag 14,82 en moyenne et 88,68 au maximum, Q1/Ag 8,95 et 32,48 — contre Gp 0,0116 en moyenne
et Gs 0,00012. Aucune des deux lectures que le mandant envisageait ne s'applique telle quelle ; nous
nous en tenons là.

**Une correction de notre part.** Le diagnostic d'écrêtage d'abord rapporté au mandant — 14,70 % des
points sigma, contrainte valant 0,088 point — avait été mesuré au point retenu de la **grille
initiale**, avant les deux extensions. Au point retenu définitif, sur TRAIN, l'écrêtage vaut
**21,13 %** et la contrainte **0,2832 point** (`ECRETAGE_8.json` donne les deux points côte à côte, et
reproduit l'ancien chiffre exactement). Sur DEV, la contrainte vaut **0,066609 point**, soit 0,60 fois
l'effet mesuré de l'étape (0,111422 point) — là où le mandant avait calculé un rapport de 4,6 à partir
du chiffre TRAIN. `eb_ecretage8.py` lit désormais le point retenu au lieu de le porter en dur.

### D'où vient le facteur 4,25 entre TRAIN et DEV

Un même point de réglage donnait 0,2832 point sur TRAIN et 0,0666 sur DEV. Trois différences
pouvaient le produire : la fenêtre (144 contre 288), le nombre d'origines, la population. Les trois
sont isolées en remesurant le diagnostic dans quatre configurations, toutes au point retenu définitif :

### T13 — Pourquoi la contrainte vaut 0,2832 sur TRAIN et 0,0666 sur DEV

| configuration | origines | fenêtre | sujets | MARD_long contraint | libre | la contrainte vaut |
|---|---|---|---|---|---|---|
| A — reproduit ECRETAGE_8.json : controle de reprise | 3000 | 144 | 689 | 21.850788 | 22.133988 | +0.283200 |
| B — isole la FENETRE, toutes choses egales par ailleurs | 3000 | 288 | 689 | 21.850790 | 22.133999 | +0.283209 |
| C — isole le NOMBRE D ORIGINES, avec A | 100000 | 144 | 691 | 22.170324 | 22.374766 | +0.204442 |
| D — la configuration demandee par 8-bis ; ne differe de DEV que par la POPULATION | 100000 | 288 | 691 | 22.170325 | 22.374770 | +0.204445 |
| DEV (pour mémoire) | 853279 | 288 | 77 | 21.872550 | 21.939159 | +0.066609 |

| facteur isolé | effet, en points |
|---|---|
| fenêtre 144 → 288, à 3 000 origines | +0.000009 |
| origines 3 000 → 100 000, à W = 144 | -0.078758 |
| les deux ensemble | -0.078755 |
| reste, attribuable à la population TRAIN → DEV | -0.137836 |
| **écart total à expliquer** | **-0.216591** |

Contrôle de reprise : la configuration A redonne +0.283200 contre +0.283200 attendu, écart 0.0e+00 → accord. Verdict : la POPULATION explique l essentiel.

**La fenêtre n'y est pour rien** : à 3 000 origines, passer de 144 à 288 pas déplace la contrainte de
**+0,000009 point**, et à 100 000 origines de +0,000003. C'est-à-dire de rien, aux deux tailles.
L'écart de −0,216591 point se partage entre le **nombre d'origines** (−0,078758, soit 36,4 % : le
sous-échantillon de 3 000 n'est pas représentatif de celui de 100 000) et la **population**
(−0,137836, soit 63,6 %, TRAIN contre DEV). **C'est la population qui explique l'essentiel.** Nous
n'avons pas cherché au-delà, comme le mandat le demandait.

Le contrôle de reprise valide la décomposition : la configuration A redonne la valeur d'`ECRETAGE_8`
à **0,0e+00** près. Sans cela, la comparaison des quatre lignes ne vaudrait rien.

**C'est le chiffre DEV qui gouverne ce rapport.** La contrainte vaut **0,066609 point** sur la
partition mesurée, elle déplace f de 0,0403, et c'est cette valeur qui figure dans le tableau des
incertitudes du §8. Le chiffre TRAIN est un diagnostic d'implémentation, rien de plus. Et la phrase
« déplacement de f : 0,171 », que nous avions écrite au mandant à partir du chiffre TRAIN, est
**retirée** : elle n'a jamais figuré dans le rapport, et elle était fausse pour la partition mesurée.

---

## 11. Diagnostic du filtre

### T9 — Diagnostic du filtre sur DEV

- états non finis : **0**
- Gp postérieur hors de ]0 ; 50] mmol/L : **2 sur 853279 (0.000234 %)**
- jitter de Cholesky : **0**
- replis spectraux : **0**
- réinitialisations : **0**
- plancher de `rate` atteint : **0**
- mises à jour de mesure : **236 776 012**
- pas sans mesure : **3.649 %**
- trace de P : initiale → finale : **9465.855 → 467.209 (à mi-fenêtre 468.663)**
- |Gp postérieur − gp0 de Φ| : **moyen 0.156319, médian 0.105133, p99 0.789419, max 6.698838 mmol/L**

Aucune divergence, aucun jitter, aucun repli spectral, aucune réinitialisation — il n'existe d'ailleurs
aucun mécanisme de réinitialisation dans ce filtre, donc il n'y a rien à compter ; si la covariance
perdait sa positivité, le repli serait le plancher spectral, compté à zéro. Deux origines sur 853 279
sortent de ]0 ; 50] mmol/L sur Gp.

**Le déplacement de l'estimée.** `|Gp postérieur − gp0 de Φ|` vaut **0,156 mmol/L en moyenne**,
0,105 en médiane, 0,789 au 99ᵉ centile. Autrement dit : un filtre qui voit 24 heures d'observations
déplace l'initialisation à quatre points de **un dixième de mmol/L**. C'est, avec f, la mesure qui
ferme l'attaque.

---

## 12. Recalcul indépendant, et une erreur de contrôle corrigée

### T10 — Recalcul indépendant

- contrôles : **498**, hors tolérance : **0**, pire marge **0.9991** → verdict **ACCORD**
- filtre réécrit en boucles explicites, écart max par état : Gp 5.33e-15, S1 2.04e-14, S2 6.22e-15, I 1.22e-15, X_sur_kI 2.78e-15, Q1_sur_Ag 2.84e-13, Q2_sur_Ag 3.98e-13, Gs 0.00e+00
- dynamique analytique contre DOP853 (rtol 1e-11, atol 1e-12, 120 min, SG du sujet) : écart max **3.460e-04** mmol/L sur Gp, médian 3.866e-05, tolérance 1e-03 → accord

Le filtre a été **réécrit** pour ce contrôle : boucles explicites origine par origine et pas par pas,
points sigma formés un à un, covariance reconstruite par double boucle, gain calculé à la main, aucune
des opérations par lot de `ukf8.filtrer`. C'est un contrôle d'indépendance, pas de reproductibilité.
Écart maximal entre les deux filtres sur 60 origines : **3,98e-13** sur Q2/Ag, 5,33e-15 sur Gp.

**L'erreur, signalée parce qu'elle était grave.** La première version du contrôle (b) comparait la
dynamique analytique à DOP853 en passant `core.K` à `official_rhs`, donc **SG = 0,02**, alors que `SG`
est porté par `theta`, **sujet par sujet**, entre 0,002 et 0,013 sur l'échantillon tiré. L'écart
mesuré valait alors **4,384 mmol/L** au maximum. Avec une `Kinetics` où `SG` est celui du sujet :
**3,46e-04 mmol/L**. Le rapport commettait ici une erreur d'attribution, corrigée au §17 : 1,24e-04
était la mesure **préliminaire du mandat 4A**, et non une mesure de 4A.
Le facteur de conversion du basal a été tranché par la mesure et non supposé : ×60 (convention `u/60`
de `official_rhs`) donne 2,89e-04 ; ×12, ×5 et ×1 donnent 1,2e-01 à 1,5e-01 ; ×300 donne 4,6e-01.

**C'était une erreur du script de contrôle, pas du filtre** : aucun chiffre de `RESULTATS_UKF_8.csv`,
`CONTRASTES_8.csv` ou `JUGEMENT_DEV_8.json` n'en dépendait. Elle est consignée dans `RECALCUL_8.json`
sous `contre_DOP853.erreur_de_controle_corrigee`, et le contrôle compte désormais dans le décompte des
498, avec une tolérance explicite de 1e-03 mmol/L.

### Le contrôle de l'étape 8 confronté à celui de 4A

Les deux mesurent la même grandeur — le maximum sur 0–120 min de |Gp analytique − Gp DOP853| —, avec
la même tolérance (rtol 1e-11, atol 1e-12) et la même convention d'entrée. 4A avait d'ailleurs écrit
cette convention noir sur blanc : `commun4a.py:105` porte « u en U/min ; official_rhs attend U/h »,
puis la ligne 108 applique `u * 60.` C'est un troisième endroit, indépendant du §3-bis, qui confirme le
facteur 60.

### T15 — Le contrôle DOP853 de l'étape 8 contre celui de 4A

| source | q05 | q25 | médiane | q75 | q95 | max | sous 1,24e-04 |
|---|---|---|---|---|---|---|---|
| 4A, 300 origines | 5.21e-06 | 3.04e-05 | 7.72e-05 | 1.95e-04 | 4.81e-04 | 1.99e-03 | 64 % |
| étape 8, 300 origines, état du filtre | 6.18e-06 | 1.77e-05 | 3.85e-05 | 1.11e-04 | 3.11e-04 | 7.20e-04 | 76 % |
| étape 8, 300 origines, état de Φ | 1.00e-12 | 6.59e-06 | 2.46e-05 | 6.74e-05 | 2.32e-04 | 1.17e-03 | 87 % |

Rapport des médianes étape 8 / 4A : **0.498** ; rapport des maxima : **0.361**. Même grandeur, même tolérance, même convention d'entrée — les trois sont vérifiées une à une dans `DOP853_CONTRE_4A_8.json`.

À taille de panel égale, l'erreur de l'étape 8 est **plus petite** que celle de 4A : médiane 3,85e-05
contre 7,72e-05, maximum 7,20e-04 contre 1,99e-03, et 76 % des cas sous 1,24e-04 contre 64 % en 4A.
Depuis l'état de Φ plutôt que celui du filtre, elle est plus petite encore (médiane 2,46e-05, 87 % des
cas sous 1,24e-04) : le bruit de processus du filtre écarte l'état du régime basal où la quadrature est
la plus exacte. Ce qui différait entre les deux contrôles est donc l'**état initial** — 4A part d'un
régime basal exact plus quelques événements, l'étape 8 part de l'état postérieur du filtre — et la
**taille du panel**, 300 contre 12. Il n'y avait pas de facteur 2,8 entre deux mesures : il y avait un
chiffre de mandat comparé à un maximum sur douze tirages.

---

## 13. Intégrité

`sorties\INTEGRITE_8.json`, verdict **COMPLÈTE** :

- `v3_core.py` et `v5_final.py` identiques à leurs originales de ETAPES_1_2, telles que le code les
  charge ;
- les **48** réseaux relus (D, Pcal, Pcal0 de 7B ; Pin de l'étape 7) intacts à leurs empreintes de
  `VERROU_7B` et `VERROU_7` : **48 / 48** ;
- les 4 verrous de l'étape 8 cohérents avec leurs `.sha256` ; les verrous de 6C, 7 et 7B intacts, et
  aucun verrou de 8 chez eux ;
- les trois livrables partagés propres : aucune colonne ni valeur portant un identifiant de sujet ;
- **0 fichier modifié hors du dossier de l'étape 8** depuis le début ;
- VALIDATION fermée, et aucun fichier VALIDATION écrit.

---

## 14. VALIDATION

**VALIDATION n'a pas été ouverte à l'étape 8.** La garde `garde_validation_8` refuse la partition sans
condition — il n'existe aucun verrou qui l'ouvre, contrairement à 7B — et l'intégrité le vérifie en
l'appelant. Une ouverture serait la **septième** du projet. Le résultat sur DEV n'étant ambigu sur
aucune des questions posées (lecture B des deux côtés de l'intervalle, contrôle du §5 passé des quatre
côtés), nous n'en demandons pas.

---

## 15. Ce que ce résultat établit

**Le filtre marche.** Il faut commencer par là, parce que tout le reste en dépend. Sur Φ, il gagne
**+10,70 % à 5 minutes avec 98,70 % des sujets améliorés**, +6,28 % à 10 min, +4,05 % à 15 min,
+2,49 % à 30 min, tous avec un IC95 strictement positif. À 5 minutes il bat même le réseau seul, de
7,466 %. Ce n'est pas un filtre cassé, ni un filtre mal réglé — et il n'a pas été réglé pour les
horizons où il gagne, puisque le critère verrouillé est la fenêtre longue.

**Et il ne récupère rien aux horizons longs.** Indéterminé à 60 et 90 minutes, négatif à 120, f =
6,736 % avec un IC95 qui enjambe zéro, à 0,7098 du seuil qui ferait de lui l'égal du réseau.

La conclusion n'est donc pas « nous avons essayé un filtre et il a échoué ». C'est :

> **Le déficit de Φ aux horizons longs n'est pas un problème d'estimation d'état.**

Un filtre qui estime manifestement bien l'état — c'est ce que prouvent ses gains courts — ne récupère
rien à deux heures. L'attaque du rapporteur visait l'initialisation ; elle ne porte pas, et ce sont
trois mesures qui le montrent :

1. **Le filtre déplace peu ce qu'il corrige.** `|Gp postérieur − gp0 de Φ|` vaut **0,156 mmol/L en
   moyenne**, 0,105 en médiane. L'extrapolation à quatre points n'était pas loin de l'optimum
   bayésien, et l'écart de 1,65 point de MARD entre Φ et le réseau ne peut pas venir de là.
2. **Voir plus ne change rien.** Entre une fenêtre d'observation de 12 h et de 24 h, les MARD ne
   bougent pas de plus de **7e-06 point**, et la trace de la covariance est déjà à 468,66 à
   mi-fenêtre contre 467,21 à la fin. L'estimation est convergée ; elle n'est pas bornée par ce que
   le filtre voit.
3. **Les horizons courts et longs ne demandent pas le même filtre.** À σ_z = 0,32, MARD_5 (1,911007)
   et MARD_30 (11,632439) continuent de **s'améliorer** pendant que MARD_long se dégrade de 0,178
   point. Ce qui aide à prévoir dans cinq minutes — faire confiance aux mesures récentes — n'aide pas
   à prévoir dans deux heures. Le déficit long est ailleurs : dans la dynamique du modèle, pas dans
   son état initial.

Et le classement à 5 minutes dit où est le gain réel : **Pcal 1,804921, UKF 1,880515, D 2,032236**. Le
couplage réseau-prior fait 4,0 % de mieux que le filtrage mécaniste seul, qui fait lui-même 7,5 % de
mieux que le réseau seul. Le prior porte de l'information ; c'est la façon de la coupler qui est en jeu,
et c'est l'objet des étapes 7 et 7B, pas de celle-ci.

---

## 16. Ce que cette étape n'établit pas

- Elle ne mesure **rien sur VALIDATION**. Les chiffres ci-dessus valent pour DEV et pour les 77 sujets
  de DEV.
- Elle ne compare **qu'un seul filtre**. Pas d'EKF, pas de filtre particulaire, pas de second jeu de
  `theta`, pas de comparaison à un article publié : le mandat l'excluait, et nous ne l'avons pas fait.
- Elle ne dit rien sur l'ordre des points **à l'intérieur du plateau** de la grille (§4), ni sur ce
  qu'un réglage de Q plus fin donnerait. Ce flou vaut ±0,012 sur f.
- Elle ne dit rien de la **qualité de prévision** du système complet, ni du couplage réseau-prior :
  ce sont les étapes 5, 6C, 7 et 7B.
- `UKF contre Φ` sur 60-90-120 est **INDÉTERMINÉ** au bootstrap. Nous n'écrivons donc pas que le
  filtre améliore le prior aux horizons longs ; nous écrivons qu'il ne comble pas l'écart, ce que
  l'indétermination et f = 6,7 % disent tous les deux.
- Elle ne tranche pas le **signe** de f : l'IC95 enjambe zéro, donc la frontière entre les lectures A
  et B reste ouverte. Les deux mènent à la même conclusion.
- Elle ne dit pas **pourquoi** la population de DEV réagit moins à la contrainte de positivité que
  celle de TRAIN. Le §10 établit que c'est bien la population (63,6 % de l'écart) et non la fenêtre
  (0,004 %), mais pas ce qui, chez ces 77 sujets, en est la cause. Le mandat demandait d'en rester là.

---

## 17. Les cinq reprises de 8-bis

Ce rapport a été repris une fois, sur cinq points. Quatre portaient sur des chiffres, un sur la
manière de conclure. Les corrections sont dans le texte ci-dessus ; voici ce qui a changé et pourquoi.

**1. L'intervalle de f** (§8). Le rapport donnait f = 6,736 % et appelait « intervalle » ce qui n'était
que l'écart entre deux implémentations. L'IC95 par bootstrap apparié par sujet vaut
**[−13,465 % ; +19,025 %]** : f n'est pas distinguable de zéro, comme le numérateur dont il hérite. f
ne figure plus nulle part sans son intervalle et sans la distance au seuil 0,90.

**2. La contrainte, 0,2832 sur TRAIN contre 0,0666 sur DEV** (§10). La prémisse du mandat était
inexacte sur un point : le diagnostic TRAIN portait sur **3 000** origines (`eb_ecretage8.N_DIAG`), non
sur 100 000 — ce sont les 100 000 de la grille de réglage. Les quatre configurations du §10 couvrent
les deux lectures. Réponse : **la fenêtre n'y est pour rien** (+0,000009 point), le nombre d'origines
pèse 36,4 % et **la population 63,6 %**. Le chiffre DEV gouverne, et le chiffre TRAIN est désormais
présenté comme un diagnostic.

**3. L'unité du basal** (§3-bis). Le facteur 60 n'est pas un ajustement : il est inscrit dans
`v3_core.py:155` (`M[0,6] = 1.`, donc u entre dans S1 sans facteur, en U/min) et `v3_core.py:175`
(`u/60`, donc official_rhs attend des U/h). La ligne notée par le mandant, `u = bk[k-1]/5`
(`c_series.py:145`), est l'entrée de cet opérateur, pas une convention concurrente : il n'y a pas deux
conventions qui se compensent, il y a une seule chaîne, et elle est vérifiée sur le chemin du modèle.

**4. Le contrôle DOP853 contre 4A** (§12). Erreur d'attribution de notre part : **1,24e-04 n'est pas
une mesure de 4A**, c'est la mesure préliminaire du mandat 4A, que 4A a confirmée « en ordre de
grandeur » en mesurant une distribution (médiane 7,72e-05, max 1,99e-03). À panel égal, l'étape 8 est
deux fois plus serrée que 4A. Le point est clos.

**5. Le passage sur les deux valeurs du dénominateur** : il est au §2, et il dit que l'écart de 2,9e-05
point entre 1,654253 et 1,654224 est celui de l'arrondi de publication de `TABLEAU_HORIZONS`.

**6. La conclusion** a été réécrite (§15) : un filtre qui marche et qui ne récupère rien aux horizons
longs est un résultat positif sur la nature du déficit, pas l'échec d'une tentative.

**7. Les incertitudes** sont rassemblées au §8 dans une seule unité, celle de f.

**8. Une remarque de méthode, que nous faisons nôtre.** Toutes les erreurs de cette étape sont dans le
code auxiliaire : la diagonale de Q, le `alpha` de l'UKF, le SG du contrôle DOP853, le diagnostic
mesuré au mauvais point de grille. Le recalcul indépendant vérifie le chemin principal ; rien ne
vérifiait les vérificateurs, et l'erreur DOP853 n'a été vue que parce que son résultat était absurde.
Les scripts de 8-bis portent chacun un contrôle à réponse connue : `l_icf8.py` compare son IC à la
valeur que le mandant avait annoncée avant le calcul (accord à 6e-04), `m_fenetre_ecretage8.py` rejoue
la configuration d'origine et s'arrête si elle ne revient pas (écart 0,0e+00), `n_unites_basal8.py`
vérifie que chaque ligne citée contient bien le motif attendu avant de l'imprimer. Pour les étapes
suivantes, c'est la règle.

---

## 18. Livrables

| fichier | contenu |
|---|---|
| `RAPPORT_8.md` | ce rapport |
| `RESULTATS_UKF_8.csv` | 40 lignes : 5 prédicteurs × 8 horizons sur DEV |
| `CONTRASTES_8.csv` | 40 lignes : 5 contrastes × 8 horizons, bootstrap et test t par graine |
| `TAU_SENSIBILITE_8.csv` | 48 lignes : τ des trois bras aux deux dénominateurs, 8 horizons |
| `REGLAGE_Q_8.json` | les trois étages de grille, 105 points, la courbe complète, le point retenu |
| `DIAGNOSTIC_FILTRE_8.json` | divergence, positivité, écrêtage, trace, déplacement de Gp |
| `ECRETAGE_8.json` | la contrainte de positivité sur TRAIN, aux deux points retenus |
| `CORRECTIONS_APRES_VERROU_8.json` | les trois écarts à la lettre des verrous, code avant / après |
| `verrous\VERROU_8.json` | le verrou de clôture : couple retenu, étages, empreintes du code |
| `sorties\CONTROLE_MANDAT_8.json` | les 26 pièces du mandat vérifiées |
| `sorties\VERIFICATION_8.json` | les trois preuves d'identité avec Φ |
| `sorties\SANITE_8.json` | sensibilité à la fenêtre, traces, coût |
| `sorties\CONTROLE_FENETRE_8.json` | 144 contre 288 pas, classement et MARD |
| `sorties\JUGEMENT_DEV_8.json` | f, lecture, variante principale, contrastes |
| `sorties\RECALCUL_8.json` | 498 contrôles indépendants |
| `sorties\INTEGRITE_8.json` | les huit points d'intégrité |
| `sorties\TABLES_8.md` | les tables de ce rapport, telles que `i_tables8.py` les produit |
| `sorties\VERIFIE_RAPPORT_8.json` | les chiffres du texte confrontés un à un à leur livrable |
| **`IC_F_8.json`** | **8-bis** : l'IC95 de f, le piège du dénominateur, le contrôle à réponse connue |
| **`BOOTSTRAP_F_8.csv`** | **8-bis** : les bornes des deux variantes, en f et en points de MARD |
| **`FENETRE_ECRETAGE_8.json`** | **8-bis** : les quatre configurations qui décomposent le 4,25 |
| **`UNITES_BASAL_8.json`** | **8-bis** : la chaîne d'unités, fichier et ligne, vérifiée numériquement |
| **`DOP853_CONTRE_4A_8.json`** | **8-bis** : les deux distributions d'erreur, à panel égal |
| **`verrous\VERROU_8BIS.json`** | **8-bis** : le verrou de clôture des cinq reprises |
| `sorties\CORRECTION_APRES_VERROU_8BIS.json` | **8-bis** : les retouches de texte faites après le verrou |
| `code\` | 25 scripts ; chaque chiffre du rapport est reproductible par l'un d'eux |

**Comment ce rapport est fabriqué.** Le texte d'analyse vit dans `code\RAPPORT_8_gabarit.md`, où
chaque table est un marqueur ; `i_tables8.py` produit les tables depuis les livrables,
`j_assembler8.py` les substitue aux marqueurs et refuse d'écrire s'il en reste un non résolu ou une
table inemployée, et `k_verifie_rapport8.py` confronte ensuite les chiffres du texte à leur livrable, à
la décimale d'écriture. Aucun chiffre de ce rapport n'est donc saisi à la main sans contrôle.

**Une note sur les deux verrous.** `VERROU_8.json` a été posé le 2026-12-28 à 22:52, avant l'écriture
des scripts de fabrication du rapport, et son `code_sha256` recense donc les **16** fichiers qui ont
produit les chiffres de l'étape 8. Un verrou ne se réécrit pas : `VERROU_8BIS.json` scelle les scripts
venus ensuite et compare, fichier par fichier, l'état du code à celui que `VERROU_8` portait. Résultat :
**aucun des 16 fichiers scellés n'a été modifié, 8 ont été ajoutés** (les trois scripts de fabrication
du rapport et les cinq de 8-bis), aucun n'a disparu, et les **7 livrables** scellés par `VERROU_8` sont
intacts à l'empreinte près. Les trois verrous de prévision — `REGLAGE_PREVU_8`,
`CONTRASTES_PREVUS_8`, `PROTOCOLE_8` — sont restés intacts du début à la fin, et chaque script de
8-bis le vérifie avant de calculer quoi que ce soit.

Cette phrase-ci a été écrite **après** `VERROU_8BIS`, qui scelle l'empreinte du rapport : la retouche
est consignée dans `sorties\CORRECTION_APRES_VERROU_8BIS.json`, avec les deux empreintes et la raison.
Elle ne touche aucun chiffre.
