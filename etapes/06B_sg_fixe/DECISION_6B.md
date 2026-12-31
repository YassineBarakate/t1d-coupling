# DÉCISION 6B

## Verdict : GO

Les cinq conditions préenregistrées au verrou `PROTOCOLE_6B`
(`5dd8a678ee3002f68b589e39ab0cf259a4921a0bc906257d25da60b3dbc80aff`) sont **toutes satisfaites** sur
TRAIN, au poids principal désigné par la règle.

| № | Condition | Seuil | TRAIN (696 sujets) | |
|---|---|---|---|---|
| 1 | Ordre respecté, tolérance 1e-3 mmol/L | ≥ 95 % | 100,00 % | ✔ |
| 2 | Sensibilité à 1 U dans [0,5 ; 6] mmol/L/U | ≥ 90 % | 100,00 % | ✔ |
| 3 | `κI` à une borne | < 10 % | 0,00 % | ✔ |
| 3 | `κM` à une borne | < 10 % | 0,43 % | ✔ |
| 4 | `Gref` à une borne | < 10 % | 0,00 % | ✔ |
| 4bis | `Gref` médian dans [5 ; 12] mmol/L | — | 9,593 | ✔ |
| 4bis | Part de `Gref` dans [4 ; 16] mmol/L | ≥ 90 % | 98,71 % | ✔ |
| 5 | Réponse médiane à 50 g, 120 min, dans [1,7 ; 6,8] | — | 3,925 | ✔ |

Poids principal : **r = 100**, désigné par la règle « le plus faible des trois rapports qui satisfait
la condition 1 ». C'est le seul des trois à la satisfaire : r = 1 donne 0,29 % et r = 10 donne
55,32 %.

## Ce que le GO établit

**Un prior ordonné, plausible et sans déplacement est atteignable par recalibrage**, dans les bornes
de P5, et non seulement existant par substitution. L'implausibilité ne migre pas une seconde fois :
`κI` et `κM` restent libres de leurs bornes, `Gref` revient dans son domaine physiologique — médiane
9,593 contre 25,179 en phase 1, part dans [4 ; 16] de 98,71 % contre 19,54 % — et `SG`, fixé à sa
valeur physiologique, est hors du jeu plutôt que contre une borne.

La condition de non-déplacement, qui était le cœur de l'étape, est donc remplie.

Les cinq conditions sont également satisfaites sur DEV (77 sujets) et sur VALIDATION (137), mesurées
en regard et sans verdict. Les trois distributions de `Gref` sont presque superposables — médianes
9,593 / 9,914 / 9,687 — et les trois sensibilités aussi — 0,867 / 0,871 / 0,867. Le résultat ne tient
donc pas à la partition de référence.

## Ce que le GO n'établit pas

- **Rien sur la prévision.** Aucun réseau n'a été entraîné. L'effet du prior contraint sur l'erreur
  de prévision est inconnu.
- **Pas l'amplitude clinique sur l'insuline.** La réponse médiane à 1 U à 120 min vaut −0,818 mmol/L,
  contre une attente clinique de −2 à −3. Elle est dans l'intervalle de plausibilité [0,5 ; 6], mais
  près de son plancher. La condition 2 porte sur cet intervalle, pas sur la plage clinique.
- **Pas un ajustement aux données préservé.** Le coût de données médian passe de 0,010715 (3C) à
  0,061463, un facteur **5,74**, davantage que le facteur 4,69 de la phase 1. Cette grandeur était
  rapportée sans seuil et ne change pas le verdict.

## Le NO-GO de la phase 1 n'est pas révisé

Il était préenregistré et reste le verdict de la formulation où `SG` était estimé, laquelle échouait
la condition 2 de l'étape 6 sur `SG` seul (78,45 % contre un seuil de 10 %). Cette étape est une
variante déclarée, jugée sur ses propres conditions, posées avant tout calcul.

## Un écart au mandat, signalé

Le mandat justifiait la règle de choix du poids en prédisant qu'« avec `SG` fixé, la contrainte a
moins de travail et un poids faible pourrait désormais suffire ». **La mesure infirme cette
prédiction.** À r = 1, fixer `SG` fait tomber la part respectant l'ordre de 3,30 % à 0,29 %. Fermer
le chemin le moins coûteux — baisser `SG` — ne donne pas moins de travail à la contrainte, mais
davantage. La règle reste celle qui était déclarée, et elle désigne r = 100.

## Ce qui est décidé ici, et ce qui ne l'est pas

**Décidé :** l'étape 6B s'arrête sur ses livrables. **La phase 2 n'est pas lancée**, conformément au
mandat, qui la proscrit quel que soit le verdict.

**Non décidé, et qui vous revient :** s'il faut entraîner un bras `Pord` avec ce prior. Le GO rend la
question posable ; il n'y répond pas. Les éléments à peser sont ci-dessus, et il faut y ajouter que
`VALIDATION` a déjà été ouverte en 3B, en 3C et à l'étape 5, de sorte qu'une phase 2 ne pourrait pas
la présenter comme une confirmation indépendante.

## Livrables

`PROTOCOLE_6B.json`, `PLAUSIBILITE_SG_FIXE_6B.csv`, `RAPPORT_6B.md`, `DECISION_6B.md`,
`JUGEMENT_6B.json`, `CORRECTIONS_APRES_VERROU_6B.json`, `CODE_HORS_VERROU_6B.json`.
