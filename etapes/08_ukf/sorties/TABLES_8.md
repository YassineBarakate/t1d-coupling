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

### T6 — La règle de bord, étage par étage

| étage | points | calculés | σ_z | R | retenu (σ_G ; σ_z ; R) | MARD_long | bords de grille | contrôle de reprise |
|---|---|---|---|---|---|---|---|---|
| 1 | 50 | 50 | 0.005–0.08 | 1.129e-03–9.024e-03 | 0.15 ; 0.08 ; 1.1290e-03 | 22.180570 | sigma_z haut, R bas | — |
| 2 | 90 | 41 | 0.005–0.16 | 2.568e-04–9.024e-03 | 0.15 ; 0.16 ; 2.5676e-04 | 22.157907 | sigma_z haut | écart max 0.000e+00 |
| 3 | 105 | 16 | 0.005–0.32 | 2.568e-04–9.024e-03 | 0.15 ; 0.16 ; 2.5676e-04 | 22.157907 | aucun | écart max 0.000e+00 |

Dégradation de MARD_long au-delà de σ_z = 0,16, par niveau de R : 2.567600e-04 → +0.178274, 1.129000e-03 → +0.176731, 9.024000e-03 → +0.169991.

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

### T8 — τ sur la fenêtre 60-90-120, avec les deux dénominateurs

| bras | MARD du bras | numérateur | τ (référence Φ) | τ (référence UKF) |
|---|---|---|---|---|
| Pcal | 20.792251 | +0.462503 | +0.279589 | +0.299781 |
| Pcal0 | 20.629711 | +0.299963 | +0.181332 | +0.194428 |
| Pin | 20.199853 | -0.129895 | -0.078523 | -0.084194 |

Dénominateurs : Φ → D = 1.654224 point, UKF → D = 1.542802 point.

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

### T10 — Recalcul indépendant

- contrôles : **498**, hors tolérance : **0**, pire marge **0.9991** → verdict **ACCORD**
- filtre réécrit en boucles explicites, écart max par état : Gp 5.33e-15, S1 2.04e-14, S2 6.22e-15, I 1.22e-15, X_sur_kI 2.78e-15, Q1_sur_Ag 2.84e-13, Q2_sur_Ag 3.98e-13, Gs 0.00e+00
- dynamique analytique contre DOP853 (rtol 1e-11, atol 1e-12, 120 min, SG du sujet) : écart max **3.460e-04** mmol/L sur Gp, médian 3.866e-05, tolérance 1e-03 → accord

### T11 — La part comblée f et son intervalle de confiance

| variante | f | IC95 de f | enjambe zéro | Φ − UKF, en points | IC95 de la différence | distance de la borne haute à 0,90 |
|---|---|---|---|---|---|---|
| contrainte active (principale) | 6.736 % | [-13.465 ; +19.025] % | oui | +0.111422 | [-0.218960 ; +0.326710] | 0.7098 |
| sans contrainte | 2.709 % | [-10.544 ; +13.194] % | oui | +0.044813 | [-0.165301 ; +0.221905] | 0.7681 |

Bootstrap apparié par sujet, 77 sujets tirés avec remise, 5000 tirages, graine 20261225 — la matrice d'indices des contrastes verrouillés de l'étape 8. Dénominateur (Φ − D) : point 1.654224, IC95 [1.351027 ; 1.944691], minimum sur les tirages **1.013470**, tirages non positifs **0**.

**Contrôle à réponse connue.** À dénominateur tenu fixe à 1.654253, la transposition de l'IC du gain donne f ∈ [-0.1324 ; +0.1975] contre [-0.133 ; +0.197] annoncé : écart de 0.0006 et 0.0005, **accord**. Laisser varier le dénominateur ne déplace les bornes que de +0.0023 et +0.0072 : sa variabilité pèse peu.

**Sensibilité aux graines.** f recalculé avec D pris à chacune de ses douze moyennes par graine : étendue **0.025652**, contre ±0,006 attendu. L'explication est dans MARD_long(D), dont l'étendue sur douze graines vaut 0.5681 point pour un écart-type de 0.1470 — soit 3,9 écarts-types. Avec l'écart-type au lieu de l'étendue, on retrouve 0,0060, exactement la valeur attendue.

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

### T15 — Le contrôle DOP853 de l'étape 8 contre celui de 4A

| source | q05 | q25 | médiane | q75 | q95 | max | sous 1,24e-04 |
|---|---|---|---|---|---|---|---|
| 4A, 300 origines | 5.21e-06 | 3.04e-05 | 7.72e-05 | 1.95e-04 | 4.81e-04 | 1.99e-03 | 64 % |
| étape 8, 300 origines, état du filtre | 6.18e-06 | 1.77e-05 | 3.85e-05 | 1.11e-04 | 3.11e-04 | 7.20e-04 | 76 % |
| étape 8, 300 origines, état de Φ | 1.00e-12 | 6.59e-06 | 2.46e-05 | 6.74e-05 | 2.32e-04 | 1.17e-03 | 87 % |

Rapport des médianes étape 8 / 4A : **0.498** ; rapport des maxima : **0.361**. Même grandeur, même tolérance, même convention d'entrée — les trois sont vérifiées une à une dans `DOP853_CONTRE_4A_8.json`.

