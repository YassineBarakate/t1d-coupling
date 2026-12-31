# Décision — Étape 3C

## Verdict par question

| Question | Verdict | Fondement |
|---|---|---|
| Le prior calibré par patient améliore-t-il la prévision à 60/90/120 min ? | **NON ÉTABLI** | Pcal contre D2 : −1,11 %, IC 95 % [−2,64 ; 0,36], INDÉTERMINÉ |
| Le prior calibré est-il physiologiquement réactif ? | **OUI** | Part des événements, médiane 1,0544 sur TRAIN, seuil 0,25 |
| Le prior calibré est-il cliniquement plausible ? | **NON** | 22,84 % des patients dans l'ordre de sensibilité attendu ; queue haute absurde |
| Le résidu physique (λ = 0,003) apporte-t-il quelque chose ? | **NON** | Pcal contre Pcal0 : −0,06 %, IC [−0,25 ; 0,12], ÉQUIVALENCE |
| L'insuline et les repas, dans le prior, apportent-ils quelque chose ? | **NON ÉTABLI** | Pcal contre M : −0,87 %, IC [−2,47 ; 0,97] |
| Un prior réactif prédit-il mieux qu'un prior de moyenne seule, sans réseau ? | **NON** | 22,37 contre 22,25 à 60-90-120 : le prior calibré est le moins exact des trois |
| Cette étape peut-elle trancher un effet de 1 % ? | **NON** | Plancher de bruit entre graines jusqu'à 2,89 %, IC excluant zéro |

## Ce que 3C établit

**Le motif de 3C était fondé et il a été traité.** Le prior de population de 3B était bien presque
inerte ; la calibration par patient a multiplié la part des événements par près de sept, de 0,1539 à
1,0544 en médiane. **L'ÉQUIVALENCE de 3B ne venait donc pas seulement d'un prior inerte** : avec un
prior sept fois plus réactif, le résultat reste du même ordre, et le bras direct D2 reste devant.

**La réactivité physiologique ne se convertit pas en exactitude.** Comparés sans réseau, les trois
priors se classent à l'envers de leur réactivité : moyenne seule 22,25, population 22,33, calibré 22,37
à 60-90-120. Les quartiles de réactivité vont dans le même sens : Q1, le moins réactif, est le seul où
Pcal fait mieux que D2.

**Une hypothèse est maintenant écartée.** Avant 3C, l'absence d'effet en 3B pouvait s'expliquer par un
prior inerte. Cette explication ne tient plus. Ce qui reste ouvert : un prior dont les cinétiques, et
pas seulement les gains, seraient ajustées, et surtout un prior dont les paramètres seraient
cliniquement plausibles, ce que la calibration I0 ne produit pas sur ces données.

## Ce que 3C n'établit pas

- **Rien de fin.** Le plancher de bruit entre graines atteint 2,89 % avec un IC excluant zéro, et le
  signe du contraste principal s'inverse entre DEV (+0,54 %) et VALIDATION (−1,11 %). Aucun écart
  inférieur à environ 3 % relatif n'est interprétable dans cette étape.
- **La cause de l'instabilité.** Les 12 réseaux de 3C surapprennent (époques retenues 1 à 11, contre 16
  à 24 en 3B), avec la même architecture, la même perte, le même budget, le même taux et une
  normalisation identique à 0,009 près. Le seul changement est l'exclusion des 14 premiers jours
  valides. Le mécanisme reste **inconnu**.
- **Un effet du traitement.** Il reste confondu avec l'étude et le capteur.

## Limites et écarts

- **VALIDATION a été ouverte une seconde fois**, après l'entraînement et le figement des empreintes des
  12 réseaux. Aucun choix de modèle n'y a été fait, mais ce n'est plus une confirmation totalement
  indépendante. Une confirmation propre exigera l'étape 3D.
- **Aucun réglage** : le taux de 3B a été repris, ce qui favorise le bras direct.
- **D et P de 3B ne sont que rappelés**, sur des origines différentes (1 875 660 contre 1 577 934) : ils
  ne sont pas comparables terme à terme aux bras de 3C.
- **Le prior calibré n'est pas utilisable chez un patient nouveau** : il exige 14 jours valides, soit 70
  à 83 jours de calendrier en médiane.
- Le modèle d'assistant a changé pendant 3C ; les 18 tests ont été rejoués et les verrous de 3B
  vérifiés avant tout entraînement retenu. L'étape 3B-bis est abandonnée.
- `code\diagnostic3c.py` a été écrit après le verrou ; aucun critère n'en dépend.
- Les seuils 7 % et 12 % sont rapportés et **non atteints** : 10,48 % à 30 min, 21,10 % à 60-90-120.

## Arrêt

STOP après ce document, conformément au mandat. Ni 3D, ni ouverture de `test.parquet`, ni des études
réservées sans nouveau mandat. `PLAUSIBILITE_PRIOR.csv` ne contient que des indices anonymes ;
`DECOUPAGE_3B_LOCK.json`, `donnees_privees\` et `sorties\dev\` contiennent des identifiants
pseudonymes et ne sont pas partageables.
