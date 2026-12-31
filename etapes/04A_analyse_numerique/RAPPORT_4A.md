# Étape 4A — Analyse numérique et identifiabilité

Chaque chiffre de résultat est lu dans `sorties\` par `code\r_rapport.py`. La section 11 donne le script de chaque point.
Unités : mmol/L et minutes. Référence : `reference_solution`, DOP853, rtol = 1e-11, atol = 1e-12.

## 1. Résumé

- **Quadrature.** GL2 suffit au pas de 5 min. L'erreur de quadrature ne dépasse pas 1,0 % de l'erreur totale sur 300 cas ; GL1 ne suffit pas.
- **Ordre du schéma : 2**, pour Gp (p = 2,000) et pour Gs (p = 1,983). C'est le pas de temps qui fixe l'erreur, pas la quadrature.
- **Capteur.** L'opérateur est exact, à l'arrondi près, si Gp est affine par morceaux. Sur le vrai Gp, l'erreur d'interpolation atteint 5,7e-3 mmol/L.
- **Forme faible.** Son résidu ne s'annule pas exactement sur une trajectoire exacte : il est d'ordre 2 en h. Sa robustesse au bruit vient de la largeur de fenêtre, pas de la quadrature intégrale.
- **Identifiabilité structurelle.** Les neuf paramètres ne sont pas identifiables ensemble. Il existe une symétrie exacte ke ↔ p2 et deux directions presque nulles. Les quatre paramètres estimés, à cinétiques fixées, forment un problème bien mieux conditionné.
- **Identifiabilité pratique.** Sur 30 sujets, 4 ont leurs quatre intervalles fermés. Gref est presque toujours identifié ; kappa_I, kappa_M et SG le sont dans la moitié des cas environ.
- **Lien avec les bornes.** Une borne touchée ne signale pas un sujet moins bien identifié sur ses autres paramètres. Les gains à la borne correspondent à des effets estimés petits, avec une limite haute plus basse que chez les autres sujets.

## 2. Données, contrôles et écarts à vos mesures

**VALIDATION est restée fermée pendant toute l'étape 4A.** Aucune donnée de VALIDATION n'a été lue. `calib4a.charger` refuse cette partition. Seules les lignes VALIDATION de `PLAUSIBILITE_PRIOR.csv`, déjà publiées en 3C, servent aux proportions de (h) et aux jeux de paramètres des panels de (a) à (f), avec des états simulés.

`donnees_privees` a été lu en lecture seule, uniquement `TRAIN_CAL` et `DEV_CAL`, avec votre accord. `patients.pkl`, qui contient les identifiants, n'a pas été ouvert. Les livrables ne portent que la partition et l'indice anonyme.

**Contrôle avant profils** (`G0_CONTROLE.json`). La réoptimisation des quatre paramètres, avec l'objectif, les bornes et les départs de 3C, redonne le CSV. Écart absolu maximal : **4,9e-7** sur 10 sujets et 5,0e-7 sur les 30, pour une tolérance de 5,1e-7, qui est l'arrondi du CSV à six décimales. Le contrôle passe.
- J'ai lu « sans contrainte » comme « sans paramètre fixé », puisque les bornes de 3C devaient rester. En retirant aussi les bornes, les 15 sujets à optimum intérieur ne bougent pas (écart log maximal 2,9e-3). Les 15 autres quittent la borne pour un gain de coût d'au plus 2,1 %.
- Huit départs aléatoires par sujet ne trouvent aucun meilleur optimum (gain relatif maximal 1,9e-12).

**Écarts entre vos mesures préliminaires et les miennes**

| Mesure | Vous | Ici | Lecture |
|---|---|---|---|
| Coefficients, GL2 contre GL8 | 3e-9 | médiane 4,7e-9, max 2,4e-7 | Confirmée en ordre de grandeur pour un cas typique ; jusqu'à deux ordres de plus dans les cas réactifs |
| Erreur totale du prior | 1,24e-4 | médiane 7,72e-5, 5 à 95 % : 5,2e-6 à 4,8e-4, max 2,0e-3 | Confirmée en ordre de grandeur ; 64 % des cas sont dessous |
| Opérateur capteur | 2e-13 | 4,5e-12 à rtol 1e-11 ; 6,0e-14 à rtol 1e-13 | Non reproduite à la tolérance prescrite : l'écart mesure la référence, pas l'opérateur |
| Résidu de la forme faible | 7e-4 | 4,2e-4 en médiane sur 24 pas, 3,5e-5 sur 1 pas | Confirmée en ordre de grandeur pour les fenêtres larges |
| SG à une borne | 19 % | 19,9 % | Arrondi : 20 % plutôt que 19 % |

**Trois précisions sur le mandat**
- Le CSV compte 911 lignes, soit 910 sujets et une ligne `population_3B`, exclue des proportions.
- `ode_prior` ne représente pas Gp comme affine. Elle avance par un pas exponentiel à taux et source moyennés. L'hypothèse affine n'intervient que dans la forme faible et dans le capteur.
- `ode_prior` rend du float32, soit un arrondi de 4,5e-7 en médiane. Les erreurs ci-dessous viennent d'une copie float64 au texte par ailleurs identique ; les deux versions figurent dans `A_QUADRATURE.csv`.

## 3. (a) Ordre de quadrature

Panel de 300 cas : paramètres de sujets du CSV, états initiaux simulés, graine fixe. L'erreur de quadrature est l'écart à GL20.

| Ordre | Coefficients (a, b, c), médiane | max | Prior, quadrature seule, médiane | max | Prior, erreur totale, médiane | max | Coût (ms) |
|---|---|---|---|---|---|---|---|
| GL1 | 3,5e-5 | 4,7e-4 | 1,1e-4 | 2,0e-3 | 1,0e-4 | 3,1e-3 | 2,47 |
| GL2 | 4,7e-9 | 2,4e-7 | 1,2e-8 | 1,1e-6 | 7,7e-5 | 2,0e-3 | 2,78 |
| GL3 | 3,6e-13 | 5,3e-10 | 7,9e-13 | 1,4e-9 | 7,7e-5 | 2,0e-3 | 3,00 |
| GL4 | 1,1e-16 | 3,8e-13 | 1,8e-15 | 7,8e-13 | 7,7e-5 | 2,0e-3 | 3,19 |
| GL5 | 1,1e-16 | 4,4e-16 | 1,8e-15 | 5,3e-15 | 7,7e-5 | 2,0e-3 | 3,46 |
| GL6 | 1,1e-16 | 6,7e-16 | 1,8e-15 | 5,3e-15 | 7,7e-5 | 2,0e-3 | 3,79 |
| GL7 | 1,1e-16 | 6,7e-16 | 1,8e-15 | 7,1e-15 | 7,7e-5 | 2,0e-3 | 4,08 |
| GL8 | 1,1e-16 | 6,7e-16 | 1,8e-15 | 7,1e-15 | 7,7e-5 | 2,0e-3 | 4,37 |

Coût : `factors` sur 1 000 origines, meilleur temps de 30 répétitions, propre à cette machine. Figure : `figures\a_quadrature.png`.

| Cas | GL2 contre GL8, coefficients | Erreur totale à GL2 | à GL5 |
|---|---|---|---|
| controle_g3 | 2,9e-7 | 1,62e-4 | 1,62e-4 |
| nominal_1U_18g | 7,3e-8 | 5,53e-4 | 5,53e-4 |
| population_6U_60g | 1,1e-7 | 7,25e-5 | 7,26e-5 |
| reactif_6U_60g | 5,8e-7 | 9,40e-4 | 9,38e-4 |

**Conclusion.** À partir de GL2, l'erreur totale ne bouge plus. Le rapport entre erreur de quadrature et erreur totale à GL2 vaut 1,5e-4 en médiane et 1,0 % au pire. GL4 est déjà à 7,8e-13 au pire et GL5 à la précision machine : GL6 à GL8 n'apportent rien. Passer de GL5 à GL2 économise 20 % du temps de `factors`, et à GL3 13 %. Ce gain est modeste et bruité : de 20 à 28 % pour GL2 et de 13 à 24 % pour GL3 sur trois exécutions, relevées à la main dans la console. GL3 est un choix prudent, car son erreur maximale (1,4e-9) reste très en dessous de l'arrondi float32.

## 4. (b) Pas de discrétisation

`factors_h` et `sensor_matrix_h` généralisent le pas. À h = 5, l'écart aux originales est de 0 pour `factors`, 0 avec débit variable et sauts, 0 pour le capteur (`B_PAS.json`, clé `reproduction_h5`) : l'identité est exacte, au bit près.

Erreur maximale sur Gp, horizon 120 min, aux nœuds communs à tous les pas :

| Cas | h = 20 | h = 10 | h = 5 | h = 2,5 | h = 1,25 | p global | p, dernier pas |
|---|---|---|---|---|---|---|---|
| controle_g3 | 2,6e-3 | 6,5e-4 | 1,6e-4 | 4,0e-5 | 1,0e-5 | 1,999 | 2,000 |
| nominal_1U_18g | 8,4e-3 | 2,1e-3 | 5,2e-4 | 1,3e-4 | 3,2e-5 | 2,005 | 2,000 |
| population_6U_60g | 1,2e-3 | 2,9e-4 | 7,3e-5 | 1,8e-5 | 4,5e-6 | 2,000 | 2,000 |
| reactif_6U_60g | 1,5e-2 | 3,8e-3 | 9,3e-4 | 2,3e-4 | 5,8e-5 | 2,010 | 2,001 |
| evenement_40min | 1,9e-2 | 4,6e-3 | 1,1e-3 | 2,8e-4 | 7,1e-5 | 2,007 | 2,000 |
| panel_300_mediane | 1,2e-3 | 3,1e-4 | 7,7e-5 | 1,9e-5 | 4,8e-6 | 2,000 | 2,000 |
| panel_300_max | 3,1e-2 | 7,8e-3 | 2,0e-3 | 4,9e-4 | 1,2e-4 | 2,001 | 2,000 |

Erreur maximale sur Gs (prior puis opérateur capteur) :

| Cas | h = 20 | h = 10 | h = 5 | h = 2,5 | h = 1,25 | p global | p, dernier pas |
|---|---|---|---|---|---|---|---|
| controle_g3 | 8,5e-3 | 2,1e-3 | 5,4e-4 | 1,3e-4 | 3,4e-5 | 1,997 | 2,000 |
| nominal_1U_18g | 1,6e-2 | 4,2e-3 | 1,1e-3 | 2,6e-4 | 6,6e-5 | 1,982 | 1,999 |
| population_6U_60g | 6,5e-3 | 1,4e-3 | 3,4e-4 | 8,4e-5 | 2,1e-5 | 2,063 | 2,004 |
| reactif_6U_60g | 4,5e-2 | 9,7e-3 | 2,3e-3 | 5,7e-4 | 1,4e-4 | 2,071 | 2,004 |
| evenement_40min | 3,1e-2 | 8,1e-3 | 2,0e-3 | 5,1e-4 | 1,3e-4 | 1,989 | 1,999 |
| panel_300_mediane | 9,4e-3 | 2,4e-3 | 6,2e-4 | 1,5e-4 | 3,9e-5 | 1,983 | 1,999 |
| panel_300_max | 9,7e-2 | 2,5e-2 | 6,2e-3 | 1,5e-3 | 3,9e-4 | 1,995 | 2,000 |

Figure : `figures\b_convergence_pas.png`.

**Conclusion : p = 2.** Sur les 300 cas, l'ordre de Gp entre 2,5 et 1,25 min va de 1,9999 à 2,0002 (5 à 95 %). C'est l'ordre attendu : moyenner le taux r et la source s laisse une erreur locale h³(r s′ − r′ s)/12. Au pas de 5 min, l'erreur sur Gs est environ 8 fois celle de Gp en médiane, car l'interpolation affine du capteur s'y ajoute.

Portée : les événements tombent sur des nœuds. Un événement placé à l'intérieur d'un pas n'a pas été testé.

## 5. (c) Opérateur capteur

Erreur maximale pour Gp affine par morceaux, 100 trajectoires aléatoires par tauC, rtol = 1e-11 :

| tauC (min) | 5 min | 10 min | 15 min | 30 min | 60 min | 90 min | 120 min |
|---|---|---|---|---|---|---|---|
| 5 | 3,7e-12 | 4,2e-12 | 4,5e-12 | 4,5e-12 | 4,2e-12 | 4,2e-12 | 4,5e-12 |
| 6,5 | 3,5e-12 | 3,9e-12 | 4,3e-12 | 3,9e-12 | 3,8e-12 | 3,3e-12 | 4,2e-12 |
| 8,2237 | 3,0e-12 | 3,5e-12 | 3,8e-12 | 4,3e-12 | 4,2e-12 | 3,7e-12 | 4,5e-12 |
| 10 | 2,8e-12 | 3,4e-12 | 3,8e-12 | 3,2e-12 | 3,7e-12 | 3,0e-12 | 3,7e-12 |
| 13 | 2,2e-12 | 3,6e-12 | 4,4e-12 | 3,1e-12 | 3,2e-12 | 3,1e-12 | 3,4e-12 |
| 16 | 2,0e-12 | 2,9e-12 | 3,5e-12 | 2,8e-12 | 2,8e-12 | 2,5e-12 | 3,6e-12 |
| 20 | 1,7e-12 | 1,8e-12 | 1,7e-12 | 1,8e-12 | 1,4e-12 | 1,6e-12 | 1,7e-12 |

La même mesure avec rtol = 1e-13 et atol = 1e-14 tombe à 6,0e-14 au plus. L'erreur suit la tolérance de la référence : **l'exactitude annoncée est confirmée à la précision machine** (`C_CAPTEUR.json`, clé `affine_max_rtol1e13`). Elle varie peu avec tauC et l'horizon, d'un facteur inférieur à 4.

Sur le Gp exact du système, non affine entre les nœuds, l'erreur est celle de l'interpolation (60 cas par tauC) :

| tauC (min) | 5 min | 10 min | 15 min | 30 min | 60 min | 90 min | 120 min |
|---|---|---|---|---|---|---|---|
| 5 | 4,5e-3 | 5,7e-3 | 5,6e-3 | 4,1e-3 | 3,4e-3 | 2,1e-3 | 1,7e-3 |
| 6,5 | 3,9e-3 | 5,2e-3 | 5,4e-3 | 4,3e-3 | 3,4e-3 | 2,2e-3 | 1,7e-3 |
| 8,2237 | 3,3e-3 | 4,7e-3 | 5,1e-3 | 4,4e-3 | 3,5e-3 | 2,3e-3 | 1,7e-3 |
| 10 | 2,8e-3 | 4,2e-3 | 4,8e-3 | 4,4e-3 | 3,5e-3 | 2,4e-3 | 1,7e-3 |
| 13 | 2,3e-3 | 3,6e-3 | 4,3e-3 | 4,3e-3 | 3,6e-3 | 2,5e-3 | 1,7e-3 |
| 16 | 1,9e-3 | 3,1e-3 | 3,8e-3 | 4,1e-3 | 3,5e-3 | 2,6e-3 | 1,6e-3 |
| 20 | 1,6e-3 | 2,7e-3 | 3,3e-3 | 3,9e-3 | 3,5e-3 | 2,7e-3 | 1,7e-3 |

La médiane typique est de 3,9e-4. Figure : `figures\c_capteur.png`.

## 6. (d) Forme faible

Panel de 100 trajectoires exactes, h = 5 min, bruit gaussien σ = 0,1 mmol/L sur les nœuds de Gp. « Résidu brut » est la sortie de `rolled` ; les taux la divisent par la durée de la fenêtre.

| Fenêtre (pas) | Résidu brut max, médiane (mmol/L) | max | Taux RMS (mmol/L/min) | Bruit RMS | Bruit théorique √2σ/(nh) | Signal/bruit, kappa_I × 1,5 | kappa_M × 1,5 |
|---|---|---|---|---|---|---|---|
| 1 | 3,5e-5 | 4,8e-4 | 4,0e-6 | 2,83e-2 | 2,83e-2 | 0,34 | 0,14 |
| 3 | 9,7e-5 | 1,4e-3 | 3,9e-6 | 9,43e-3 | 9,43e-3 | 1,04 | 0,43 |
| 6 | 1,7e-4 | 2,8e-3 | 3,8e-6 | 4,73e-3 | 4,71e-3 | 2,10 | 0,85 |
| 12 | 3,0e-4 | 5,2e-3 | 3,5e-6 | 2,37e-3 | 2,36e-3 | 4,18 | 1,68 |
| 24 | 4,2e-4 | 7,8e-3 | 3,5e-6 | 1,21e-3 | 1,18e-3 | 8,21 | 3,34 |

Résidu brut maximal sur les quatre cas nommés :

| Cas | 1 pas | 3 | 6 | 12 | 24 |
|---|---|---|---|---|---|
| controle_g3 | 8,7e-5 | 2,2e-4 | 3,9e-4 | 6,8e-4 | 9,3e-4 |
| nominal_1U_18g | 1,7e-4 | 3,7e-4 | 4,5e-4 | 8,3e-4 | 6,7e-4 |
| population_6U_60g | 2,1e-5 | 4,8e-5 | 5,6e-5 | 7,6e-5 | 2,9e-5 |
| reactif_6U_60g | 4,7e-4 | 1,1e-3 | 1,3e-3 | 1,1e-3 | 2,4e-4 |

**Le résidu ne s'annule pas exactement.** `rolled` suppose Gp affine entre les nœuds. L'écart par pas vaut environ r·Gp″·h³/12, donc le taux est d'ordre 2 en h. C'est une erreur de discrétisation, pas un défaut de code.

Comparaison à la collocation :

| Résidu | Discrétisation RMS à h = 5 | Bruit RMS | Discrétisation / bruit | Signal/bruit kappa_I | Ordre p en h |
|---|---|---|---|---|---|
| Collocation, différence avant | 5,5e-4 | 2,77e-2 | 2,0e-2 | 0,37 | 1,01 |
| Collocation, différence centrée | 1,5e-5 | 1,42e-2 | 1,1e-3 | 0,69 | 1,97 |
| Trapèze, 1 pas | 7,8e-6 | 2,83e-2 | 2,8e-4 | 0,34 | 2,00 |
| Trapèze moyenné, 24 pas (témoin) | 5,1e-6 | 1,21e-3 | 4,3e-3 | 8,22 | — |
| Forme faible, 1 pas | 4,0e-6 | 2,83e-2 | 1,4e-4 | 0,34 | 2,00 |
| Forme faible, 24 pas | 3,5e-6 | 1,21e-3 | 2,9e-3 | 8,21 | — |

**Ce que la forme faible apporte**
- **Discrétisation :** à fenêtre d'un pas, son erreur est 137 fois plus petite que celle de la différence avant, 3,8 fois plus petite que celle de la différence centrée et 1,9 fois plus petite que celle du trapèze.
- **Bruit :** à un pas, elle n'apporte rien contre la différence avant. Le bruit baisse ensuite en 1/n, car la somme des défauts se télescope, soit 23 fois moins sur 24 pas.
- **Origine du gain :** une collocation trapèze moyennée sur la même fenêtre a le même bruit et le même signal/bruit. La robustesse vient donc de l'agrégation. Une phrase d'article qui l'attribuerait à la formulation intégrale serait inexacte.
- **Ordre de grandeur :** à h = 5 min, le bruit domine la discrétisation pour toutes les largeurs.

Figure : `figures\d_forme_faible.png`.

## 7. (e) Propriétés structurelles

Hypothèses : SG > 0, kappa_I ≥ 0, kappa_M ≥ 0, Gref > 0, états des cascades ≥ 0, débit basal ≥ 0, ancre g₀ > 0.

**Lemme 1 (signe des coefficients).** Les coefficients a, b sont strictement positifs, et c aussi.
*Démonstration.* La matrice de `cascade_matrix` a ses termes hors diagonale ≥ 0. Son exponentielle est donc ≥ 0, et l'action x et l'apparition m restent ≥ 0. Alors r = SG + kappa_I·x ≥ SG > 0 et s = SG·Gref + kappa_M·m/tauG > 0. Les nœuds et poids de Gauss-Legendre sont strictement intérieurs et positifs. ∎

**Lemme 2 (positivité et encadrement du prior).** Avec R = a + b, Gp(j+1) = e^(−R)·Gp(j) + (1 − e^(−R))·c/R. Donc Gp > 0, et Gp reste entre min(g₀, min c/R) et max(g₀, max c/R).
*Démonstration.* Par le lemme 1, R > 0 : c'est une combinaison convexe de deux nombres positifs. On conclut par récurrence. ∎
*Portée.* L'égalité vaut tant que le plancher 1e-20 du code est inactif (voir les réserves). S'il agit, Gp reste positif, mais l'encadrement n'est plus garanti.

**Lemme 3 (ancrage).** Gp(0) = g₀ exactement, avant et après correction.
*Démonstration.* La première colonne est l'ancre elle-même, et la correction ne s'applique qu'aux colonnes suivantes. ∎

**Lemme 4 (correction).** Pour tout z réel, exp(−1,2) < exp(1,2·tanh z) < exp(1,2), et le facteur vaut 1 en z = 0. La correction conserve donc la positivité.
*Démonstration.* |tanh z| < 1 et l'exponentielle est strictement croissante. ∎

**Lemme 5 (capteur).** Les poids de A et rho sont ≥ 0 et, pour chaque horizon, leur somme vaut 1. Gs est donc une moyenne pondérée de Gp et de Gs(0), et reste positif.
*Démonstration.* Avec q = 5/tauC et ρ = e^(−q), c = 1 − (1 − ρ)/q > 0 et a = (1 − ρ)/q − ρ > 0 pour q > 0. De plus a + c + ρ = 1, et on conclut par récurrence. ∎

| Contrôle numérique | Enveloppe du CSV | Boîte complète des bornes P5 |
|---|---|---|
| États tirés | 400000 | 400000 |
| Gp ≤ 0 (float64 et float32) | 0 | 0 |
| Gp minimal | 4,9e-2 | 2,1e-3 |
| Ancrages inexacts (float64 / float32) | 0 / 0 | 0 / 0 |
| Plancher 1e-20 atteint | 0 | 55340 |
| Écart maximal à la récurrence directe | 4,3e-13 | 7,3e1 |

Encadrement : 5000004 valeurs de z, 0 hors bornes en float64 et 0 en float32. Somme des poids du capteur : écart à 1 de 2,2e-16 au plus.

**Deux réserves**
- **L'inégalité stricte du lemme 4 devient large en machine.** tanh sature à ±1, et 684089 valeurs atteignent exactement la borne. En float32, la borne arrondie dépasse exp(1,2) de 7,4e-8.
- **`ode_prior` contient un plancher `np.maximum(cumprod, 1e-20)` qui peut fausser la solution.** Il agit si la somme des a + b dépasse 46,1. Gp reste positif, mais l'écart à la récurrence directe monte à 73 mmol/L dans la boîte P5 avec des états extrêmes. Le cas ne se produit ni dans l'enveloppe du CSV ni sur le panel réaliste, où la somme maximale est de 3,8. `prior_and_sensor` de v5_final.py, sans plancher, évite ce risque.

## 8. (f) Identifiabilité structurelle

Sensibilités dGs/d log p, donc en mmol/L par unité logarithmique. L'état initial des cascades est recalculé depuis l'historique des entrées pour chaque jeu de cinétiques.

**Pas des différences finies** (jeu réactif, six expériences) :

| Pas → pas suivant | Écart relatif max | Paramètre concerné |
|---|---|---|
| 1e-1 → 3e-2 | 3,2e-3 | tauG |
| 3e-2 → 1e-2 | 2,9e-4 | tauG |
| 1e-2 → 3e-3 | 3,3e-5 | tauG |
| 3e-3 → 1e-3 | 2,9e-6 | tauG |
| 1e-3 → 3e-4 | 3,6e-7 | tauG |
| 3e-4 → 1e-4 | 4,4e-7 | tauG |
| 1e-4 → 1e-5 | 8,7e-6 | tauI |
| 1e-5 → 1e-6 | 8,4e-5 | tauI |

L'écart décroît en δ² jusque vers 1e-3, puis le bruit de la référence reprend pour les petits pas. Pas retenu : 1e-3. Bruit numérique de la matrice, en norme 2 : 2,8e-6.

**Valeurs singulières**

| Jeu | Matrice | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | cond. (9 paramètres) | cond. (4 estimés) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| population_3B | une trajectoire (7 × 9) | 4,4e0 | 3,6e-1 | 1,3e-1 | 3,6e-2 | 4,5e-3 | 1,3e-4 | 3,0e-6 | 0 | 0 | ∞ | 500,4 |
| population_3B | six expériences (42 × 9) | 1,0e1 | 3,1e0 | 2,1e0 | 1,2e0 | 6,5e-1 | 4,2e-1 | 1,1e-1 | 1,5e-2 | 6,3e-4 | 1,7e4 | 15,0 |
| reactif | une trajectoire (7 × 9) | 1,1e1 | 1,5e0 | 6,6e-1 | 1,4e-1 | 2,7e-2 | 7,6e-4 | 1,3e-5 | 0 | 0 | ∞ | 186,9 |
| reactif | six expériences (42 × 9) | 2,1e1 | 6,4e0 | 6,0e0 | 3,5e0 | 2,7e0 | 7,8e-1 | 5,2e-1 | 6,6e-2 | 2,9e-3 | 7,2e3 | 6,7 |
| reactif | six expériences, état initial figé | 2,1e1 | 6,5e0 | 4,8e0 | 3,4e0 | 2,3e0 | 1,4e0 | 7,7e-1 | 3,8e-1 | 2,0e-1 | 1,0e2 | 6,7 |

**Combinaisons les moins identifiables** (six expériences) :

| Jeu, vecteur | kappa_I | kappa_M | Gref | SG | ke | p2 | tauI | tauG | tauC |
|---|---|---|---|---|---|---|---|---|---|
| population_3B, v9 | -0,10 | 0,00 | 0,00 | -0,00 | -0,11 | 0,89 | 0,43 | 0,00 | -0,00 |
| population_3B, v8 | 0,71 | -0,03 | 0,00 | -0,00 | 0,69 | 0,10 | 0,14 | -0,03 | 0,01 |
| population_3B, v7 | 0,28 | 0,60 | 0,07 | -0,08 | -0,28 | -0,17 | 0,34 | 0,57 | -0,05 |
| reactif, v9 | -0,10 | 0,00 | 0,01 | -0,01 | -0,11 | 0,89 | 0,43 | 0,00 | -0,00 |
| reactif, v8 | 0,71 | -0,01 | 0,01 | -0,01 | 0,69 | 0,10 | 0,14 | -0,02 | 0,01 |
| reactif, v7 | 0,30 | 0,41 | 0,25 | -0,28 | -0,35 | -0,22 | 0,43 | 0,43 | -0,25 |

- **Une trajectoire seule** a sept sorties pour neuf paramètres. Deux directions au moins sont donc nulles par construction.
- **Avec six expériences**, la plus petite valeur singulière dépasse nettement le bruit numérique : le modèle est localement identifiable en théorie. Il ne l'est pas en pratique, car avec 0,1 mmol/L de bruit l'écart-type le long de v9 serait de 115 unités log en médiane sur 60 sujets.
- **v9 : p2 et tauI augmentent ensemble.** Le temps de transit 2·tauI + 1/ke + 1/p2 reste constant. Cosinus entre les colonnes p2 et tauI : -0,9995.
- **v8 : kappa_I et ke augmentent ensemble.** Seul le gain kappa_I/ke est vu. Cosinus : -0,9994.

**Symétrie exacte.** De l'insuline à X, la fonction de transfert est kappa_I·p2 / [tauI²·(s + 1/tauI)²·(s + ke)·(s + p2)]. L'échange (kappa_I, ke, p2) → (kappa_I·p2/ke, p2, ke) la laisse inchangée. L'écart mesuré sur Gs est d'au plus 1,0e-9 mmol/L, contre 4,8 au moins si l'on échange ke et p2 sans ajuster kappa_I (`F2_SYMETRIE.json`). Le modèle n'est donc pas globalement identifiable si les cinétiques sont libres. Cela vaut quand les cascades partent d'un régime basal ou du repos.

**Conditionnement sur 60 sujets** (six expériences, 5 %, médiane, 95 %) : 5,6e3, 1,6e4, 1,7e6 pour les neuf paramètres ; 7, 27, 1438 pour les quatre estimés. **Fixer les cinétiques est justifié du point de vue numérique.** Les valeurs élevées du second groupe viennent des sujets à gain quasi nul, dont la sensibilité en log s'annule.

Matrices complètes : `SENSIBILITE.csv`. Figure : `figures\f_sensibilite.png`.

## 9. (g) Identifiabilité pratique

30 sujets, tirage simple parmi les 773 de TRAIN et DEV, graine 20261223, sans stratification. Objectif I0, bornes et fenêtre de 14 jours valides de 3C, 100 origines par sujet.

**Seuil à 95 %.** Les horizons d'une même origine et les origines d'un même jour sont corrélés. Le seuil χ² usuel serait trop étroit. Il est multiplié par un facteur d'échelle estimé par blocs de 24 h (14 à 22 blocs par sujet), avec un quantile de Student. Les limites iid figurent dans `sorties\G_IC_30.csv` pour comparaison.

| Paramètre | Intervalles fermés | Ouverts vers le bas | dont optimum à la borne | dont optimum intérieur | Ouverts vers le haut | Rapport haut/bas médian (fermés) | Inflation du seuil (blocs/iid) |
|---|---|---|---|---|---|---|---|
| kappa_I | 15/30 | 15 | 6 | 9 | 0 | 6,0 | 2,3 |
| kappa_M | 13/30 | 17 | 4 | 13 | 0 | 6,0 | 2,5 |
| Gref | 29/30 | 1 | 0 | 1 | 0 | 2,3 | 2,3 |
| SG | 14/30 | 16 | 6 | 10 | 0 | 3,1 | 2,2 |

- **4 sujets sur 30** ont leurs quatre intervalles fermés.
- **Aucun intervalle n'est ouvert vers le haut.** Les données excluent toujours les grands gains, mais souvent pas un gain nul.
- **Le défaut n'est pas dû au seul seuil corrigé.** Avec le seuil iid, plus étroit, 11 profils de kappa_I, 9 de kappa_M et 13 de SG restent ouverts.
- **Les intervalles fermés sont larges :** le rapport entre limite haute et limite basse est d'environ 6 pour les deux gains.

**Intervalles à 95 % par sujet.** « * » : optimum à une borne. « ≤ » : intervalle ouvert, la valeur affichée est la borne de P5.

| Sujet | kappa_I | kappa_M | Gref | SG |
|---|---|---|---|---|
| DEV 5 | 0,0144 [≤ 1,0e-4 ; 0,0353] | 0,0098 [≤ 1,0e-4 ; 0,0252] | 7,0 [5,0 ; 21,6] | 0,0078 [≤ 0,0020 ; 0,0195] |
| DEV 31 | 1,0e-4* [≤ 1,0e-4 ; 0,0064] | 0,0054 [≤ 1,0e-4 ; 0,0163] | 5,9 [2,5 ; 10,0] | 0,0036 [≤ 0,0020 ; 0,0055] |
| TRAIN 12 | 0,0537 [0,0300 ; 0,0713] | 0,0343 [0,0065 ; 0,0577] | 20,1 [9,8 ; 28,4] | 0,0023 [≤ 0,0020 ; 0,0071] |
| TRAIN 46 | 1,0e-4* [≤ 1,0e-4 ; 0,0103] | 0,0103 [≤ 1,0e-4 ; 0,0354] | 7,1 [5,9 ; 11,4] | 0,0044 [≤ 0,0020 ; 0,0063] |
| TRAIN 56 | 0,0098 [≤ 1,0e-4 ; 0,0278] | 0,0209 [≤ 1,0e-4 ; 0,0583] | 7,8 [5,7 ; 16,2] | 0,0046 [≤ 0,0020 ; 0,0115] |
| TRAIN 81 | 0,0078 [≤ 1,0e-4 ; 0,0155] | 0,0084 [6,0e-4 ; 0,0150] | 8,2 [6,8 ; 11,9] | 0,0093 [0,0033 ; 0,0175] |
| TRAIN 87 | 0,0091 [0,0026 ; 0,0153] | 0,0323 [0,0152 ; 0,0529] | 6,8 [5,4 ; 12,9] | 0,0061 [0,0027 ; 0,0103] |
| TRAIN 91 | 0,0196 [2,3e-4 ; 0,0446] | 0,0217 [≤ 1,0e-4 ; 0,0571] | 7,8 [5,9 ; 16,5] | 0,0072 [0,0036 ; 0,0113] |
| TRAIN 105 | 0,0162 [0,0061 ; 0,0255] | 0,0251 [0,0052 ; 0,0451] | 6,7 [5,5 ; 10,0] | 0,0048 [0,0026 ; 0,0074] |
| TRAIN 135 | 0,0031 [≤ 1,0e-4 ; 0,0143] | 0,0070 [≤ 1,0e-4 ; 0,0233] | 7,2 [5,7 ; 14,3] | 0,0063 [0,0032 ; 0,0094] |
| TRAIN 138 | 0,0595 [0,0310 ; 0,0916] | 0,0231 [0,0043 ; 0,0448] | 7,6 [6,2 ; 10,6] | 0,0075 [0,0029 ; 0,0123] |
| TRAIN 256 | 0,0455 [0,0272 ; 0,0638] | 0,0228 [0,0025 ; 0,0436] | 11,2 [8,0 ; 22,3] | 0,0045 [≤ 0,0020 ; 0,0100] |
| TRAIN 381 | 1,0e-4* [≤ 1,0e-4 ; 0,0046] | 0,0099 [0,0059 ; 0,0146] | 4,6 [4,1 ; 5,1] | 0,0085 [0,0041 ; 0,0120] |
| TRAIN 391 | 1,0e-4* [≤ 1,0e-4 ; 0,0160] | 7,2e-4 [≤ 1,0e-4 ; 0,0164] | 5,1 [4,8 ; 5,8] | 0,0158 [0,0062 ; 0,0277] |
| TRAIN 396 | 1,0e-4* [≤ 1,0e-4 ; 0,0033] | 0,0023 [3,0e-4 ; 0,0043] | 6,1 [5,7 ; 6,5] | 0,0077 [0,0053 ; 0,0102] |
| TRAIN 402 | 0,0565 [0,0275 ; 0,0884] | 1,0e-4* [≤ 1,0e-4 ; 0,0060] | 12,3 [9,1 ; 20,7] | 0,0043 [≤ 0,0020 ; 0,0072] |
| TRAIN 428 | 0,0055 [0,0019 ; 0,0117] | 2,4e-4 [≤ 1,0e-4 ; 0,0073] | 7,5 [5,5 ; 13,9] | 0,0045 [0,0021 ; 0,0065] |
| TRAIN 483 | 1,6e-4 [≤ 1,0e-4 ; 0,0054] | 0,0354 [≤ 1,0e-4 ; 0,0862] | 5,3 [4,3 ; 6,7] | 0,0049 [0,0021 ; 0,0074] |
| TRAIN 551 | 0,0028 [≤ 1,0e-4 ; 0,0114] | 0,0018 [≤ 1,0e-4 ; 0,0055] | 6,7 [6,3 ; 7,3] | 0,0148 [0,0097 ; 0,0229] |
| TRAIN 554 | 0,0102 [0,0035 ; 0,0155] | 0,0094 [≤ 1,0e-4 ; 0,0181] | 13,6 [7,8 ; 18,5] | 0,0020* [≤ 0,0020 ; 0,0055] |
| TRAIN 555 | 0,0075 [0,0016 ; 0,0139] | 0,0108 [≤ 1,0e-4 ; 0,0309] | 9,4 [7,1 ; 11,8] | 0,0020* [≤ 0,0020 ; 0,0040] |
| TRAIN 576 | 0,0112 [4,2e-4 ; 0,0225] | 1,0e-4* [≤ 1,0e-4 ; 0,0284] | 20,5 [9,7 ; 32,7] | 0,0020* [≤ 0,0020 ; 0,0032] |
| TRAIN 583 | 0,0138 [≤ 1,0e-4 ; 0,0253] | 0,0190 [0,0063 ; 0,0300] | 3,8 [≤ 2,0 ; 6,4] | 0,0022 [≤ 0,0020 ; 0,0053] |
| TRAIN 615 | 0,0022 [≤ 1,0e-4 ; 0,0111] | 1,0e-4* [≤ 1,0e-4 ; 0,0163] | 6,4 [2,3 ; 13,1] | 0,0029 [≤ 0,0020 ; 0,0051] |
| TRAIN 620 | 1,0e-4* [≤ 1,0e-4 ; 0,0034] | 0,0080 [0,0038 ; 0,0136] | 5,9 [3,6 ; 8,4] | 0,0033 [≤ 0,0020 ; 0,0063] |
| TRAIN 636 | 0,0105 [0,0024 ; 0,0183] | 0,0115 [0,0035 ; 0,0208] | 7,2 [3,0 ; 12,0] | 0,0020* [≤ 0,0020 ; 0,0039] |
| TRAIN 638 | 1,6e-4 [≤ 1,0e-4 ; 0,0068] | 1,0e-4* [≤ 1,0e-4 ; 0,0128] | 6,9 [6,4 ; 8,5] | 0,0086 [0,0059 ; 0,0115] |
| TRAIN 642 | 0,0394 [0,0101 ; 0,0615] | 0,0283 [0,0089 ; 0,0466] | 17,0 [6,8 ; 25,1] | 0,0020* [≤ 0,0020 ; 0,0068] |
| TRAIN 677 | 0,0165 [0,0081 ; 0,0255] | 0,0103 [≤ 1,0e-4 ; 0,0285] | 13,3 [8,3 ; 17,9] | 0,0020* [≤ 0,0020 ; 0,0043] |
| TRAIN 693 | 0,0200 [0,0039 ; 0,0356] | 0,0204 [0,0138 ; 0,0276] | 6,4 [5,3 ; 9,1] | 0,0080 [0,0032 ; 0,0144] |

Profils complets : `PROFILS.csv`. Figure : `figures\g_profils.png`.

Limites : la couverture réelle de ces intervalles n'a pas été contrôlée par simulation. Pour un optimum à une borne, la loi limite n'est pas celle utilisée ; le seuil y est probablement prudent. Le facteur d'échelle est lui-même estimé sur peu de blocs, donc incertain pour un sujet donné.

## 10. (h) Identifiabilité et valeurs estimées

**Proportions**

| Quantité | Mandat | TRAIN (696) | DEV (77) | VALIDATION (137) | 910 sujets | IC 95 % (910) |
|---|---|---|---|---|---|---|
| kappa_I à une borne | 17 % | 17,4 % | 18,2 % | 16,1 % | 17,3 % | 14,9 % à 19,9 % |
| kappa_M à une borne | 21 % | 21,3 % | 18,2 % | 19,0 % | 20,7 % | 18,1 % à 23,4 % |
| SG à une borne | 19 % | 19,8 % | 16,9 % | 21,9 % | 19,9 % | 17,3 % à 22,6 % |
| Gref à une borne | — | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % à 0,4 % |
| Au moins une borne | — | 51,9 % | 50,6 % | 50,4 % | 51,5 % | 48,2 % à 54,8 % |
| Sensibilité à 1 U entre 0,5 et 6 | 23 % | 22,8 % | 22,1 % | 20,4 % | 22,4 % | 19,7 % à 25,3 % |

Critère de 3C : à moins de 1 % relatif d'une borne. Vos proportions correspondent à TRAIN. Elles tiennent sur les 910 sujets, à l'arrondi de SG près. 51,5 % des sujets touchent au moins une borne.

**15 des 30 sujets touchent une borne**, au-dessus de votre seuil de 8. L'échantillon complémentaire de 15 sujets n'était donc pas requis et n'a pas été fait. J'ai ajouté une annexe de 150 autres sujets tirés au hasard, sans recouvrement, pour gagner en puissance. **Elle n'était pas demandée, et elle n'est jamais mélangée aux 30.**

**Précaution.** Un paramètre estimé à sa borne basse a par construction un profil ouvert vers le bas. Tester ce lien serait tautologique. Les tests portent donc sur les autres paramètres (T2), sur la sensibilité (T3) et sur la limite haute de l'intervalle (T4).

| Test | 30 sujets | p | p Holm | Annexe, 150 autres | p | p Holm |
|---|---|---|---|---|---|---|
| T2, profil de kappa_I ouvert : sujets avec un autre paramètre à la borne contre sans | 2/9 contre 7/15 | 0,389 | 1,000 | 31/59 contre 39/69 | 0,723 | 1,000 |
| T2, idem kappa_M | 6/11 contre 7/15 | 1,000 | 1,000 | 20/45 contre 35/69 | 0,568 | 1,000 |
| T2, idem SG | 5/9 contre 5/15 | 0,403 | 1,000 | 11/50 contre 33/69 | 0,0042 | 0,013 |
| T3, profil de kappa_I ouvert vers le bas : sensibilité hors [0,5 ; 6] contre dedans | 15/23 contre 0/7 | 0,0063 | 0,038 | 89/120 contre 3/30 | < 1e-4 | < 1e-4 |
| T3, restreint aux kappa_I intérieurs | 9/17 contre 0/7 | 0,022 | 0,112 | 67/98 contre 3/30 | < 1e-4 | < 1e-4 |
| T4, limite haute médiane de kappa_I : à la borne contre intérieur | 0,0055 contre 0,0239 | 0,0010 | 0,0070 | 0,0097 contre 0,0211 | < 1e-4 | 0,0001 |
| T4, idem kappa_M | 0,0145 contre 0,0281 | 0,108 | 0,431 | 0,0101 contre 0,0265 | < 1e-4 | < 1e-4 |

**Réponse**

1. **Toucher une borne ne va pas de pair avec une moins bonne identification des autres paramètres.** Au moins un profil ouvert hors borne : 10/15 contre 11/15 dans les 30 (p = 1,000). Dans l'annexe, l'écart est même inverse : 47/81 contre 59/69 (p = 0,0003). Une partie de cet écart est mécanique, car ces sujets ont moins de paramètres hors borne.
2. **Un gain à la borne traduit un effet estimé petit.** La limite haute de kappa_I y est nettement plus basse, dans les 30 comme dans l'annexe. Pour kappa_M, l'écart n'est net que dans l'annexe.
3. **Une sensibilité hors de [0,5 ; 6] va de pair avec un kappa_I mal séparé de zéro** (T3). Le lien est en partie mécanique : un petit kappa_I est plus proche de la borne basse.
4. **La non-identifiabilité n'explique qu'une partie des sensibilités trop basses.** Tous les sujets hors intervalle le sont par le bas. À la limite haute de kappa_I, les autres paramètres étant réoptimisés, la sensibilité atteint 0,5 chez 10 sujets sur 23 dans les 30, et chez 56 sur 120 dans l'annexe. Pour les autres, soit 13 et 64, le modèle et les données excluent 0,5 mmol/L par U au seuil de 95 %.
5. **Parmi les sujets à kappa_I à la borne, 0 sur 6 dans les 30 et 3 sur 22 dans l'annexe** restent compatibles avec 0,5.

**Ce que cela suggère, sans l'établir.** Pour les sujets du point 4 dont l'intervalle exclut 0,5, plus de données du même type ne ramèneraient sans doute pas la sensibilité dans l'intervalle attendu. Un biais est plus plausible : structure du modèle, cinétiques communes à tous, ou bolus et repas trop simultanés pour être séparés. Cette étape ne permet pas de trancher entre ces causes.

## 11. Reproductibilité et intégrité

| Point | Script (`code\`) | Sorties (`sorties\`) |
|---|---|---|
| Socle, objectif 3C | `commun4a.py`, `calib4a.py` | — |
| Contrôle préalable | `g0_controle.py` | `G0_CONTROLE.csv`, `.json` |
| (a) | `a_quadrature.py` | `A_QUADRATURE.csv`, `.json` |
| (b) | `b_pas.py` | `B_PAS.csv`, `.json`, `B_CONVERGENCE.csv` |
| (c) | `c_capteur.py` | `C_CAPTEUR.csv`, `.json` |
| (d) | `d_faible.py` | `D_FAIBLE.csv`, `.json` |
| (e) | `e_structure.py` | `E_STRUCTURE.json` |
| (f) | `f_sensibilite.py`, `f2_symetrie.py` | `F_SENSIBILITE.json`, `F_STABILITE_PAS.csv`, `F2_SYMETRIE.json`, `..\SENSIBILITE.csv` |
| (g) | `g_profils.py 30`, puis `annexe` | `G_IC_*.csv`, `G_PROFILS_*.json`, `..\PROFILS.csv` |
| (h) | `h_lien.py` | `H_LIEN.json`, `H_SUJETS_*.csv` |
| Assemblage, contrôle, rapport | `z_assemble.py`, `z_rejouer.py`, `z_integrite.py`, `r_rapport.py` | `..\CONVERGENCE.csv`, `REPRODUCTION.json`, `INTEGRITE.json` |

- **Copies.** Les trois sources copiées dans `code\copies\` sont identiques aux originales : 3 sur 3 (SHA-256, `INTEGRITE.json`).
- **Fonctions de `physics_g3.py`.** Le fichier importe des modules d'entraînement. Ses cinq fonctions sont donc extraites de la copie par analyse syntaxique, texte inchangé.
- **Livrables.** 14 fichiers CSV examinés, 0 colonne d'identifiant ou de glycémie mesurée. Fichiers modifiés dans les dossiers sources depuis le début de 4A : 0.
- **Répétition.** `z_rejouer.py` a relancé toute la chaîne : 25 fichiers de sortie sur 25 identiques à l'octet près, temps de calcul exclus (`REPRODUCTION.json`).
- **Calcul.** Processeur seulement, `CUDA_VISIBLE_DEVICES = -1`. Aucun paquet installé, aucun réseau entraîné.

Ce rapport ne tire aucune conclusion sur la qualité de prévision. STOP.
