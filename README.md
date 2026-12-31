# t1d-coupling

Couplage d'un prior physiologique et d'un réseau de neurones pour la prévision
glycémique dans le diabète de type 1.

## 1. Ce que fait ce dépôt

Un modèle compartimental glucose-insuline à huit états fournit une trajectoire
*a priori* de la glycémie ; un encodeur Crossformer la corrige à partir de
l'historique récent. La question posée est de savoir si le prior apporte
quelque chose à la prévision, et à quels horizons.

**La réponse est non aux horizons longs.** Le prior calibré par sujet dégrade la
prévision à 60, 90 et 120 minutes par rapport au même réseau sans prior, et le
gain qu'il procure à 5 minutes ne survit pas quand on change la façon dont il
entre dans le réseau. Rendre le prior physiologiquement plausible aggrave la
dégradation au lieu de la corriger.

Ce dépôt contient le code, les verrous de préenregistrement et les rapports qui
établissent ce résultat, étape par étape.

## 2. Les résultats, en un tableau

MARD par sujet, en %, moyennée sur 12 graines, régime contexte 24 h et largeur
64. DEV : 77 sujets, 853 279 origines. VALIDATION : 137 sujets, 1 498 564
origines. Plus bas est meilleur.

| prédicteur | 5 min (DEV) | 60-90-120 (DEV) | 60-90-120 (VALIDATION) |
|---|---|---|---|
| persistance | 2,770 | 25,828 | 26,538 |
| **`D`** — réseau seul, sans prior | 2,032 | **20,330** | **20,652** |
| `Pcal` — prior calibré, couplage contraint | **1,805** | 20,792 | 21,209 |
| `Pord` — prior sous contrainte d'ordre | 1,917 | 23,433 | 23,743 |
| `Pin` — prior comme entrée informative | 1,929 | **20,200** | **20,491** |
| prior nu `Pcal`, sans réseau | 2,106 | 21,984 | 22,351 |
| prior nu `Pord`, sans réseau | 2,428 | 29,085 | 29,481 |

Le tableau complet, aux sept horizons, avec écarts-types entre graines,
médianes et quartiles entre sujets, est dans
[`etapes/11_tableau_horizons/TABLEAU_HORIZONS.md`](etapes/11_tableau_horizons/TABLEAU_HORIZONS.md).

Trois chiffres résument l'étude :

- `Pcal` contre `D` sur la fenêtre longue, DEV, 12 graines : **−2,27501 %**, douze
  graines sur douze défavorables.
- `Pcal` contre `D` à 5 minutes, DEV : **+11,18548 %** par bootstrap.
- **Plancher de bruit** : séparer les douze graines en deux groupes de trois et
  comparer les moyennes donne un écart de **1,03 à 1,16 point**. Tout effet plus
  petit que cela n'est pas mesurable dans ce dispositif.

Deux verdicts préenregistrés, rendus après ouverture de VALIDATION :

- `Pin` contre `D`, fenêtre longue, non-infériorité à la marge de 1,1375 % :
  **ÉTABLIE** (borne basse de l'IC 95 % : +0,05007 sur DEV, +0,30960 sur
  VALIDATION).
- `Pin` contre `D`, 5 minutes, seuil de 5,6 % : **ÉCHEC** (+4,58548 sur DEV,
  p de Holm 0,247, 8 graines sur 12 positives).

Autrement dit : un couplage où le prior n'est qu'une entrée parmi d'autres
supprime la perte longue, mais perd aussi le gain court.

## 3. Ce qui est préenregistré, et quand

Chaque étape a écrit ses verrous — protocole, contrastes attendus, seuils,
graines — **avant** de lancer le moindre entraînement, et avant toute lecture de
VALIDATION. L'index complet, avec dates et empreintes, est dans
[`verrous/INDEX.md`](verrous/INDEX.md).

**Réserve, et elle est importante.** Les horodatages sont ceux du système de
fichiers de la machine d'origine. Ce dépôt n'offre **aucun horodatage tiers** et
aucun historique de version antérieur à sa création : l'antériorité des verrous
y est *cohérente*, non *opposable*. Un relecteur qui mettrait en doute la bonne
foi du dépôt ne pourrait pas, avec ces pièces seules, exclure qu'un fichier ait
été écrit plus tard. Ce qui est établi, c'est que les 49 verrous et les quelque
1 200 fichiers publiés s'ordonnent sans contradiction. Les étapes ultérieures
devraient déposer leurs verrous sur un registre externe avant l'ouverture de la
partition de test.

VALIDATION a été ouverte six fois au total : en 3B, 3C, à l'étape 5, en 6C, à
l'étape 7 et en 7B, chaque fois une seule fois et après gel des résultats sur
DEV. Elle a été mesurée sans verdict en 6B, 6D et 6E. `test.parquet` n'a jamais
été ouvert.

## 4. Les données

**Ce dépôt ne contient aucune donnée de patient.** Il faut les obtenir
séparément.

