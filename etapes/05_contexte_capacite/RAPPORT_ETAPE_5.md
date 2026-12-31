# ÉTAPE 5 — Longueur de contexte, capacité, et valeur du prior

> **Compléments postérieurs : `COMPLEMENTS_5.md`.** Placebo apparié (le plancher tombe de 1,098 à 0,770 et la
> marge du contraste principal passe de 4,7 % à 33,1 %, sans changer le verdict), profil du gain par horizon
> sur DEV et VALIDATION, et croisement avec l'identifiabilité de 4A. Sa section 4 **corrige** une affirmation
> de la section 3 ci-dessous, signalée sur place.

Toutes les décisions sont prises sur DEV. VALIDATION n'a été ouverte qu'une fois, en phase 3,
après gel des empreintes. `test.parquet`, PEDAP, OhioT1DM et T1D-UOM restent scellés.

**Réponse en deux phrases.** Allonger le contexte de 60 minutes à 24 heures et porter la largeur de 24 à 64
fait passer le MARD 60/90/120 de 20,87 à 20,31 sur DEV, soit un gain relatif de 2,68 % — mais ce gain est
**NON MESURABLE** au sens du critère de placebo, parce que la configuration de 3C varie de 4,09 % d'une graine
à l'autre. Le prior calibré par sujet, lui, **dégrade** la prévision au régime retenu, de 2,30 %
(IC 95 % [−3,27 ; −1,44]), lecture **PERTE** au sens de 3B, avec un renversement net aux horizons courts.

---

## 1. Phase 0 — Chaîne de données, densité, stabilité

**Mémoire (3.a).** La série complète de chaque sujet est gardée en float32 et chaque origine n'est qu'une
position dans cette série ; aucune fenêtre n'est dupliquée. Mesure réelle : **327 247 jours de calendrier**,
contre les 328 000 estimés dans le mandat, soit un écart de 0,2 %. Cela fait **2 262 Mo** pour les 910 sujets
et **1 903,2 Mo** pour TRAIN et DEV, les deux seules partitions chargées avant la phase 3
(`verrous/PROTOCOLE_5_PHASE1.json`, clé `chaine.memoire_Mo`). À titre de comparaison, matérialiser les
origines de TRAIN à 2 016 pas aurait demandé 48 384 octets par origine au lieu de 6 pour un index.

**Densité des origines (3.b).** Le soupçon du mandat est confirmé. Densité médiane, en origines par sujet
et par jour couvert (`DENSITE_ORIGINES.csv`, `sorties/PLAFOND.json`) :

| Étape | Plafond | Densité médiane |
|---|---|---|
| 3B | 2 000 | **5,424** |
| 3C | 2 000 | **7,678** (× 1,42) |
| 5, plafond 2 000 | 2 000 | 8,065 |
| **5, retenu** | **1 335** | **5,427** |

**Le plafond retenu pour l'étape 5 est 1 335**, choisi pour ramener la densité médiane de TRAIN à celle de 3B.
TRAIN conserve **885 890 origines** sur 1 620 981 stockées ; DEV n'est pas plafonné et garde ses **853 279**
origines, comme en 3B et en 3C.

**Masque et trous (3.c).** Aucune interpolation. Le canal 1 porte la validité ; un patch sans aucun glucose
valide est écarté de l'attention temporelle sur les canaux 0 à 2, tandis que les canaux d'événements — bolus,
glucides, basal — ne sont jamais écartés, puisque leur absence est une information et non un trou. Une origine
exige les 7 cibles présentes et **au moins 70 % du contexte** présent.

**Tests (3.d).** Les **15 tests passent** (`sorties/TESTS_5.json`, empreinte
`8bb981a5de7d88a90b92d250065573c7e8c58da62b9cf730f804f2a4960883d1`), dont la causalité avec témoin positif,
la correction du masque, l'absence de fuite entre sujets sur les 1 739 169 origines, la reprise identique au
bit, et la normalisation apprise sur TRAIN seul. La cellule à 60 minutes retrouve **17 032 paramètres pour D
et 17 040 pour Pcal**, exactement les comptes de 3B : la chaîne reproduit l'ancienne quand on la ramène à
l'ancien réglage.

