# DÉCISION 6 — NO-GO

**La phase 2 n'est pas lancée.** Le verrou de la phase 1 est préenregistré dans
`verrous\PROTOCOLE_6_PHASE1.json` (`4bac2edf…`), écrit avant tout recalibrage. Ses deux seuils n'ont
pas été touchés.

---

## 1. Laquelle des deux conditions a échoué, et de combien

**Condition 1 : REMPLIE.** Part des sujets de sensibilité dans [0,5 ; 6] mmol/L/U, TRAIN :
**22,84 % → 100,00 %**, pour un seuil de 50 %. Marge de 50 points. La médiane de la sensibilité à
1 U passe de 0,2268 à 1,9016 mmol/L/U.

**Condition 2 : ÉCHOUE, sur `SG` seul.** Part à une borne, seuil 10 % :

| | Sans contrainte | Avec contrainte | Verdict |
|---|---|---|---|
| κI | 17,39 % | **0,00 %** | sous le seuil |
| κM | 21,26 % | **0,29 %** | sous le seuil |
| **SG** | 19,83 % | **78,45 %** | **dépassé de 68,45 points** |

Le dépassement est de **68,45 points**, c'est-à-dire près de huit fois le seuil. Il est stable entre
partitions : 78,45 % sur TRAIN, 75,32 % sur DEV, 75,18 % sur VALIDATION.

Deux paramètres sur trois ne sont pas seulement passés sous le seuil, ils sont pratiquement vidés de
leurs butées. Le troisième les a toutes absorbées.

---

## 2. Ce que le NO-GO établit, et ce qu'il n'établit pas

**Il établit** que la contrainte d'ordre, telle que ce mandat la pose — douze charnières, marge
0,30 mmol/L, aucune valeur cible, poids principal 100 —, rend le prior réactif mais déplace
l'implausibilité au lieu de la résoudre. L'amplitude obtenue est réelle : sensibilité à 1 U multipliée
par 8,4, réponse à 50 g de +0,95 à +5,45 mmol/L, ordre respecté par les 696 sujets de TRAIN à
10⁻³ mmol/L près contre 0,9 % auparavant. Elle est payée par un paramètre non ciblé, `SG`, poussé à
un dixième de sa valeur physiologique chez 78 % des sujets, et par un ajustement aux 14 jours de
calibration dégradé d'un facteur **4,69**.

**Il n'établit pas** que l'idée de contraindre l'ordre échoue. Le diagnostic du §5 du rapport le
montre : si l'on remet `SG` à 0,02 dans le prior contraint en gardant les trois autres paramètres,
la part de sensibilité plausible reste à **100 %** et le défaut d'ordre tombe à **exactement zéro**.
Un prior à la fois plausible, ordonné et physiologique existe donc dans les bornes de P5. `SG`
descend à sa borne parce que c'est le chemin le moins coûteux pour satisfaire la charnière des
glucides — la réponse à 50 g décroît monotonement en `SG` —, non parce que la plausibilité l'exige.

Le NO-GO sanctionne donc une **formulation**, et la limite est nommable : la contrainte ne dit rien
de ce que l'optimiseur a le droit d'abîmer pour la satisfaire.

**La réserve qui va avec.** Cette substitution ne réoptimise pas. Elle montre qu'un tel prior existe,
pas qu'un recalibrage y arriverait. Le vérifier demanderait une variante — `SG` resserré autour de
0,02, ou pénalisé sur son écart à cette valeur — qui n'est pas dans ce verrou.

---

## 3. Ce qui n'a pas été fait, et ne le sera pas sans nouveau mandat

- Phase 2 : les 24 entraînements, `GRAINES_6.json`, `CONTRASTES_PREVUS_6.json`.
- Phase 3 : `VERROU_6.json`, l'ouverture de VALIDATION.
- Toute variante de la contrainte, y compris celle que suggère le §2 ci-dessus.

