# ÉTAPE 6 — PHASE 1 : plausibilité du prior sous contrainte d'ordre

**Verdict préenregistré : NO-GO.** La condition 1 est remplie très largement, la condition 2 échoue
sur `SG` seul. La phase 2 n'est pas lancée.

Aucun réseau n'a été entraîné. Aucune prévision n'a été évaluée. `test.parquet`, PEDAP, OhioT1DM et
T1D-UOM n'ont pas été lus.

Verrou de la phase : `verrous\PROTOCOLE_6_PHASE1.json`, empreinte
`4bac2edf99ccf648977a89711e85d5eeed99c1ac3697696f8b2b44d5ede91d1f`, écrit **avant** tout recalibrage.
Il fige la marge, les douze charnières, les instants, l'état initial, le solveur, les trois rapports
de poids et les deux seuils.

---

## 1. Ce qui a été fait

### 1.1 La contrainte

Pénalité à charnière sur l'ordre des réponses, calculée sur la trajectoire du prior seul, depuis
l'état initial de 3C (Gp = Gs = 9 mmol/L, cascades vides, basal médian du sujet) :

- glucides 0, 50, 100 g : `Gp(100) > Gp(50) > Gp(0)` à 60, 90 et 120 min ;
- insuline 0, 1, 3 U : `Gp(3) < Gp(1) < Gp(0)` aux mêmes instants ;
- pénalité = somme des `max(0, marge − écart)` sur les paires consécutives, soit **douze charnières**.

**Marge : 0,30 mmol/L par pas d'ordre**, la valeur proposée par le mandat, déclarée dans le verrou
avant le premier calcul et jamais modifiée. Aucune autre marge n'a été essayée.

**Aucune valeur cible n'est fournie à l'optimiseur.** Le résidu transmis à `least_squares` est la
concaténation du résidu de données de 3C, inchangé, et des douze charnières normalisées par la
marge. Rien dans le code ne mentionne +3,41, −2, ni aucune amplitude attendue : la vérification est
directe dans `code\c_calibrer_ordre.py`, fonction `_ajuste`.

