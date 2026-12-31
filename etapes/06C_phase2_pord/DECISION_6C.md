# DÉCISION — ÉTAPE 6C

## Verdict

**Quatrième lecture de la section 3 du mandat : « Pord < Pcal — la contrainte degrade ; à rapporter tel
quel. »**

Confirmée sur DEV et sur VALIDATION, par les deux critères préenregistrés, aucun des deux n'étant mesuré
de justesse.

| | DEV | VALIDATION |
|---|---|---|
| **Principal — Pord contre Pcal** (60-90-120) | **−12,699 %** (IC −15,861 ; −9,980) | **−11,948 %** (IC −14,371 ; −9,825) |
| **Secondaire — Pord contre D** | **−15,263 %** (IC −18,812 ; −12,255) | **−14,968 %** (IC −17,547 ; −12,744) |
| Plancher placebo apparié, pire des bras | 1,027 | 1,158 |
| Sujets améliorés, principal | 7,79 % | 8,76 % |
| Graines défavorables, principal | **12 / 12** | **12 / 12** |
| Lecture, seuil préenregistré | PERTE | PERTE |
| Lecture, seuil conservateur de l'étape 5 | PERTE | PERTE |

L'effet vaut 10 à 25 fois le plancher de bruit entre graines. Les deux critères concordent ; il n'y a rien
à arbitrer.

## Ce que l'étape établit

Le prior de 6B est le premier de ce projet qui soit physiologiquement correct : 100 % des sujets
respectant l'ordre des effets, 100 % de sensibilité dans l'intervalle clinique, réponse à 50 g de +3,93
contre 3,41 pour la référence UOM. **C'est ce prior-là qui dégrade le plus la prévision.** Le prior inerte
de 3C, dont la réponse à 50 g valait +0,95 et dont 22,84 % des sujets seulement avaient une sensibilité
plausible, fait nettement mieux.

La plausibilité physiologique du prior et son utilité prédictive ne sont donc pas seulement dissociées,
comme l'étape 5 le laissait penser : **elles sont ici opposées.**

La dégradation est maximale à 30 minutes (−22,5 % contre D, sur les deux partitions) et s'atténue vers les
horizons longs sans jamais redevenir favorable. Pord bascule entre 5 et 10 minutes, là où Pcal basculait
entre 15 et 30.

## Ce que les analyses déclarées ajoutent

**5a.** L'hypothèse déclarée avant l'entraînement — la réponse insulinique sous-cliniquée serait la
première cause — **tient dans son signe** : la corrélation par sujet entre la sensibilité à 1 U estimée en
6B et le gain de Pord contre D est positive partout, +0,235 sur DEV (p = 0,040) et +0,319 sur VALIDATION
(p = 1,5e-4) sur 60-90-120. **Mais elle n'explique pas la perte** : 6 à 10 % de la variance, et à
30 minutes aucun sujet sur 77 ni sur 137 n'est amélioré, quelle que soit sa sensibilité. La sensibilité
module l'ampleur du dégât, elle n'en est pas la cause.

**5b.** La corrélation de κI a bien faibli, comme l'hypothèse le prévoyait : de −0,862 à −0,531 sur DEV et
de −0,842 à −0,437 sur VALIDATION. La mesure de l'étape 5 est au passage reproduite (−0,862 / −0,842 ici
contre −0,830 / −0,837 à six graines). Réserve à retenir : sur sept points, et avec des parts de
sensibilité presque colinéaires avec l'horizon, ces corrélations situent la bascule mais n'identifient
aucun paramètre — les Spearman valent ∓0,3929 pour les quatre paramètres à la fois.

## Piste, à établir et non établie

Le prior de 6B s'ajuste 5,74 fois moins bien aux glycémies que celui de 3C (mesuré en 6B), et son terme
physique vaut 2,038 contre 0,265 pour Pcal à la première époque, soit 7,7 fois plus. Le réseau est tiré
vers une trajectoire plus juste physiologiquement et plus fausse empiriquement, et c'est l'empirique qui
est noté. Le défaut ne serait alors ni dans la physique ni dans la contrainte d'ordre, mais dans le fait
que le couplage traite le prior comme une cible à suivre plutôt que comme une information à pondérer.
C'est cette piste, et non un réglage de la marge ou du poids du terme d'ordre, qu'une suite devrait
examiner.

## Ce qui est décidé

**Rien au-delà du constat.** Le mandat 6C s'arrête aux livrables : aucune phase suivante n'est engagée,
aucun jeu scellé n'est ouvert. `test.parquet`, PEDAP, OhioT1DM et T1D-UOM restent scellés.

VALIDATION a été ouverte une seule fois, après le gel consigné dans `VERROU_6C.json`
(`f6889ce8e6ba8ea868aca5b2f73ded6cd23603b9c2e3a018df191f2a02eb79e5`). Elle avait déjà été ouverte en 3B,
en 3C et à l'étape 5, et mesurée sans verdict en 6B : **ce n'est pas un test indépendant**, et une
confirmation propre exigera `test.parquet`.

## Écarts et corrections, tous consignés

- **Cinq écarts au mandat**, dans `PROTOCOLE_6C.json` : 6 graines neuves et non 12 (le tableau du §2 le
  dicte), 16,96 h de calcul et non 11, 110 303 paramètres pour D contre 108 696 pour les bras à prior,
  λ de Pord fixé à 0,003 comme Pcal, aucun réentraînement avant VALIDATION.
- **Témoin par paires du placebo corrigé** après coup (il ne produisait aucune comparaison pour douze
  graines) ; le plancher apparié qui porte le verdict est inchangé au chiffre près.
- **Critère du recalcul indépendant corrigé** : une tolérance uniforme de 1e-6 appliquée à des colonnes
  arrondies concluait à tort à une divergence de 4,805e-3, qui était l'arrondi lui-même. Sous le critère
  juste, 692 lignes par partition, 0 hors tolérance, ACCORD.
- **Hypothèse personnelle écartée par la mesure** : le plancher de 0,1 mmol/L du prior est touché par
  5 valeurs sur 22 147 250 dans TRAIN, et autant pour Pcal que pour Pord.
- **Complétion des livrables après le gel** consignée dans `AJOUTS_APRES_GEL_6C.json`, avec la preuve
  cellule par cellule qu'aucune ligne de DEV n'a été réécrite.

## Contrôles qui fondent ces chiffres

- Les 12 réseaux repris de l'étape 5 redonnent des MARD par sujet **identiques au bit** (écart
  0,000e+00), la persistance aussi.
- Une époque de Pcal/149 réentraînée sous le code dérivé reproduit l'étape 5 au bit près (obs, phys, DEV,
  DEV_long tous exactement 0).
- Le contraste Pcal contre D vaut −2,275 % ici à 12 graines contre −2,30351 % à l'étape 5 à 6 graines :
  **0,028 point d'écart**.
- Recalcul indépendant à deux niveaux, dont l'inférence refaite : ACCORD sur les deux partitions.
- `INTEGRITE_6C.json` : verdict `INTEGRITE COMPLETE` — 5 verrous de 6C et 5 verrous amont intacts, sources
  identiques, 36 réseaux inchangés, aucun identifiant de sujet dans les livrables partagés.