Trois jeux sont utilisés, tous publics sur demande auprès de leurs dépositaires :
**Loop**, **ReplaceBG** et **AZT1D**. Après filtrage d'éligibilité — quatre
entrées requises : glycémie continue, basal, bolus et glucides — ils fournissent
910 sujets, répartis en TRAIN 696, DEV 77 et VALIDATION 137. Le découpage exact,
identifiant par identifiant, est publié dans
[`verrous/DECOUPAGE_PUBLIC.json`](verrous/DECOUPAGE_PUBLIC.json), avec la graine
20261222 et l'empreinte du fichier d'origine.

| étude | TRAIN | DEV | VALIDATION |
|---|---:|---:|---:|
| Loop | 545 | 61 | 107 |
| ReplaceBG | 138 | 15 | 27 |
| AZT1D | 13 | 1 | 3 |
| **total** | **696** | **77** | **137** |

La cohorte de faisabilité des étapes 1 et 2 — quatre sujets — est **pseudonymisée** en
`PAT1` à `PAT4`, parce que son étude d'origine, T1D-UOM, est sous accord d'utilisation :
des métriques par sujet issues d'un jeu restreint en sont un dérivé. La correspondance
avec les identifiants de source n'est pas publiée.

Trois autres jeux sont **réservés ou exclus** par le protocole et ne doivent pas
être ouverts pour reproduire cette étude : **PEDAP** (population la plus éloignée
du reste), **OhioT1DM** (seul groupe sous capteur Medtronic Enlite) et
**T1D-UOM** (exclue de l'entraînement et de la validation). Les gardes sont dans
le code : `noyau/acces.py` lève `EtudeFermee` sur ces trois jeux et `TestScelle`
sur toute colonne de `test.parquet` hors liste blanche.

## 5. Installation

Python 3.13.

```powershell
pip install -r requirements.txt
```

Puis définissez les quatre variables d'environnement décrites dans
[`CHEMINS.md`](CHEMINS.md) et ajoutez `noyau/` au `PYTHONPATH`.

### Processeur ou GPU, selon l'étape

Les étapes d'analyse numérique — **4A, 4B, 6D, 6E et 8** — tournent sur
**processeur seul** et ne chargent aucun réseau.

Les six étapes qui entraînent des réseaux — **3B, 3C, 5, 6C, 7 et 7B** —
**exigent CUDA et s'arrêtent sans**. Le module d'entraînement ouvre sur
`assert torch.cuda.is_available(), 'CUDA absent : arret'`, fixe l'appareil par
`DEV = v5.select_device('cuda')`, puis réserve une fraction de la mémoire du
GPU. Il n'existe aucun repli sur processeur dans ce dépôt.

### Machine de référence

Tous les temps publiés ici ont été mesurés sur :

| | |
|---|---|
| processeur | Intel Core Ultra 7 155H — 16 coeurs physiques, 22 logiques |
| mémoire vive | 16 Go |
| GPU | NVIDIA GeForce RTX 4060 Laptop |
| torch | 2.11.0+cu128, CUDA 12.8 |

Une **campagne de douze réseaux** au régime retenu — contexte 24 h, largeur 64,
25 époques — y prend **8,3 à 8,8 heures**, soit 2 530 à 2 620 secondes par
réseau. L'étude entière représente **125 réseaux entraînés et 64,8 heures** de
calcul, somme des durées enregistrées dans les `fini.json`.

## 6. Reproduire

Les étapes se suivent : chacune consomme les sorties de la précédente.

Les durées sont celles **mesurées** sur la machine d'origine, et relevées dans les
fichiers cités, sur la machine de référence de la section 5 : les six étapes
d'entraînement sur son GPU, les autres sur son processeur.

| étape | ce qu'elle fait | durée mesurée | relevée dans |
|---|---|---|---|
| `03A_audit` | audit des 12 études, éligibilité, unités | minutes | — |
| `03B_decoupage` | tirage des partitions, 10 réseaux | **2,60 h** | `sorties/DUREE_3B.json` |
| `03C_calibration` | calibration des 4 paramètres par sujet | **2,22 h** | `sorties/DUREE_3C.json` |
| `04A_analyse_numerique` | convergence, quadrature, identifiabilité | heures | voir le rapport |
| `05_contexte_capacite` | criblage, grille retenue puis phase 2 | **7,37 h** | `verrous/PROTOCOLE_5_PHASE1.json` |
| `06B_sg_fixe` | prior sous contrainte d'ordre, `SG` fixé | minutes | — |
| `06C_phase2_pord` | 24 entraînements, `D` / `Pcal` / `Pord` | **16,96 h** | `JUGEMENT_6C.json` |
| `07_couplage_informatif` | 12 entraînements, `Pin` | **8,76 h** | `sorties/CAMPAGNE_7.json` |
| `07B_pcal0` | 12 entraînements, `Pcal0` | **8,74 h** | `sorties/CAMPAGNE_7B.json` |
| `08_ukf` | filtre à points sigma, sans entraînement | ~1 h | `sorties/FENETRE_ECRETAGE_8.json` |
| `11_tableau_horizons` | relecture et consolidation | minutes | — |

Tous les scripts sont publiés, mais ils ne sont pas tous rejouables : les
implémentations V2 à V5 reprises dans `etapes/01_02_faisabilite/code2/sources/`
importent des modules de leur arborescence d'origine, qui n'est pas redistribuée.
Le détail est dans [`PORTEE_EXECUTION.md`](PORTEE_EXECUTION.md).

Chaque étape écrit un `RECALCUL_*.json` : un script indépendant de celui de
l'évaluation refait les chiffres du rapport, avec une tolérance de 1e-6. Lancez-le
d'abord : il échoue vite si l'environnement est mal configuré.

## 7. Ce qui ne se reproduit pas bit à bit

**Les poids des réseaux ne sont pas publiés** et ne se reproduisent pas à
l'identique sur une autre machine : `torch` ne garantit pas le déterminisme entre
versions de bibliothèque, versions de CUDA et architectures de GPU. Les graines sont fixées
et publiées, les MARD doivent se retrouver à l'écart-type entre graines près —
de 0,06 à 0,19 point selon l'horizon — mais pas à la décimale.

Les sorties figées dans les `RESULTATS_*.csv` et `VALIDATION_*.csv` sont celles
de la machine d'origine. C'est contre elles que les verrous ont été écrits.

## 8. Le modèle

État `x = (Gp, X, I, S1, S2, Q1, Q2, Gs)` : glucose plasmatique, action de
l'insuline, insuline plasmatique, cascade d'absorption de l'insuline (deux
compartiments), cascade d'absorption du repas (deux compartiments), glucose
mesuré par le capteur. Le champ de vecteurs est `official_rhs`
([`noyau/v3_core.py`](noyau/v3_core.py)) ; l'équation du capteur est
`dGs/dt = (Gp − Gs) / tauC`.

