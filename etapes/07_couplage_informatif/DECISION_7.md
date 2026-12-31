# DÉCISION — ÉTAPE 7

## Verdict

**Les deux contrastes principaux, préenregistrés avant tout entraînement :**

| Contraste | Règle | DEV | VALIDATION | Verdict |
|---|---|---|---|---|
| 1. `Pin` contre `D`, 60-90-120 | non-infériorité, marge **−1,1375 %** : borne basse de l'IC 95 % des 12 gains > −1,1375 | **+0,05007** | **+0,30960** | **ÉTABLIE** |
| 2. `Pin` contre `D`, 5 min | gain positif, séparable de zéro, **≥ 5,6 %** | +4,58548, p Holm 0,247, 8/12 | +4,95379, p Holm 0,224, 9/3 | **ÉCHEC** |

**La perte longue du couplage contraint est supprimée. Le gain court n'est pas conservé.**

## Laquelle des quatre lectures du §3.3

La règle de décision, écrite dans `i_contrastes7.py` avant que le moindre contraste ne soit calculé,
nomme aux deux partitions la **lecture D** — « supérieur à long terme → non prévu, et le meilleur cas.
À rapporter avec prudence et à confirmer » — parce que les deux IC 95 % excluent zéro par le haut.

**Les quatre lectures ne contiennent pas la combinaison obtenue.** Le résultat est, en toutes lettres :

- **horizon long : lecture D**, avec ses deux réserves — le surcroît de supériorité vaut +0,634 % et
  +0,775 % de MARD relative, soit 0,13 et 0,16 point de MARD, et il reste **sous le plancher de placebo**
  (1,03 et 1,16) au seuil conservateur de l'étape 5. Le mandat qualifiait lui-même D de « à rapporter
  avec prudence et à confirmer » : c'est exactement ce qui est rapporté ;
- **horizon court : la phrase de la lecture B** — « le couplage supprime la perte mais aussi le gain ».
  Le gain de `Pin` sur `D` à 5 min n'est pas nul (+4,59 % et +4,95 %), il n'est pas établi. Et
  `Pin contre Pcal` à 5 min vaut −6,96 % et −5,27 %, séparable aux deux partitions : le gain court de
  `Pcal` n'a pas été transféré.

**La lecture C est écartée sans ambiguïté : le couplage était bien la cause de la perte longue.**

## Le contraste le plus solide de l'étape

`Pin` contre `Pcal` sur 60-90-120 : **+2,84733 %** sur DEV et **+3,38414 %** sur VALIDATION, **12 graines
sur 12** dans le même sens aux deux partitions, p < 1e-5, mesurable même au seuil conservateur. Aux
horizons longs, le couplage informatif bat nettement le couplage contraint.

## Ce que cela autorise, sans le faire

1. **La famille « couplage » n'est pas épuisée.** La lecture C aurait fermé la piste ; elle est écartée.
2. **L'ambiguïté du §8 reste entière et se lève par une seule expérience** : `Pin` avec **λ = 0,003**,
   tout le reste identique. Si la perte longue réapparaît, elle vient du terme de résidu dans la perte ;
   sinon, de la façon dont le prior entre. 12 entraînements, environ 9 heures.
3. **Le gain court mérite son propre protocole.** Le plancher de placebo à 5 minutes vaut 11,35 % sur
   DEV et 10,58 % sur VALIDATION, soit près du double du seuil que le contraste devait franchir. Aucun
   protocole à 12 graines ne tranchera une question à 5 minutes ; il y faudrait beaucoup plus de graines,
   ou une mesure moins sensible à l'initialisation que le gain relatif sur une MARD de 2 %.
4. **Une tête qui exploiterait le prior sans l'imposer** — par exemple une sortie résiduelle autour du
   prior nu plutôt qu'une concaténation au contexte — est la suite naturelle du §5, première clé de
   lecture. Ce n'est pas testé ici.

**Rien de ceci n'est lancé. La suite est à décider, et à préenregistrer.**

## Ce que l'étape n'établit pas

- Que `Pin` soit utilement meilleur que `D` : 0,13 et 0,16 point de MARD, sous le plancher de placebo.
- Que la physique apporte de l'information aux horizons longs. Seulement que, sous ce couplage, elle
  cesse d'en retirer.
- Quoi que ce soit sur la qualité de prévision clinique. Aucune comparaison à un travail publié n'est
  faite : les seules comparaisons sont avec la persistance et avec nos propres bras.

## Intégrité

- `VERROU_7.json` = `fd3b34d9a3966e10…` : 36 réseaux et 30 fichiers de résultats sur DEV gelés avant
  l'ouverture **unique** de VALIDATION.
- Les 24 réseaux de `D` et `Pcal` repris de 6C sont vérifiés au bit, et leur MARD **par sujet** coïncide
  avec celui de 6C à **0,000e+00**.
- Reproduction au bit d'une époque de `D|149` et `Pcal|149` sous `modeles7.py` avant la campagne :
  **0,000e+00** sur `obs`, `phys`, les 7 MARD de DEV et `DEV_long`.
- **Incident déclaré** : les quatre verrous ont d'abord été écrits dans le dossier de 6C, hors du dossier
  de l'étape. Rien de 6C n'a été modifié ; consigné dans `sorties\INCIDENT_VERROUS_7.json` et
  `verrous\CORRECTIONS_APRES_VERROU_7.json`.
- **Trois chiffres du mandat ne se retrouvent pas** (2,70 % et non 2,9 % ; « +11,17 % » inexistant ;
  marge arithmétiquement à 1,1375 % et non 1,15 %), tous consignés au protocole.
- **Recalcul indépendant, sujet par sujet** : `1194 controles, 0 hors tolerance, pire marge 0.9965 ->
  ACCORD`. Une divergence de 1e-8 sur le MARD par sujet a été poursuivie jusqu'à sa cause — `metriques`
  forme `pr - y` en float32 avant de convertir — et tombe à `0.000e+00` dès qu'on reprend cette
  conversion. **284 chiffres du rapport** relus dans leurs fichiers, **0 non conformes**.
- **Intégrité : COMPLÈTE.** 36 réseaux sur 36 intacts, 24 sur 24 également conformes à `VERROU_6C`,
  6 verrous sur 6 cohérents, aucun identifiant de sujet ni nom de cohorte dans les cinq livrables
  partagés, 0 fichier modifié hors du dossier de l'étape depuis le 26/12 13h00.
- **VALIDATION n'est pas un test indépendant** : elle a déjà été ouverte en 3B, 3C, étape 5 et 6C.
  `test.parquet`, PEDAP, OhioT1DM et T1D-UOM **restent scellés**.
- `JUGEMENT_7.json` = `8498cdcd66d2040b…` rassemble toutes ces pièces, chacune relue dans son fichier.