**Coût d'une époque (3.e).** Mesuré avant toute campagne, cellule par cellule (`GRILLE_CAPACITE.csv`).

---

## 2. Phase 1 — Balayage conjoint du contexte et de la capacité

**Taille de patch (4.a).** Choisie pour tenir entre 24 et 64 jetons.

| Contexte | Pas d'entrée | Patch | Jetons | Paramètres (largeur 24 / 64) | s par époque (24 / 64) |
|---|---|---|---|---|---|
| 60 min | 12 | 4 | **3** | 17 032 / 108 447 | 14,4 / 18,2 |
| 4 h | 48 | 2 | 24 | 17 488 / 109 663 | 63,9 / 99,9 |
| 24 h | 288 | 12 | 24 | 17 728 / 110 303 | 64,1 / 100,0 |
| 1 semaine | 2 016 | 84 | 24 | 19 456 / 114 911 | 67,3 / 103,1 |

**À 12 pas, la plage de 24 à 64 jetons est inatteignable** : même un patch de 1 ne donnerait que 12 jetons.
Cette cellule garde donc l'encodeur de 3B et de 3C, à 3 jetons, précisément pour qu'elle reproduise 3C.
Conséquence du choix de patch : le coût est presque indépendant du contexte — une semaine coûte 67,3 s contre
63,9 s pour quatre heures.

**Réduction de la grille (4.b).** La grille complète, largeur 128 comprise, demandait **14,78 h**, au-delà de
la limite de 8 h. La largeur 128 a donc été retirée, comme le mandat le prescrit : **7,37 h**, réalisées en
**7 h 27**. Seize réseaux, graines 149 et 263.

**Résultats sur DEV complet** (853 279 origines, MARD 60/90/120 moyenné sur les graines, `RESULTATS_5.csv`) :

| Contexte | Largeur | MARD | Étendue entre graines | Graines | s/époque |
|---|---|---|---|---|---|
| 24 h | 64 | **20,354** | 0,198 | 3 | 100,0 |
| 1 semaine | 64 | 20,376 | **0,019** | 3 | 103,1 |
| 1 semaine | 24 | 20,409 | 0,570 | 3 | 67,3 |
| 4 h | 24 | 20,593 | 0,108 | 2 | 63,9 |
| 24 h | 24 | 20,633 | 0,491 | 2 | 64,1 |
| 4 h | 64 | 20,700 | 0,080 | 2 | 99,9 |
| 60 min | 64 | 20,744 | 0,197 | 2 | 18,2 |
| 60 min | 24 | 20,910 | 0,140 | 2 | 14,4 |

**Confirmation et placebo (4.d).** La graine 397 a été ajoutée aux trois meilleures cellules. Le contraste
placebo entre graines d'une même cellule donne un **plancher de bruit maximal de 0,570 point de MARD**, et
**23 paires de cellules sur 28 sont NON SÉPARABLES** (`sorties/SEPARABILITE.csv`,
`PLACEBO_GRAINES_5.csv`, lignes `phase=1`). Seules 6 paires sont séparables, toutes impliquant la
configuration de 3C ou la cellule 4 h / 64 contre 1 semaine / 64.

La graine 397 a changé la lecture : la cellule 1 semaine / 24, en tête avec deux graines, voit son étendue
passer de 0,19 à **0,570** avec la troisième, alors que son écart à 24 h / 64 n'est que de 0,055. Avec deux
graines on aurait retenu la cellule la plus instable.

**Choix (4.e).** La règle « la moins coûteuse parmi celles à 0,3 point du meilleur » **ne départage pas** :
ses deux lectures désignent des cellules différentes — 4 h / 24 si le seuil porte sur la moyenne par cellule
(20,654), 1 semaine / 24 si le seuil porte sur le meilleur MARD toutes graines (20,457) ou si l'on se limite
aux cellules confirmées par trois graines. La cellule retenue est **24 h / largeur 64**, sur décision de
l'utilisateur après que les deux lectures lui ont été soumises, et pour trois motifs déclarés comme tels,
non comme une supériorité démontrée : la meilleure moyenne, une étendue de 0,198 point contre 0,570 pour
1 semaine / 24, et trois graines confirmées.