Les poids de sensibilité 1 et 10, déclarés dans le verrou, sont faits et rapportés au §7 du rapport.
**Le NO-GO est robuste aux trois** : `SG` touche une borne chez 73,85 %, 79,60 % et 78,45 % des
sujets, soit 63,85 à 69,60 points au-dessus du seuil, tandis que la condition 1 est remplie partout
(98,13 %, 100 %, 100 %). Il n'existe donc pas, dans cette formulation, de poids qui donne la
plausibilité sans envoyer `SG` à sa borne : même au rapport 1, où la contrainte est si molle que le
défaut d'ordre médian reste à 0,148, `SG` y est déjà chez près de trois sujets sur quatre. Ces
colonnes ne révisaient de toute façon pas le verdict, qui porte sur le poids principal déclaré avant
tout calcul.

---

## 4. Ce que cela change pour l'article

Deux faits de cette phase pèsent sur la rédaction, et aucun ne dépend de la phase 2 :

1. **Le prior calibré de 3C viole l'ordre chez 99,1 % des sujets** avec une marge de 0,30 mmol/L, et
   chez 100 % sur DEV et VALIDATION. C'est une caractérisation quantitative de l'inertie établie en
   3B, 3C et à l'étape 5, et elle se dit en une ligne.
2. **La contrainte d'ordre seule ne suffit pas** à rendre ce prior plausible dans les bornes de P5 :
   elle redistribue l'implausibilité vers `SG`. Le chiffre est 78,45 % contre un seuil de 10 %.

Ce que l'article ne peut pas dire : que la contrainte améliorerait ou dégraderait la prévision.
Aucun réseau n'a été entraîné à cette étape, et aucune prévision n'a été produite.

---

## 5. Intégrité

- Verrou de phase : écrit avant le premier recalibrage, vérifié intact à chaque exécution par
  `verifier('PROTOCOLE_6_PHASE1')`, qui est appelé en tête de `c_calibrer_ordre.py`, `d_mesurer.py`,
  `e_verdict.py`, `f_recalcul.py` et `g_diagnostic.py`.
- Corrections après verrou : trois, consignées avec leurs deux empreintes dans
  `verrous\CORRECTIONS_APRES_VERROU.json` — budget d'itérations, et deux ajouts d'options sans effet
  sur le verdict.
- Scripts créés après le verrou : deux, empreintes dans `verrous\CODE_HORS_VERROU_6.json`, aucun
  n'entrant dans le verdict.
- Recalculs indépendants : **ACCORD** dans les quatre cas (prior de 3C et les trois poids), écart
  maximal 4,34 · 10⁻⁷ pour une tolérance de 10⁻⁶, parts aux bornes et part de sensibilité retrouvées
  exactement, écart 0,0.
- `test.parquet`, PEDAP, OhioT1DM et T1D-UOM : non lus. Aucune écriture hors de
  `T1D_V6_ETAPE_6\`. Aucun paquet installé. Aucun identifiant de sujet dans les livrables partagés.
- Les sorties par sujet (`donnees_privees\`) ne sont pas partageables : elles portent des indices de
  ligne alignés sur les calibrations de 3C.

---

## 6. Livrables de la phase 1

| Fichier | Contenu |
|---|---|
| `PLAUSIBILITE_ORDRE_6.csv` | les huit grandeurs, sans et avec contrainte, avec les valeurs du mandat et les écarts |
| `RAPPORT_PHASE_1_6.md` | le détail, dix sections |
| `DECISION_6.md` | ce document |
| `JUGEMENT_6.json` | le verdict, les deux conditions chiffrées, les seuils préenregistrés |
| `sorties\MESURES_*.json` | les distributions complètes, par partition |
| `sorties\RECALCUL_*.json` | les deux recalculs indépendants |
| `sorties\DIAGNOSTIC_SG.json`, `.csv` | le mécanisme du NO-GO |
| `sorties\CALIBRATION_ORDRE_*.json` | durées, replis, quantiles, coûts par partition |
| `verrous\` | le verrou de phase, les corrections, le code hors verrou |
| `code\` | tous les scripts |

**STOP.**
