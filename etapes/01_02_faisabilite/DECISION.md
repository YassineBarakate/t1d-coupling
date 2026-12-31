# Décision : étapes 1 et 2

**Aucun correctif n'est retenu. A1 (B0) reste la référence.** Tout est rétrospectif, sous l'hypothèse que les événements sont connus à leur heure enregistrée. TEST n'a servi qu'à reproduire la persistance à l'étape 0 ; CAL n'a servi à aucun modèle.

## Verdicts

Gain relatif de MARD contre B0 ; bloc 60/90/120 min, sauf G (5/10/15 min).

| Bras | P1 (preuve principale) | P2 | SELECT | Décision |
|---|---|---|---|---|
| B1 : prior P+ | 0,05 % | 0,92 % | fermé | **NO_GO** |
| B2 : C0 + P+ | -0,25 % | -0,10 % | fermé | **NO_GO** |
| G : Gp0 corrigé | -1,29 % | -1,11 % | fermé | **NO_GO** (dégrade) |
| F : fiabilité causale | 0,04 % | -0,15 % | fermé | **NO_GO** |
| T : combinaison | – | – | – | non exécuté, aucun correctif à combiner |
| E : 0,5 B0 + 0,5 C | 1,66 % | 2,65 % | -0,06 % [-1,89 ; 1,41] | **NO_GO : NON CONFIRMÉ** |

E a été proposé après lecture de C sur SELECT. Il garde un gain de 5,3 % à 5/10/15 min sur SELECT, mais ce n'est pas son critère, et C seul fait encore mieux à ces horizons.

## Correction de lecture de l'étape 1

La règle verrouillée classait les événements futurs comme « levier à étudier ». **Cette lecture n'est pas retenue.**

- Le gain de O1 (25,9 % sur SELECT) vient surtout du basal futur de PAT1 et PAT2, qui réagit à la glycémie et en révèle donc une partie.
- Repas et bolus futurs seuls : 2,4 % sur P1 et 3,1 % sur P2 (analyse exploratoire).
- Par patient, O1 gagne 49 % et 41 % pour PAT1 et PAT2, contre 0,1 % et 4,5 % pour PAT3 et PAT4.
- O2 n'est pas un plafond absolu : c'est le résultat d'un modèle, sur ces données, avec ces entrées.

## Seuils exploratoires

| SELECT | 30 min (seuil 7 %) | 60 min (12 %) | 90 min (12 %) | 120 min (12 %) |
|---|---|---|---|---|
| B0 | 12,64 | 19,01 | 21,96 | 23,49 |
| C | 12,47 | 19,65 | 22,56 | 24,03 |
| E | 12,38 | 19,02 | 21,93 | 23,38 |
| O2, avec le futur | 9,92 | 14,17 | 16,45 | 18,05 |

Aucun modèle n'atteint ces seuils, même avec les entrées futures.

## Limites

- **Quatre patients.** Les IC décrivent la variabilité entre jours, pas entre patients. Les deux groupes de pompes comptent deux patients chacun.
- **Insuline.** `kappa_I` est à sa borne pour 3 patients sur 4 : aucun effet de P+ n'est attribué à l'insuline. Pour PAT3 et PAT4, le basal exporté ressemble à un programme fixe ; je ne peux pas établir que leur insuline est complète.
- **`tauC`.** La valeur calibrée archivée est égale à la valeur nominale. Le bras G n'a donc testé que la correction apprise.
- **Repas.** 714 des 1 395 hausses de plus de 3 mmol/L à 120 min sur SELECT n'ont aucun repas noté.
- **SELECT.** Ouvert une fois par étape. Il a été vu deux fois au total et n'est plus une confirmation indépendante pour la suite.
- **P2** avait déjà été consulté par P5, P6 et P6-bis.
- **Fréquence cardiaque.** Horloge non crédible ; exclue de O2.

## Écarts au protocole

1. Étape 1 : variante C+A sans fréquence cardiaque ajoutée avant le verrou ; décomposition de O1 ajoutée après les résultats, sur les plis seulement.
2. Étape 2 : 49 ajustements lancés sous un premier verrou ont été écartés sans lecture, puis refaits sous le verrou complété. Les deux séries sont identiques au bit.
3. LightGBM absent ; scikit-learn utilisé, comme prévu par le mandat.

## Traçabilité

`RAPPORT_ETAPE_1.md`, `RAPPORT_ETAPE_2.md`, `RESULTATS.csv`, `PREDICTIONS/`, `ENVIRONNEMENT.json`, verrous dans `etape1/` et `etape2/`, code et tests dans `code/` et `code2/`.

**STOP.** Aucune étape 3, aucun téléchargement, aucune ouverture de TEST sans nouveau mandat.