**Un motif ne converge pas avec les autres, et il faut le dire** : la cellule 1 semaine / 64 est dix fois plus
stable encore (étendue **0,019**) pour 0,022 point de MARD et 3 s d'époque de plus. Si la stabilité entre
graines était le critère, elle désignerait cette cellule-là, pas celle qui a la meilleure moyenne.

**Régime secondaire documenté.** La cellule **1 semaine / largeur 24** est le réglage de Karagoz, Breton et
El Fathi (arXiv:2505.08821). Elle n'a pas été entraînée davantage. Ses chiffres de criblage : MARD moyen
**20,409** sur trois graines, min 20,157, max 20,727, **étendue 0,570** — la plus instable de la grille.

---

## 3. Phase 2 — Le prior aide-t-il au meilleur régime ?

Deux régimes, deux bras, six graines : 24 réseaux, dont 19 entraînés en 7 h 24 et 5 repris de la phase 1.
Les bras D et Pcal partagent la capacité à **1,0005** près à 60 min et **1,0148** près à 24 h, sous la limite
de 5 % (`verrous/PROTOCOLE_5_PHASE2.json`).

**Le placebo a été calculé et écrit avant toute lecture du contraste** (`PLACEBO_GRAINES_5.csv`, lignes
`phase=2`). Planchers de bruit, en points de pourcentage de gain relatif :

| Cellule | Plancher |
|---|---|
| D 60 min / 24 | **4,086** |
| Pcal 60 min / 24 | 1,244 |
| D 24 h / 64 | 1,098 |
| Pcal 24 h / 64 | 0,610 |

**Contraste principal** — Pcal contre D au régime retenu, MARD 60/90/120, bootstrap apparié par sujet,
5 000 tirages (`CONTRASTES_5.csv`, `sorties/JUGEMENT_5.json`) :

| | |
|---|---|
| MARD Pcal | 20,7818 |
| MARD D | 20,3138 |
| Gain relatif | **−2,304 %** |
| IC 95 % | [−3,266 ; −1,441] |
| p bootstrap | 0,0002 |
| Sujets améliorés | 22,1 % |
| Plancher | 1,098 |
| **Lecture 3B** | **PERTE** |

**Le verdict « mesurable » tient à un cheveu.** Le critère compare le plancher à la moitié de l'effet :
1,0976 contre 1,1518. La marge est de 0,054 point, soit 4,7 %. Un autre jeu de graines pourrait la faire
basculer vers NON MESURABLE. Le contraste est déclaré mesurable parce que la règle le dit, pas parce qu'il
est net.

**Tout le reste est NON MESURABLE**, et cela touche la première question du mandat :

| Contraste | Gain | IC 95 % | Plancher | Verdict |
|---|---|---|---|---|
| Contexte, bras D : 24 h/64 contre 60 min/24 | +2,676 % | [1,981 ; 3,688] | 4,086 | **NON MESURABLE** |
| Contexte, bras Pcal | +0,720 % | [0,490 ; 0,965] | 1,244 | **NON MESURABLE** |
| Prior à la configuration de 3C | −0,288 % | [−1,577 ; 1,184] | 4,086 | **NON MESURABLE** |
| Interaction entre régimes | −2,016 pts | [−2,928 ; −1,377] | 4,086 | **NON MESURABLE** |

La cause est la même partout : la configuration de 3C varie de **4,09 %** d'une graine à l'autre, la graine 397
donnant 21,40 contre 20,56 pour la graine 659. **La question 1 du mandat n'a donc pas de réponse mesurable
sous votre propre critère**, bien que l'effet brut soit de +2,68 % avec un intervalle qui exclut zéro. Ce
n'est pas le régime long qui est bruyant, c'est la référence à laquelle on le compare.

