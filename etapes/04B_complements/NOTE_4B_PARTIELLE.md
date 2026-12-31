# Note partielle — Étape 4B (points 2, 3, 4)

**État.** Les points **2, 3 et 4 sont faits**. Les points **1 (démonstrations LaTeX) et 5 (plan d'article)
ne sont PAS faits** : ils attendent le résultat de l'étape 5, dont le plan d'article dépend.
Ceci n'est pas un rapport : c'est une note de sauvegarde. Chaque chiffre renvoie au fichier qui le porte.
Tout est sous `T1D_V6_ETAPE_4B\`. VALIDATION n'a pas été lue ; `donnees_privees` l'a été en lecture seule,
TRAIN_CAL et DEV_CAL seulement.

---

## Point 2 — Plancher 1e-20 de `ode_prior` (`sorties\P2_PLANCHER.json`, `figures\p2_plancher.png`)

**Domaine d'activation.** Le plancher agit quand la somme des coefficients `a + b` sur l'horizon dépasse
**46,05** (c'est −ln 1e-20). Il faudrait, par exemple, kappa_I à sa borne haute de P5 (1,0) avec **16 U**
injectées, ou kappa_I = 0,3 avec **54 U**, ou un débit basal permanent de **2,8 U/h** à kappa_I = 1.

**Il ne s'active jamais dans le domaine réel.** Sur les **77 300 origines** de calibration de TRAIN et DEV,
la somme maximale vaut **4,75**, soit dix fois sous le seuil ; médiane 1,18, 99e centile 3,31. Sur 400 000
états tirés dans l'enveloppe des 910 sujets du CSV : **0 activation**. Dans la boîte complète des bornes
de P5, en revanche, **53 832 états sur 400 000** l'activent.

**Effet quand il agit.** Le produit cumulé est figé, donc le facteur d'amortissement vaut 1 au lieu de
exp(−a) : chaque pas ajoute la source sans amortir le passé, et Gp **remonte** au lieu de décroître.
Écart maximal à la solution correcte : **62,3 mmol/L**. Contre DOP853, sur un cas où il s'active
(kappa_I = 1, 15 U) : erreur **1,60 mmol/L** pour l'original contre **3,3e-3** pour le correctif.
En usage homogène (ancre 1, source 0, comme `bras.py` des étapes 1-2), l'original rend **1e-20**
au lieu de **5,38e-32**.

**Correctif retenu : `ode_prior_recurrence`** (`code\prior_corrige.py`), la récurrence directe, qui est
déjà celle de `v5_final.prior_and_sensor`. Une variante en logarithme (`ode_prior_log`) est fournie ;
les deux concordent à 9,1e-13.

**Non-régression là où le plancher est inactif** : écart au plus **4,5e-13** en float64, et **0 différence
sur 10 000 000 de valeurs** en float32 (`enveloppe_CSV.inactif_f32_differents`). Sur les 77 300 origines
réelles : écart **2,1e-14**, **0 différence** en float32.

**Portée.** 3B et 3C passent par `prior_and_sensor`, pas par `ode_prior` : **leurs résultats ne sont pas
touchés**. Seules les étapes 1-2 appellent `ode_prior`.

---

## Point 3 — Événements hors nœud (`sorties\P3_ORDRES.csv`, `figures\p3_evenements.png`)

**L'ordre chute de 2 à 1. C'est une limite à déclarer.**

Un bolus ou un repas placé à l'intérieur d'un pas, puis déplacé sur un nœud comme le fait la chaîne
actuelle, donne **p ≈ 1,0** (mesuré : 0,966 à 1,042 selon le traitement et la sortie), contre **p = 2,00**
quand l'événement tombe sur un nœud. À h = 5 min, l'erreur RMS sur Gp passe de **5e-4 … 1,3e-3**
(sur nœud) à **0,032 … 0,104** mmol/L, soit **25 à 80 fois plus**. Le nœud le plus proche vaut mieux que
le nœud précédent ou suivant, mais reste d'ordre 1.

**Deux traitements rétablissent l'ordre 2 :**

| Traitement | p (Gp) | Erreur RMS à h = 5 min |
|---|---|---|
| Nœud précédent (actuel) | 1,01 à 1,02 | 0,032 à 0,088 |
| Nœud le plus proche | 1,03 à 1,04 | 0,018 à 0,050 |
| Saut exact propagé au nœud | 1,88 à 2,07 | 5e-4 à 0,015 |
| Pas découpé à l'instant de l'événement | 1,92 à 1,99 | 5e-4 à 1,2e-3 |
| Témoin : événement sur un nœud | 2,00 à 2,01 | 5e-4 à 1,3e-3 |

Le saut exact (compatible avec l'argument `jumps` de `factors`) suffit pour un bolus seul, mais laisse
une erreur dix fois plus grande pour un repas. **Découper le pas à l'instant de l'événement** ramène
l'erreur au niveau du cas sur nœud.

---

## Point 4 — Couverture réelle des intervalles à 95 % (`sorties\P4_ANALYSE.json`, `P4_CONSEQUENCES.json`)

**Protocole.** 200 sujets de TRAIN et DEV, vérité = optimum de 3C, mêmes origines et même objectif.
Bruit A (principal) : wild bootstrap par blocs de 24 h, qui conserve l'amplitude et les corrélations
réelles ; bruit B (contrôle) : gaussien à composantes jour et origine, covariances estimées sur les
200 sujets. 2 000 jeux pour A, 1 000 pour B.

**Les intervalles de 4A(g) sont trop étroits.** Couverture réelle pour un nominal de 95 % :

| Strate | Bruit A | Bruit B |
|---|---|---|
| Tous paramètres | **81,3 %** ± 0,7 | 78,9 % ± 0,7 |
| **Optima intérieurs** | **79,6 %** ± 0,7 | 77,4 % ± 0,8 |
| **Optima à une borne** | **90,7 %** ± 1,4 | 86,9 % ± 1,3 |
| Les quatre à la fois | 48,7 % | 42,6 % |
| Rappel : seuil iid, sans la correction par blocs | 59,4 % | 58,4 % |

La correction par blocs de 4A **aide beaucoup** (59 % → 81 %) mais **ne suffit pas**. Les optima à une
borne sont mieux couverts que les intérieurs, l'inverse de la crainte exprimée en 4A.

**D'où vient le déficit.** En visant θ\*, le minimum de l'espérance du coût sous bruit, la couverture
monte à **89,9 %** contre 80,7 % pour la vérité θ0. Donc environ **la moitié du déficit vient d'un biais
de l'objectif** (l'optimum sous bruit n'est pas la vérité, biais log médian −0,06 d'ensemble mais +0,35
pour kappa_I), et le reste d'intervalles trop étroits.

**Recalage.** Multiplier le seuil par un facteur estimé sur la moitié des sujets et jugé sur l'autre
restaure la couverture : facteurs **2,06 à 2,82** (bruit A), couverture en validation croisée **93,6 à
96,3 %**. Pour Gref sous bruit B, le facteur monte à 5,0.

**Conséquences sur les conclusions de 4A** (`P4_CONSEQUENCES.json`, `P4_IC_RECALES.csv`) :

| Lecture, 30 sujets | Seuil 4A | Recalé A | Recalé B |
|---|---|---|---|
| kappa_I fermés | 15/30 | 5/30 | 8/30 |
| kappa_M fermés | 13/30 | 5/30 | 7/30 |
| Gref fermés | 29/30 | 26/30 | 24/30 |
| SG fermés | 14/30 | 5/30 | 4/30 |
| Les quatre fermés | 4 | 0 | 0 |
| Sensibilité < 0,5 dont l'IC exclut encore 0,5 | 13/23 | **7/23** | **8/23** |

**La conclusion de 4A(h) s'affaiblit mais ne s'inverse pas** : même avec le seuil recalé, 7 à 8 sujets
sur 23 ont un intervalle qui exclut 0,5 mmol/L par U. En revanche, la phrase de 4A selon laquelle
« 4 sujets sur 30 ont leurs quatre intervalles fermés » **tombe à 0** : aucun sujet n'a ses quatre
paramètres identifiés une fois la couverture corrigée.

---

## Ce qui reste à faire en 4B

1. **Démonstrations LaTeX** (symétrie ke ↔ p2, erreur locale h³(r s′ − r′ s)/12, lemmes 1 à 5).
2. **Plan d'article**, qui attend les résultats de l'étape 5.

Le rapport 4A n'a **pas** été modifié : ses intervalles y restent donnés au seuil d'origine. Toute
reprise de 4A(g) et 4A(h) dans l'article devra citer le recalage ci-dessus.
