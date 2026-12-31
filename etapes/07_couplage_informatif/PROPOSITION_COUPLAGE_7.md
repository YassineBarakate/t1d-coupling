# ÉTAPE 7 — proposition d'implémentation du couplage informatif

**Écrit avant tout verrou et avant tout entraînement.** Le §2.3 du mandat demande de proposer
l'implémentation et d'attendre l'accord. Rien n'a été entraîné, aucun verrou n'a été écrit, et
`CONTRASTES_PREVUS_7.json` n'existe pas encore.

---

## 1. Contrôle des chiffres du mandat, d'abord

`code\a_controle7.py`, sortie `sorties\CONTROLE_MANDAT_7.json`. Dix-neuf chiffres relus dans les
livrables de 6C, 6D et 6E ; **seize sont exacts, trois ne le sont pas.**

Exacts : la perte longue sur DEV (−2,275 % cité au §3.1, et « 2,3 % » dans l'objet), le gain court de
« 11,2 % », le seuil de 5,6 % du §3.2 (la moitié de 11,185 vaut 5,593), les 462 coupes de placebo, les
12 graines, le découpage 696 / 77 / 137 vérifié sur les trois `theta_PCAL.npy`, les comptes de
110 303 et 108 696 paramètres, les 8 à 9 heures pour 12 entraînements (médiane de `D` en 6C :
2 496,7 s, soit 8,32 h), et les deux affirmations reprises de 6D et 6E — `α*` de `Pcal` dans
[0,85 ; 1,05] et son prior nu battant la persistance aux sept horizons.

**Écart 1 — la perte sur VALIDATION n'est pas 2,9 %.** `CONTRASTES_6C.csv` donne **−2,69843 %** par
bootstrap et **−2,70561 %** par le test t apparié, pour `Pcal contre D` sur 60-90-120. Aucune des
deux lectures ne vaut 2,9. Le chiffre juste est **2,70 %**.

**Écart 2 — le « +11,17 % » du §3.2 n'existe pas.** Le gain court de `Pcal` contre `D` à 5 minutes
vaut **+11,18548 %** par bootstrap et **+10,69603 %** par le test t apparié. Le seuil de 5,6 % tient
dans les deux lectures (5,593 ou 5,348 → 5,6 après arrondi à une décimale du premier, 5,3 du second),
donc l'écart ne change pas le critère, mais il faut savoir lequel des deux chiffres fait foi : **le
§4 dit que c'est le test t apparié qui porte le verdict**, et sa moitié vaut 5,35, pas 5,6.

**Écart 3 — la marge de non-infériorité n'est pas la moitié de la perte citée.** Le §3.1 déclare
1,15 % et le justifie comme « la moitié de la perte mesurée [...] (−2,275 % sur DEV à 12 graines) ».
La moitié de 2,27501 vaut **1,1375 %**. 1,15 est la moitié de 2,30, c'est-à-dire du chiffre arrondi.
**C'est le seul des trois écarts qui touche un critère de verdict**, et une marge préenregistrée ne
doit pas être ambiguë : voir la question du §6.

---

## 2. Ce que le réseau reçoit déjà, et qu'il est inutile de lui redonner

Le §2.1 demande que « la trajectoire du prior sur les 24 pas de prévision, **et les 8 états à
l'origine** » soient fournis en entrée. Les huit états sont `x = (Gp, X, I, S1, S2, Q1, Q2, Gs)`.

**Six d'entre eux entrent déjà, pour les trois bras, depuis 3B.** `c_series.variables` (étape 5,
ligne 137) écrit `c += list((Z / SS).T)` avec `SS = [1, 1, 1, 0,10, 50, 50]` : les six états de
cascade `z = (S1, S2, I, X/κI, Q1/Ag, Q2/Ag)` — l'ordre établi par 6E contre DOP853 — occupent six
des vingt-et-une colonnes de `c.npy`. `D` les reçoit comme `Pcal`.

Les deux autres sont `Gp` à l'origine, c'est-à-dire `gp0`, et `Gs` à l'origine, c'est-à-dire `g0`.
`g0` entre déjà, comme multiplicateur de la tête (`g0[:, None] * a` dans `Reseau.forward`). Il ne
manque donc **qu'un seul scalaire** pour que les huit états soient explicitement présents : `gp0`.