Quatre paramètres sont estimés par sujet : `kappa_I`, `kappa_M`, `Gref`, `SG`.
Cinq cinétiques sont fixées.

| paramètre | valeur | origine |
|---|---|---|
| `SG` | 0,02 min⁻¹ | Liu et al. 2019, Table 1 |
| `p2` | 0,02 min⁻¹ | Liu et al. 2019, Table 1 |
| `ke` | 0,138 min⁻¹ | Hovorka / Ramkissoon et al. 2018, Table 1 |
| `tauI` | 55 min | Ramkissoon et al. 2018, Table 1 (`t_maxI`) |
| `tauG` | 60 min | Liu et al. 2019, partie basse de l'intervalle [50, 140] |
| `tauC` | **8,2237 min** | voir la réserve ci-dessous |

**Réserve sur `tauC`.** La valeur vient de la Table 1 de Ramkissoon et al. 2018,
où elle était la *valeur initiale* d'un paramètre alors estimé entre 2 et 30
minutes. L'estimation par sujet sur les quatre patients T1D-UOM saturait la borne
haute — 29,80 min pour l'un d'eux, pour une borne à 30. La version suivante du
code a figé la constante à son amorce. **Aucune décision documentée ne justifie
ce gel**, et le document de fondation théorique du projet déconseille par
ailleurs de mélanger les paramètres nominaux de cette référence avec ceux de Liu.
Le point (c) de l'étape 4A mesure l'erreur de l'opérateur capteur pour `tauC` de
5 à 20 minutes : elle reste à la précision machine, donc le schéma est exact quel
que soit `tauC`, mais la valeur retenue reste sans justification propre.

## 9. Limites

- **910 sujets de trois études seulement**, toutes en boucle fermée ou sous
  pompe, aucune population pédiatrique, aucun capteur Medtronic.
- **Aucune validation prospective**, aucune évaluation en ligne. L'éligibilité
  des origines est définie rétrospectivement, y compris à partir de la qualité
  des journaux sur une fenêtre future : les conclusions valent pour cet
  échantillon filtré.
- **Aucune revendication clinique.** Ce dépôt ne mesure pas la sécurité d'un
  système de prévision ni son effet sur un patient.
- **Les repas non enregistrés** restent une limitation majeure : une part
  importante des hausses rapides de glycémie n'a aucun repas noté.
- Le poids corporel est renseigné pour 94 % des sujets, mais **n'entre dans
  aucune équation du modèle**.

## 10. Citer

Voir [`CITATION.cff`](CITATION.cff).

## 11. Licences

- **Code** (`noyau/`, `etapes/*/code/`) : MIT, voir [`LICENSE`](LICENSE).
- **Rapports, tables, verrous, figures** : CC BY 4.0, voir
  [`LICENSE-DONNEES`](LICENSE-DONNEES).

Ce dépôt n'est pas une copie bit à bit des dossiers de travail : cinq fichiers
partagés ont été factorisés dans `noyau/`, les chemins absolus remplacés par des
variables d'environnement, et l'encodage normalisé. Les 260 fichiers concernés et
leurs empreintes d'origine sont listés dans
[`noyau/COPIES.md`](noyau/COPIES.md).