Le poids relatif du terme d'ordre n'était pas fixé par le mandat. Il a donc été **déclaré** dans le
verrou plutôt que découvert : rapport principal **100** (l'ordre domine), et deux rapports de
sensibilité, 1 et 10, rapportés quel que soit le verdict (§7).

### 1.2 Le recalibrage

Même procédure qu'en 3C — mêmes bornes de P5, même fenêtre de 14 jours valides, même objectif I0,
même perte de Huber, mêmes trois départs, même filtre d'acceptation — avec le terme d'ordre en plus.

| Partition | Sujets | Durée | Replis | `nfev` médian |
|---|---|---|---|---|
| TRAIN | 696 | 8 279,5 s | **0** | 58 |
| DEV | 77 | 861,6 s | **0** | 58 |
| VALIDATION | 137 | 1 559,9 s | **0** | 59 |

Les 910 sujets ont été recalibrés, comme le demande le §1.2 du mandat. **Cela n'ouvre pas
VALIDATION** au sens des phases suivantes : la calibration ne lit que les 14 premiers jours valides
de chaque sujet, exactement comme en 3C, et aucune prévision n'a été produite ni évaluée sur cette
partition. Le verrou GO/NO-GO porte sur TRAIN seul.

### 1.3 Une correction de protocole, consignée

Le premier recalibrage de DEV, avec le budget d'itérations de 3C (`max_nfev = 55`), a produit
**15 replis sur 77**. Ce n'était pas une exception numérique : `status = 0`, le budget atteint. Le
filtre d'acceptation de 3C exige `status > 0`, donc ces quinze sujets basculaient sur les valeurs de
population de 3B — dont la sensibilité vaut 0,180 mmol/L/U et la part des événements 0,154. Autrement
dit, 19,5 % des sujets auraient été comptés comme implausibles **par manque d'itérations**, ce qui
aurait biaisé le verdict vers le NO-GO sans qu'aucun fait ne le justifie.

Le budget de 55 n'était pas contraignant pour le problème de 3C : médiane de 9 évaluations, 16 % du
budget. Avec le terme d'ordre la médiane monte à 43 et la limite est atteinte. Il a été porté à
**300**, pour qu'il redevienne aussi peu contraignant qu'en 3C (médiane 58, soit 19 % du budget).
Rien d'autre n'a changé.

Consigné dans `verrous\CORRECTIONS_APRES_VERROU.json` :
`c_calibrer_ordre.py`, `841a480d…` → `59f85ecb…`. L'ancien run est conservé sous
`donnees_privees\r100_nfev55\` et `sorties\CALIBRATION_ORDRE_DEV_r100_nfev55.json`.

---

## 2. Les huit grandeurs

`PLAUSIBILITE_ORDRE_6.csv`, partition TRAIN, 696 sujets. Les deux colonnes passent par le **même**
chemin de mesure (`code\b_mesures.py`), conformément au choix arrêté avant le calcul.

| Grandeur | Sans contrainte (3C) | Avec contrainte | Variation | Annoncé au mandat | Écart | Référence attendue |
|---|---|---|---|---|---|---|
| Réponse à 50 g, à 120 min (signée) | 0,9483 | **5,4484** | +4,5001 | 0,63 | +0,3183 | +3,41 (UOM) |
| Réponse à 1 U, à 120 min (signée) | −0,1455 | **−1,2530** | −1,1075 | −0,17 | +0,0245 | −2 à −3 (clinique) |
| Part de sensibilité dans [0,5 ; 6] | 0,2284 | **1,0000** | +0,7716 | 0,2284 | 0,0000 | — |
| κI à une borne | 0,1739 | **0,0000** | −0,1739 | 0,1739 | 0,0000 | — |
| κM à une borne | 0,2126 | **0,0029** | −0,2097 | 0,2126 | 0,0000 | — |
| SG à une borne | 0,1983 | **0,7845** | +0,5862 | 0,1940 | +0,0043 | — |
| Part des événements (médiane) | 1,0544 | 0,9945 | −0,0599 | 1,054 | +0,0004 | — |
| Repas 60 g + bolus 6 U contre dérive | 1,0544 | 0,9945 | −0,0599 | 0,15 | +0,9044 | voir ci-dessous |

### Écarts aux mesures annoncées dans le mandat

Quatre lignes sur huit sont reproduites **au chiffre près**. Les quatre autres appellent une
remarque, et toutes ont été consignées dans le verrou avant le calcul :

1. **SG à une borne : 19,40 % annoncé, 19,83 % mesuré.** Le rapport de 3C donne lui aussi 19,83 %.
   L'écart de 0,43 point vient donc de la valeur reprise dans le mandat, non de la mesure.
2. **Réponse à 50 g : +0,63 introuvable.** 3C ne simule jamais 50 g de glucides. Par le protocole de
   3C, la réponse signée à 50 g vaut +0,5121 à 60 min, +0,7908 à 90 min et +0,9483 à 120 min : la
   valeur annoncée tombe entre les deux premières sans correspondre à aucune.
3. **Réponse à 1 U : −0,17 introuvable.** 3C mesure un écart maximal **non signé** sur 300 minutes,
   de médiane 0,2268. La réponse signée vaut −0,0381 à 60 min, −0,0914 à 90 min et −0,1455 à 120 min :
   la valeur annoncée est proche de la dernière.
4. **Repas 60 g + bolus 6 U contre dérive : 15 % annoncé, 105,44 % mesuré.** Les 15 % sont la valeur
   du prior de **population** de 3B, non du prior calibré par sujet. Pour le prior calibré, cette
   grandeur est la même que la ligne précédente, « part des événements », et vaut 1,0544. La ligne du
   mandat compare donc deux objets différents.

Ces quatre points ne changent rien au verdict : les deux conditions du verrou ne portent sur aucune
des lignes concernées.

---

## 3. La contrainte d'ordre est-elle satisfaite ?

Oui, à 3,5 · 10⁻⁴ mmol/L près, et il faut une précaution de lecture pour le voir.

Le critère `ordre_respecte` de `b_mesures.py` exige un défaut **exactement nul**. Avec un terme à
charnière, l'optimiseur s'arrête **sur** la contrainte : l'écart vaut la marge à l'erreur
d'intégration près, et le défaut résiduel est petit mais non nul. Le critère strict compte alors
comme « non respecté » un ordre respecté à 0,1 % de la marge. La part est donc rapportée à plusieurs
tolérances, dans `JUGEMENT_6.json` :

| Tolérance (mmol/L) | Sans contrainte | Avec contrainte |
|---|---|---|
| 0 (exactement nul) | 0,86 % | 1,58 % |
| 10⁻⁶ | 0,86 % | 1,72 % |
| 10⁻⁴ | 0,86 % | 46,12 % |
| **10⁻³** | 1,01 % | **100,00 %** |
| 10⁻² | 1,58 % | 100,00 % |

Défaut d'ordre médian : **1,3287 → 0,0001**, sur une échelle dont le maximum est 3,60 (douze
charnières × 0,30). Défaut maximal sous contrainte : **3,45 · 10⁻⁴**, soit 0,115 % de la marge.

Lecture : sans contrainte, **99,1 % des sujets de TRAIN violent l'ordre** avec cette marge, et 100 %
sur DEV et VALIDATION. Sous contrainte, les 696 sujets le respectent à 10⁻³ mmol/L près. La
contrainte fait ce qu'on lui demande.

Une réserve de forme : le CSV par sujet arrondit `defaut_ordre`, ce qui déplace 5 sujets sur 696 à
la tolérance 0 (d'où 1,58 % au lieu de 0,86 %). Aucun sujet n'est déplacé aux tolérances utiles.

---

## 4. Le verrou GO / NO-GO

Les deux seuils ont été déclarés dans le verrou avant tout calcul et n'ont pas été touchés.

### Condition 1 — REMPLIE, très largement

> part des sujets de sensibilité dans l'ordre clinique [0,5 ; 6] mmol/L/U **> 50 %**

**22,84 % → 100,00 %** sur TRAIN. Et 100,00 % sur DEV comme sur VALIDATION.

La médiane de la sensibilité à 1 U passe de **0,2268 à 1,9016 mmol/L/U**, un facteur 8,4. Les
quartiles sous contrainte sont 1,755 et 2,034, le minimum 0,822 et le maximum 3,808 : la
distribution entière est dans l'intervalle clinique, sans queue.

### Condition 2 — ÉCHOUE, sur `SG` seul

> part des paramètres à une borne **< 10 %** pour κI, κM **et** SG

| Paramètre | Sans contrainte | Avec contrainte | Seuil | Dépassement |
|---|---|---|---|---|
| κI | 17,39 % | **0,00 %** | 10 % | — |
| κM | 21,26 % | **0,29 %** | 10 % | — |
| **SG** | 19,83 % | **78,45 %** | 10 % | **+68,45 points** |

Deux des trois paramètres sont non seulement sous le seuil, mais pratiquement vidés de leurs
butées : κI ne touche plus aucune borne, κM deux sujets sur 696. Le troisième est multiplié par
quatre. Le phénomène est stable d'une partition à l'autre : 78,45 % sur TRAIN, 75,32 % sur DEV,
75,18 % sur VALIDATION.

**Correction apportée après coup à ce paragraphe.** Il disait d'abord que « `Gref` reste libre
(1,29 %) ». C'est exact au sens des bornes et trompeur au sens physiologique : `Gref` a lui aussi
dérivé, sans toucher ses butées. Médiane sur TRAIN **7,286 → 25,179 mmol/L**, quartiles 18,07 et
34,01, et la part des sujets dans un domaine physiologique [4 ; 16] tombe de **95,55 % à 19,54 %**.
La dérive croît avec le poids : médiane 17,06 au rapport 1, 23,10 au rapport 10, 25,18 au rapport 100.
Le déplacement de la phase 1 porte donc sur **deux** paramètres, `SG` par ses bornes et `Gref` par sa
distribution, et le seul critère « à une borne » ne le voyait pas. Mesuré par `code\e_verdict.py` et
les CSV par sujet ; sans effet sur le verdict, que la condition 2 tranchait déjà.

**Verdict : NO-GO.** `JUGEMENT_6.json`, champ `verdict`. La phase 2 n'est pas lancée.

---

## 5. Pourquoi `SG` part à la borne

`sorties\DIAGNOSTIC_SG.json`. Hors verrou : aucun seuil n'y est révisé, aucun bras n'y est entraîné,
aucune réoptimisation n'y est faite — seulement des substitutions sur les paramètres déjà calibrés.

La borne basse de `SG` est 0,002 min⁻¹, soit **un dixième** de la valeur physiologique employée
partout dans le code de référence (`Kinetics.SG = 0,02`). Les sujets qui l'atteignent ont aussi un
`Gref` élevé — médiane 28,30 mmol/L contre 11,72 chez les autres — ce qui maintient le niveau basal
en compensant la perte de rappel.

Trois lectures, toutes sur TRAIN :

**(a) On remet `SG` à 0,02 dans le prior contraint, en gardant κI, κM et Gref.**

| | Prior contraint | `SG` remis à 0,02 |
|---|---|---|
| Médiane de sensibilité à 1 U | 1,9016 | 1,5790 |
| Part dans [0,5 ; 6] | 100 % | **100 %** |
| Médiane de réponse à 50 g, 120 min | 5,4484 | 2,5594 |
| Médiane du défaut d'ordre | 0,0001 | **0,0000** |

L'amplitude baisse, mais **la plausibilité tient et l'ordre reste respecté**. La réponse à 50 g se
rapproche même de la référence UOM (+3,41) au lieu de la dépasser de 60 %.

**(b) On impose le `SG` du prior contraint au prior de 3C.** Sensibilité médiane 0,2268 → 0,3094,
part dans [0,5 ; 6] 22,84 % → 29,89 %, défaut d'ordre 1,3287 → 1,2408. `SG` seul n'apporte presque
rien : l'amplitude vient bien de κI et κM.

**(c) Balayage de `SG` à κI, κM, Gref figés, sujet médian.** La réponse à 50 g décroît
monotonement avec `SG` — 4,91 à 0,002, puis 3,65, 2,21, 1,20 à 0,04 — tandis que la sensibilité à 1 U
est **non monotone**, avec un maximum vers 0,004. C'est donc la charnière des glucides, la plus
exigeante des deux, qui tire `SG` vers le bas.

**Conclusion du diagnostic.** `SG` ne descend pas à sa borne parce que la plausibilité l'exige : elle
y descend parce que c'est le chemin le moins coûteux pour satisfaire la charnière des glucides, et
que rien dans la formulation ne l'en empêche. Le NO-GO sanctionne donc **cette formulation-ci** de
la contrainte, pas l'idée de contraindre l'ordre.

**Limite de ce diagnostic, à ne pas franchir.** La lecture (a) substitue `SG` sans réoptimiser : les
quatre paramètres ne sont alors plus ceux qui minimisent l'objectif. Elle montre qu'un prior
plausible et ordonné existe avec `SG` physiologique, **pas** que le recalibrage y arriverait. Le
vérifier exigerait une variante de calibration — `SG` borné autour de 0,02, ou pénalisé sur son
écart à cette valeur — qui n'est pas déclarée dans ce verrou et relève d'un nouveau mandat.

---

## 6. Ce que la contrainte coûte

Le terme d'ordre dégrade l'ajustement aux données, et de beaucoup :

| | 3C | Sous contrainte (TRAIN) | Rapport |
|---|---|---|---|
| Coût de données médian | 0,010715 | **0,050249** | **× 4,69** |
| Coût d'ordre médian | — | 0,000764 | — |
| Coût total médian | — | 0,014107 | — |

Le résidu d'ordre est pratiquement éteint (7,6 · 10⁻⁴), ce qui est cohérent avec le §3 : au poids
principal, l'optimiseur paie le prix qu'il faut sur les données pour satisfaire l'ordre. Ce facteur
4,7 n'est pas une erreur de prévision — aucune prévision n'a été produite à cette phase — mais il
indique que le prior sous contrainte décrit nettement moins bien les 14 jours de calibration.

---

## 7. Poids de sensibilité

Les rapports 1 et 10 étaient déclarés dans le verrou et sont rapportés ici quel que soit le verdict.
Recalibrés sur TRAIN, la partition de référence, sans repli.

| Rapport de poids | 1 | 10 | **100 (principal)** |
|---|---|---|---|
| Durée | 2 666,8 s | 5 074,3 s | 8 279,5 s |
| Replis | 0 | 0 | 0 |
| `nfev` médian | 19 | 29 | 58 |
| Défaut d'ordre médian | 0,1481 | 0,0011 | **0,0001** |
| Médiane de sensibilité à 1 U | 1,0944 | 1,8242 | **1,9016** |
| **Part dans [0,5 ; 6]** (condition 1) | 98,13 % | 100,00 % | **100,00 %** |
| Réponse à 50 g, 120 min | 3,4747 | 4,9217 | **5,4484** |
| Réponse à 1 U, 120 min | −0,6472 | −1,2197 | **−1,2530** |
| κI à une borne | 0,00 % | 0,00 % | **0,00 %** |
| κM à une borne | 0,14 % | 0,29 % | **0,29 %** |
| **SG à une borne** (condition 2) | **73,85 %** | **79,60 %** | **78,45 %** |
| Coût de données médian | 0,04192 | 0,04734 | 0,05025 |
| Coût d'ordre médian | 13,9861 | 0,00763 | 0,00076 |

**Le NO-GO est robuste aux trois poids.** La condition 2 échoue partout, de 63,85 à 69,60 points
au-dessus du seuil de 10 %, et la condition 1 est remplie partout. Il n'existe donc pas, dans cette
formulation, de poids qui donne la plausibilité sans envoyer `SG` à sa borne : même au rapport 1, où
la contrainte est appliquée si mollement que le défaut d'ordre médian reste à 0,148 — quarante fois
celui du poids principal — `SG` touche déjà sa borne chez 73,85 % des sujets.

Deux observations qui ne changent pas le verdict :

- Le rapport 1 donne la réponse à 50 g la plus proche de la référence UOM : **3,4747** contre +3,41
  attendu, là où le poids principal la dépasse de 60 % (5,4484). Le poids principal ne vise aucune
  amplitude — c'est le point central de la méthode —, et il se trouve qu'il en obtient trop.
- Le coût d'ordre médian du rapport 1, 13,99, dit que la contrainte n'y est pas satisfaite : à ce
  poids elle infléchit les paramètres sans les contraindre. C'est cohérent avec son défaut médian.

**Ces colonnes ne révisent pas le verdict**, qui porte sur le rapport principal déclaré avant tout
calcul. Elles montrent seulement que le verdict ne tient pas à ce choix de poids.

---

## 8. Recalculs indépendants

`code\f_recalcul.py` ne réutilise ni `b_mesures.py`, ni `d_mesurer.py`, ni leurs sorties. Il repart
des paramètres calibrés et réintègre le système avec un second d'œil sur tout : équations du membre
de droite **réécrites dans le script**, solveur **RK45** au lieu de DOP853, tolérances 10⁻¹⁰ / 10⁻¹²
au lieu de 10⁻¹¹ / 10⁻¹², événements appliqués en saut à t = 0, une seule intégration continue, et
cinétiques fixées écrites en clair puis confrontées à la classe du code de référence. Les parts aux
bornes sont recomptées par une comparaison écrite dans le script, sans passer par `commun6`.

Comparaison faite sur les valeurs **par sujet** du chemin de mesure, et non sur le JSON agrégé qui
arrondit à quatre décimales.

| Prior | Lignes | Écart maximal | Comptages | Verdict |
|---|---|---|---|---|
| Sans contrainte (3C) | 696 | 3,71 · 10⁻⁷ | **0,0** | **ACCORD** |
| Sous contrainte, r = 1 | 696 | 4,34 · 10⁻⁷ | **0,0** | **ACCORD** |
| Sous contrainte, r = 10 | 696 | 1,32 · 10⁻⁷ | **0,0** | **ACCORD** |
| Sous contrainte, r = 100 | 696 | 2,03 · 10⁻⁷ | **0,0** | **ACCORD** |

Les quatre parts aux bornes sont retrouvées **exactement**, écart 0,0 dans les quatre cas, ainsi que
la part de sensibilité dans [0,5 ; 6]. Les écarts résiduels ne portent que sur les médianes de
grandeurs intégrées, au plus 4,3 · 10⁻⁷ mmol/L. Tolérance de l'étape : 10⁻⁶. Sorties :
`sorties\RECALCUL_sans_contrainte.json` et `sorties\RECALCUL_avec_contrainte_r{1,10,100}.json`.

Un point trouvé par ce recalcul, et corrigé : comparé d'abord sur une grille à 1 minute, il annonçait
une divergence de 1,6 · 10⁻⁴. La cause n'est pas le solveur mais le critère — la sensibilité à 1 U est
un **maximum sur la grille des instants**, qu'une grille plus fine ne peut qu'augmenter. Le gain
médian d'une grille à 1 minute est de 1,06 · 10⁻⁴ mmol/L, le maximal de 6,1 · 10⁻⁴. La comparaison
est donc faite à grille égale, et la grille fine rapportée à part dans le champ `grille_fine`.

---

## 9. Écarts au protocole

Tous consignés, dans `PROTOCOLE_6_PHASE1.ecarts_au_mandat` sauf mention contraire.

1. **« TRAIN 774 sujets »** (§2.1 du mandat). Le verrou `DECOUPAGE_3B_LOCK` donne TRAIN 696, DEV 77,
   VALIDATION 137, soit 910 et 773 pour TRAIN + DEV. Sur votre arbitrage, le découpage de l'étape 5
   est conservé. Sans effet sur la phase 1, qui ne dépend que du périmètre de calibration — les 910.
2. **Quatre écarts aux mesures annoncées**, détaillés au §2.
3. **Poids du terme d'ordre non fixé par le mandat**, donc déclaré : 100 en principal, 1 et 10 en
   sensibilité.
4. **Budget d'itérations porté de 55 à 300**, §1.3, consigné avec les deux empreintes.
5. **`e_verdict.py` modifié avant son premier usage** : ajout de la part d'ordre par tolérance, du
   défaut maximal, des bornes par poids et de la liste des poids manquants. Ni les seuils ni le calcul
   du verdict n'ont été touchés. Consigné, `f132ce7c…` → `358f9fc3…`.
5 bis. **`d_mesurer.py` : troisième argument optionnel**, la liste des partitions à mesurer, par
   défaut les trois. Nécessaire parce que les poids de sensibilité ne sont calibrés que sur TRAIN.
   Aucune mesure déjà produite n'est affectée. Consigné, `9d01e57c…` → `ea3617c8…`.
6. **Deux scripts créés après le verrou**, donc absents de sa liste de code : `f_recalcul.py` (§8) et
   `g_diagnostic.py` (§5). Aucun des deux n'intervient dans le verdict ; le second est explicitement
   marqué hors verrou dans sa propre sortie. Leurs empreintes sont dans
   `verrous\CODE_HORS_VERROU_6.json`.
7. **Les 910 sujets ont été recalibrés**, VALIDATION comprise, comme le demande le §1.2. Aucune
   prévision n'a été produite ni évaluée sur cette partition : voir §1.2 pour ce que cela recouvre.

---

## 10. Où en est l'étape

Terminé : la contrainte, le recalibrage des trois partitions au poids principal et de TRAIN aux deux
poids de sensibilité, les huit grandeurs, le verrou GO/NO-GO, le diagnostic du mécanisme, les quatre
recalculs indépendants.

Non fait, et qui le reste : la phase 2 et la phase 3. Le mandat l'ordonne en cas de NO-GO, et le
verrou le redit.