Je propose de le donner sous la forme de l'écart au capteur, `gp0 − g0`, qui est l'information que
`g0` seul ne porte pas (c'est `tauC` fois la pente filtrée). Redonner les six états de cascade une
seconde fois serait une redondance pure, et je ne le propose pas ; si vous préférez que les huit
soient ajoutés explicitement quoi qu'il en soit, c'est sept scalaires de plus et la capacité reste
sous le plafond (§4).

---

## 3. L'implémentation proposée

### 3.1 Où entrent les 24 valeurs du prior

**Dans le vecteur de contexte scalaire, pas dans la fenêtre.** La fenêtre `x` que lit l'encodeur est
`(b, 288, 6)` : les 288 pas de cinq minutes **qui précèdent l'origine**, découpés en 24 patchs de 12
pas. La trajectoire du prior est les **24 pas qui suivent** l'origine. Les deux n'ont aucun axe de
temps commun : en faire un septième canal de `x` alignerait le pas +5 min du prior sur le pas
−1435 min de la CGM. Je ne le propose donc pas.

Le contexte scalaire `c` est concaténé à la sortie de l'encodeur juste avant la tête :

```python
a = torch.exp(1.2 * torch.tanh(s.dec(torch.cat([s.enc(x), c], 1))))
```

Les 24 valeurs du prior et le scalaire `gp0 − g0` sont ajoutés à `c`, qui passe de **23 à 48
colonnes**. La tête voit donc `[représentation de la fenêtre (64) ; contexte (23) ; prior (25)]`.

### 3.2 Sous quelle forme

La trajectoire est donnée **dans l'espace du capteur**, et en mouvement relatif à l'origine :

```
p_j = ( (prior @ A + g0 · rho)_j  −  g0 )   pour j = 1 … 24
```

C'est exactement la grandeur que 6E a mesurée sous le nom de « prior nu » : la prévision que le prior
fait à lui seul, celle qui bat la persistance aux sept horizons. Trois raisons de la préférer à la
trajectoire plasmatique brute `prior[0:25]` :

- elle est dans les mêmes unités que ce que le réseau doit produire, et au même point d'ancrage ;
- elle est invariante au niveau glycémique, donc comparable d'un sujet et d'un moment à l'autre ;
- la trajectoire plasmatique s'en déduit par l'opérateur capteur `(A, rho)`, qui est fixe : donner les
  deux serait redondant.

Les 24 pas sont donnés **en entier**, pas seulement aux 7 horizons : c'est ce que le mandat demande,
et les 17 pas intermédiaires portent la forme de la courbe, que les 7 points ne suffisent pas à
décrire.

### 3.3 Normalisation

Les 25 nouvelles colonnes sont centrées et réduites **par la recette déjà verrouillée de 3B**, celle
que `normes()` applique aux 23 colonnes existantes : moyenne et écart-type pondérés par sujet, sur
**les origines de TRAIN seulement**, écart-type borné par le bas à 0,05.

C'est nécessaire et non cosmétique : la tête est un perceptron à deux couches sans normalisation
interne, et les mouvements du prior valent en médiane 0,10 à 1,05 mmol/L (6D) contre un écart-type
CGM de 3,135, donc une mise à l'échelle naïve les laisserait dix fois plus petits que les autres
entrées. Les statistiques sont calculées **une fois, avant tout entraînement**, écrites dans
`NORMES_PIN.json` et scellées par empreinte dans `VERROU_7.json`. Aucune n'est calculée sur DEV ni
sur VALIDATION.

### 3.4 La tête

**Celle de `D`, à l'identique** : `h = round(63 · 64 / 24) = 168`, sept sorties, et

```python
return g0[:, None] * torch.exp(1.2 * torch.tanh(s.dec(...))), None
```

Pas de facteur appliqué au prior, pas de produit `prior · exp(1,2·tanh z)`, pas de second retour pour
le résidu physique. **La sortie du réseau est la prévision**, comme le §2.1 l'exige.

Cette décision a une conséquence qui est l'argument même de l'étape : avec des poids nuls sur les
25 nouvelles colonnes, `Pin` **est** `D`, au bit près — même classe de fonctions, même
paramétrisation, même tête. L'asymétrie structurelle annoncée au §Objet du mandat est donc
exactement réalisée, et non approchée.

### 3.5 Le terme physique

`λ = 0`, comme le §2.1 l'exige. En pratique le jeu est construit avec `avec_q = False`, donc le
tenseur `q` n'est pas matérialisé et `v5.integral_defect` n'est jamais appelée — exactement comme
pour `D`.

### 3.6 Causalité

Le prior est calculé par `physique(z, u, gp0, th)`, dont les trois entrées sont évaluées **à
l'origine ou avant** : `z` est l'état de cascade au pas `k`, `gp0` est extrapolé des quatre dernières
mesures CGM, et `u = bk[k-1] / 5` est le basal du pas **précédant** l'origine, que
`v5.quadrature_components` tient constant sur les 24 pas. 6D a établi ce point et 6E l'a réutilisé :
**le prior ne voit aucun repas, aucun bolus et aucun changement de basal postérieur à l'origine.**
C'est le même prior, calculé par la même fonction, que celui de `Pcal` en 6C. La causalité est donc
préservée dans les mêmes termes exactement, et rien de nouveau n'entre.

### 3.7 Ce qui ne change pas

Encodeur (`Encodeur(288, 64, div=6)`, 94 336 paramètres, inchangé), taux d'apprentissage lu dans
`TAUX_LOCK`, lot de 2 048, 25 époques, cosinus, AdamW, perte de Huber avec les mêmes poids `WT`,
sélection d'époque sur DEV par la MARD 60/90/120 à poids égal par sujet, découpage, graines. Le code
sera dérivé de `modeles6c.py` par substitution, comme `modeles6c.py` l'a été de `modeles5.py`, et le
script de dérivation sera scellé.

---

## 4. Contrôle de capacité

Calculé avant d'entraîner, comme le §2.4 l'exige (`sorties\CONTROLE_MANDAT_7.json`, champ
`capacite`) :

| Bras | Contexte | Tête | Paramètres | Écart à `D` |
|---|---|---|---|---|
| `D` | 23 | h = 168, 7 sorties | **110 303** | — |
| `Pcal` | 23 | h = 128, 24 sorties | **108 696** | −1,457 % |
| **`Pin`** | **48** | **h = 168, 7 sorties** | **114 503** | **+3,808 %** |

Le plafond à 5 % vaut 115 818. **`Pin` tient, et aucune largeur n'est à ajuster.** L'écart vient
entièrement des 25 colonnes supplémentaires de la première couche de la tête (25 × 168 = 4 200
paramètres) ; l'encodeur est identique au bit.

Si vous demandez les huit états explicitement plutôt que le seul `gp0` (§2), le contexte passe à 54,
la tête à 115 511, soit +4,721 % : cela tient encore, mais la marge devient mince.

---

## 5. Ce que cette implémentation ne permettra pas de conclure

Le §8 du mandat le demande, et je le confirme sur l'implémentation proposée : `Pin` diffère de `Pcal`
par **deux** choses — la façon dont le prior entre, et l'absence du terme physique dans la perte —
et le résultat ne pourra pas être attribué à l'une plutôt qu'à l'autre. En revanche `Pin` ne diffère
de `D` que par les 25 colonnes d'entrée, ce qui rend le contraste 1 et le contraste 2 interprétables
sans cette ambiguïté-là. Une étape ultérieure à `λ = 0,003` séparerait les deux composantes du
couplage.

---

## 6. Les trois points sur lesquels j'attends votre accord

1. **La marge de non-infériorité.** Le mandat déclare 1,15 % et la justifie comme la moitié de
   2,275 %, dont la moitié vaut 1,1375 %. Je propose de **garder 1,15 %**, qui est le chiffre
   explicitement déclaré, et d'écrire dans le verrou que c'est la moitié de la perte arrondie et non
   de la perte exacte. Dites-le si vous préférez 1,1375 %.

2. **Quel chiffre fait foi pour le seuil du gain court.** Le §3.2 fixe « ≥ 5,6 % », moitié de
   11,17 %. Par bootstrap le gain de `Pcal` est 11,185 % (moitié 5,593 → 5,6) ; par le test t
   apparié, qui est le test que le §4 charge du verdict, il vaut 10,696 % (moitié 5,348 → 5,3). Je
   propose de **garder 5,6 %**, le seuil le plus exigeant des deux et celui qui est écrit.

3. **Les huit états à l'origine.** Je propose de n'ajouter que `gp0 − g0`, les six états de cascade
   étant déjà des entrées des trois bras depuis 3B (§2). Dites-le si vous voulez les huit
   explicitement malgré la redondance.

Rien ne sera verrouillé ni entraîné avant votre réponse.