**Une structure par horizon que la moyenne 60/90/120 masque.** Le prior n'est pas uniformément nuisible :

| Horizon | 5 | 10 | 15 | 30 | 60 | 90 | 120 |
|---|---|---|---|---|---|---|---|
| Gain de Pcal (%) | **+10,49** | **+5,69** | +1,80 | −2,30 | −2,69 | −2,30 | −2,02 |
| Sujets améliorés (%) | 98,7 | 93,5 | 75,3 | 29,9 | 23,4 | 22,1 | 26,0 |

> **La ligne « sujets améliorés » ne prouve rien — voir `COMPLEMENTS_5.md`, section 5.** Dans les contrastes
> placebo, où seule l'initialisation change, cette part atteint 97 à 100 % aux horizons courts : 100,0 % entre
> deux graines du seul bras D à 5 minutes, contre 98,7 % pour le contraste réel. Le contraste réel ne dépasse
> tous les placebos à aucun horizon, sur aucune partition. Cette part ne mesure que le signe de l'écart par
> sujet, jamais sa taille.

> **CORRIGÉ — voir `COMPLEMENTS_5.md`, section 4.** Cette ligne affirmait que le prior est un BÉNÉFICE franc
> aux horizons de 5 et 10 minutes, « loin du plancher ». **C'est faux** : le jugement appliquait à ces
> horizons le plancher de la fenêtre 60/90/120, soit 1,098, alors que le MARD y est dix fois plus petit.
> Recalculé à l'horizon même, le plancher vaut **9,39 à 5 minutes et 4,65 à 10 minutes**, contre des moitiés
> d'effet de 5,24 et 2,85 : les deux horizons sont **NON MESURABLE**, et aucun horizon n'est lu BÉNÉFICE sur
> aucune partition. Ce qui subsiste est le **signe** du gain, qui s'inverse entre horizons courts et longs de
> façon constante sur les deux partitions, les deux régimes et les six graines — une direction reproductible,
> pas une amplitude mesurée.

Le contraste principal porte sur 60/90/120 comme le mandat l'exige, donc la lecture reste PERTE.

**Référence obligatoire.** Contre la persistance (MARD 60/90/120 = 25,828 sur DEV), tout est BÉNÉFICE et loin
du bruit : D à 24 h/64 gagne **21,35 %**, IC [20,30 ; 22,26], 98,7 % des sujets améliorés ; Pcal **19,54 %** ;
D à 60 min/24 **19,19 %**.

---

## 4. Phase 3 — Ouverture unique de VALIDATION

**Aucun réentraînement, et ce n'est pas un raccourci.** `entrainer()` ne calcule de gradient que sur TRAIN
(`modeles5.py`, lignes 275 à 278 : `perte(J, …)`, `backward()`, `opt.step()`). DEV n'apparaît qu'à la
ligne 280, `mard_patient(E, prevoir(E, net))`, qui se borne à noter le score pour retenir la meilleure époque.
Les poids de `meilleur.pt` sont donc déjà ceux d'un réseau entraîné sur **TRAIN entier** — les 885 890
origines retenues — à l'époque fixée sur DEV. 3B a procédé de même (`3B/code/evaluer.py` : `ouvrir` fige les
empreintes, `VALIDATION` évalue).

Les empreintes SHA-256 des 24 réseaux ont été figées dans `verrous/OUVERTURE_VALIDATION_5.json`
(empreinte `356e85e61a05b1893517759f68c09b529bfe6dcb52f908f4df50678e431e1972`) **avant** que la partition ne
soit construite ; `verrou()` refuse une seconde écriture. La partition compte **137 sujets, aucun sans
origine, 1 498 564 origines** : Loop 107 sujets, ReplaceBG 27, AZT1D 3.

**Résultats par horizon**, moyenne des six graines (`VALIDATION_5.csv`) :

| | 5 | 10 | 15 | 30 | 60 | 90 | 120 | 60/90/120 |
|---|---|---|---|---|---|---|---|---|
| **MARD (%)** | | | | | | | | |
| D 24 h/64 | 1,981 | 3,841 | 5,657 | **10,442** | **17,192** | 21,123 | 23,450 | **20,588** |
| Pcal 24 h/64 | **1,815** | **3,694** | **5,608** | 10,730 | 17,745 | 21,742 | 24,091 | 21,193 |
| D 60 min/24 | 1,904 | 3,754 | 5,632 | 10,661 | 17,680 | 21,729 | 24,075 | 21,162 |
| Pcal 60 min/24 | 1,832 | 3,712 | 5,653 | 10,776 | 17,851 | 21,896 | 24,335 | 21,361 |
| persistance | 2,822 | 5,315 | 7,586 | 13,339 | 21,690 | 27,092 | 30,832 | 26,538 |
| **MAE (mmol/L)** | | | | | | | | |
| D 24 h/64 | 0,149 | 0,289 | 0,425 | 0,801 | 1,367 | 1,732 | 1,964 | 1,688 |
| persistance | 0,211 | 0,398 | 0,569 | 1,003 | 1,629 | 2,034 | 2,314 | 1,992 |
| **RMSE (mmol/L)** | | | | | | | | |
| D 24 h/64 | 0,228 | 0,424 | 0,608 | 1,133 | 1,904 | 2,391 | 2,695 | 2,330 |
| persistance | 0,303 | 0,562 | 0,797 | 1,386 | 2,207 | 2,724 | 3,073 | 2,668 |
| **Biais (mmol/L)** | | | | | | | | |
| D 24 h/64 | −0,017 | −0,029 | −0,056 | −0,213 | −0,525 | −0,818 | −1,038 | −0,794 |
| persistance | 0,002 | 0,004 | 0,005 | 0,010 | 0,015 | 0,016 | 0,014 | 0,015 |

Les quatre bras sous-estiment, de plus en plus loin dans l'horizon ; la persistance est par construction
presque sans biais. Erreurs dans les zones critiques, MARD 60/90/120 :

| | sous 3,9 mmol/L | au-dessus de 10 mmol/L |
|---|---|---|
| D 24 h/64 | **65,29** | 27,61 |
| Pcal 24 h/64 | 68,51 | 28,90 |
| D 60 min/24 | 67,59 | **27,34** |
| Pcal 60 min/24 | 66,96 | 29,27 |
| persistance | 82,64 | 24,59 |

L'hypoglycémie reste très mal prévue par tous les bras, à deux tiers d'erreur relative sur 60/90/120.

**Seuils de 7 % et 12 %, descriptifs et jamais optimisés.** Proportion de sujets dont le MARD est sous 7 % à
30 minutes et sous 12 % à 60 minutes :

| | sous 7 % à 30 min | sous 12 % à 60 min |
|---|---|---|
| D 24 h/64 | 3,89 % | 4,99 % |
| Pcal 24 h/64 | 3,41 % | 4,14 % |
| D 60 min/24 | 2,92 % | 4,02 % |
| Pcal 60 min/24 | 2,31 % | 3,41 % |
| persistance | 0,73 % | 1,46 % |

**Ce que VALIDATION confirme et ce qu'elle ne confirme pas.** L'ordre des quatre configurations est le même
que sur DEV : D 24 h/64 devant, puis D 60 min/24, puis Pcal 24 h/64, puis Pcal 60 min/24. Le renversement du
prior aux horizons courts se retrouve également. **Mais VALIDATION a déjà été ouverte en 3B et en 3C** : ce
n'est plus une confirmation indépendante, et le fait que l'ordre se reproduise ne lève pas cette réserve. Une
confirmation propre exigera `test.parquet`, qui reste scellé. Aucun contraste n'a été calculé sur VALIDATION :
les jugements de l'étape 5 sont ceux de DEV.

---

## 5. Comparaison à la littérature — contexte seulement

Karagoz, Breton et El Fathi (arXiv:2505.08821, IFAC 2025) publient sur DCLP3, avec un encodeur Crossformer
et une semaine d'historique : **7,19 % à 30 min, 12,07 % à 60 min, 18,41 % à 120 min**. Nos chiffres de
VALIDATION, pour D à 24 h/64 : 10,44 %, 17,19 %, 23,45 %.

**Ces nombres ne sont pas comparables, et ils sont donnés à titre de contexte uniquement.** Les différences
sont d'au moins cinq ordres : jeu de données différent (DCLP3 chez eux ; Loop, ReplaceBG et AZT1D chez nous),
découpage différent, **MARD groupé chez MetaboNet-Bench contre MARD par sujet chez nous** — le nôtre donne
un poids égal à chaque sujet, le leur à chaque origine —, **interpolation des trous chez eux et pas chez
nous**, et contexte différent. Aucune conclusion de supériorité ou d'infériorité ne peut être tirée dans un
sens ou dans l'autre, et aucune ne l'est ici. Les seules comparaisons rigoureuses de ce rapport sont celles
avec la persistance et entre nos propres bras.

**Le réglage « une semaine » vient de cet article et n'est pas de nous.** Il figure dans la grille à ce titre,
et le régime secondaire documenté de la section 2 est précisément cette cellule.

**Section 8 du mandat, non réalisable.** L'étude optionnelle demandait d'entraîner D sur DCLP3 seul.
**DCLP3 n'est pas dans nos partitions** : les 696 sujets de TRAIN, 77 de DEV et 137 de VALIDATION
proviennent de trois études seulement — Loop 545, ReplaceBG 138, AZT1D 13 (`DENSITE_ORIGINES.csv`, colonne
`etude`). L'y inclure demanderait de rouvrir la sélection de sujets de 3A, ce que le mandat interdit
(« réutiliser ceux de 3B et 3C, sans modification »). Cette étude est donc impossible dans les règles
données, et non pas seulement écartée faute de temps.

---

## 6. Vérifications, écarts au protocole, limites

**Recalcul indépendant.** Chaque chiffre de MARD, MAE, RMSE, biais, hypo et hyper a été recalculé depuis les
prévisions brutes relues sur disque, par un chemin qui ne partage aucune fonction de calcul avec
l'évaluation : `groupby` de pandas au lieu de `np.bincount` (`sorties/RECALCUL_*.csv`). Verdict **ACCORD**
dans les six cas, sous la tolérance de 1e-6 :

| Partition | Bras | Lignes | Écart maximal |
|---|---|---|---|
| DEV | D | 1 248 | 2,121e-07 |
| DEV | Pcal | 576 | 1,818e-07 |
| VALIDATION | D | 576 | 6,852e-08 |
| VALIDATION | Pcal | 576 | 7,182e-08 |
| DEV | persistance | 48 | 2,219e-07 |
| VALIDATION | persistance | 48 | 1,204e-07 |

Le pire cas est toujours `MARD_hypo`, la mesure la plus sensible puisqu'elle ne porte que sur les origines
sous 3,9 mmol/L ; les autres sont à 1e-9 ou mieux.

**Écarts au protocole, tous consignés dans les verrous.**

1. **Changement de modèle d'assistant**, d'Opus 5.6 à Opus 5, survenu pendant l'étape 5 et avant tout
   entraînement retenu. Mandat et code relus, les sept verrous de 3B et 3C vérifiés par SHA-256 et trouvés
   intacts, les 15 tests rejoués.
2. **Garde de VALIDATION propre à l'étape 5** (`OUVERTURE_VALIDATION_5.json`) : celles de 3B et 3C existent
   déjà et ne valent pas ouverture ici.
3. **Sélection d'époque sur un sous-échantillon de DEV**, 1 550 origines par sujet au plus, et non sur DEV
   entier : évaluer les 853 279 origines à chaque époque aurait coûté autant que l'entraînement. Les mesures
   rapportées, elles, sont toutes sur DEV complet.
4. **Plafond d'origines porté de 2 000 à 1 335**, pour retrouver la densité de 3B.
5. **Cinq sujets de TRAIN perdent toutes leurs origines** : une semaine de contexte après le 14ᵉ jour valide
   de 3C ne tient pas dans leur enregistrement.
6. **Largeur 128 retirée** de la grille, le budget de 8 h étant dépassé — prescrit par le mandat.
7. **Huit corrections de code après verrou**, sur cinq fichiers, chacune avec ses deux empreintes dans
   `verrous/CORRECTIONS_APRES_VERROU.json` : une clé mal lue dans `g_criblage.py` ; l'arrondi de
   `i_evaluer.py` porté de 5 à 9 décimales, incompatible avec la tolérance de 1e-6 ; le placebo de
   `m_contrastes.py` restreint aux quatre cellules de la phase 2 ; une `ValueError` à l'écriture de
   `JUGEMENT_5.json` ; la colonne `horizon` écrite en chaîne dans `i_evaluer.py` et `h_persistance.py` ;
   l'extension de `z_recalcul.py` à la partition VALIDATION. Aucune ne touche le protocole figé. Contrôle
   final : les trois verrous sont intacts, 14 des 19 fichiers de code sont identiques à leur empreinte de
   verrou, les 5 autres correspondent à une correction consignée, **aucun n'est modifié hors consignation**,
   et les **24 réseaux figés ont tous leur empreinte d'origine**.
8. **`n_validation.py` modifié après le verrou d'ouverture**, pour poser le masque `retenu.npy` de VALIDATION,
   entièrement à vrai puisque les partitions d'évaluation ne sont pas plafonnées. Ce fichier n'est dans aucun
   verrou — il n'existait pas au verrou de la phase 2 —, donc `correction_apres_verrou.py` ne pouvait pas
   l'enregistrer. Les empreintes des 24 réseaux, elles, sont restées celles figées avant l'ouverture, et la
   vérification en début d'évaluation l'a confirmé.

**Un défaut trouvé par la vérification elle-même.** `DEV_COMPLET.csv` a d'abord contenu des doublons : la
colonne `horizon` mêlait des entiers et la chaîne `60-90-120`, si bien que la déduplication ne reconnaissait
plus les lignes déjà écrites. Les lignes dupliquées étaient des copies exactes au neuvième chiffre, donc
aucun chiffre n'a changé — le contraste principal est identique après régénération complète —, mais
`z_recalcul.py` a refusé de comparer, et c'est ainsi que le défaut a été vu. Le fichier a été régénéré depuis
zéro : 312 lignes, zéro doublon.

**Limites à déclarer.**

- Le critère de placebo rend **la question 1 du mandat inatteignable** : le gain de contexte et de capacité
  n'est pas séparable du bruit entre graines, parce que la référence — la configuration de 3C — varie de
  4,09 % d'une graine à l'autre. Six graines par cellule ne suffisent pas à réduire ce plancher.
- Le verdict PERTE du contraste principal **passe le critère de 4,7 % de marge seulement**.
- **Trois graines seulement** pour la plupart des cellules du criblage, deux pour cinq d'entre elles. Les
  étendues rapportées sont donc des estimations grossières du bruit.
- La cellule retenue n'est **pas la plus stable** : 1 semaine / 64 l'est dix fois plus.
- **VALIDATION n'est plus indépendante** (3B, 3C, et maintenant l'étape 5).
- Aucun contraste, aucun intervalle de confiance n'a été calculé sur VALIDATION.
- Les horizons courts, où le prior paraît aider, **n'entrent pas dans le contraste principal** fixé par le
  mandat. Le complément 2 montre que ce gain apparent **n'est pas séparable du bruit entre graines** une
  fois le plancher recalculé à l'horizon même.
- L'hypoglycémie reste très mal prévue par tous les bras, et rien dans cette étape ne l'améliore.

**Aucune conclusion de qualité de prévision clinique n'est tirée ici**, et aucune comparaison avec un travail
publié n'est présentée comme un avantage ou un désavantage.
