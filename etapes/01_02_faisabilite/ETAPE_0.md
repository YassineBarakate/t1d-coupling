# Étape 0 : environnement, reproduction et définition de P+

22/12/2026. **Verdict : PASS sur tous les points demandés.** Deux choix d'application de P+ restent à trancher avant l'étape 2 (section 4). L'étape 1 n'est pas commencée.

`R\` = `Codex\2026-11-27\bonjour-codex-je-t-autorise-construire\`

## 1. Synthèse

| Point | Verdict | Résultat |
|---|---|---|
| Exécutable | PASS | `$PYTHON/python.exe`, appelé avec `-B` |
| Versions | PASS | Python 3.13.5, torch 2.11.0+cu128, conformes à l'attendu |
| GPU | PASS | RTX 4060 Laptop, pilote 576.80, 8 188 Mio ; libre : 7 099 Mio selon torch, 6 487 Mio selon nvidia-smi |
| Calcul CUDA | PASS | produit et rétropropagation sur GPU ; écart maximal au CPU 6,1e-5 (sortie) et 5,6e-9 (gradient) |
| Installation | PASS | aucune installation, mise à jour ou création d'environnement |
| Effectifs | PASS | TRAIN 40 461, SELECT 8 067, TEST 13 489 |
| Plis internes | PASS | P1 : 24 179 / 7 996 ; P2 : 32 271 / 8 094 (ajustement / validation) |
| Persistance TEST | PASS | écart maximal 0,000048 pour une tolérance de 0,001 |
| Intégrité des entrées | PASS | 22 fichiers lus, 22 SHA-256 identiques à l'inventaire |
| Définition de P+ | PASS | établie dans le code, sans ambiguïté pour P6 (section 3) |

Détails : `ENVIRONNEMENT.json` (avec `pip freeze`, 405 lignes) et `ETAPE_0_CONTROLES.json`.

## 2. Persistance TEST

MARD par patient, puis moyenne à poids égaux des quatre patients.

| Horizon (min) | Attendu | Obtenu | Écart |
|---:|---:|---:|---:|
| 5 | 2,7745 | 2,774522 | 0,000022 |
| 10 | 5,1749 | 5,174898 | -0,000002 |
| 15 | 7,3654 | 7,365427 | 0,000027 |
| 30 | 12,9430 | 12,943015 | 0,000015 |
| 60 | 21,1897 | 21,189671 | -0,000029 |
| 90 | 26,2704 | 26,270381 | -0,000019 |
| 120 | 30,1082 | 30,108248 | 0,000048 |

TEST n'a servi qu'à cette reproduction et au décompte des origines.

## 3. Définition exacte de P+

**P+ n'est pas un jeu de paramètres unique. C'est, pour chaque patient, le meilleur de trois priors physiologiques, choisi sur validation interne.**

- **Candidats** : `B0_LOCAL`, `B1_I0`, `B2_I0`. Source : `R\T1D_P6_LOSS_PINN\pilot.py:106`.
- **Règle** : parmi ceux qui passent le garde-fou, la plus faible MARD moyenne à 60/90/120 min. `pilot.py:107` : `w=s0[s0.guard].sort_values("long_mard").iloc[0]`.
- **Garde-fou** : perte d'au plus 0,3 point à 5–30 min et 0,5 point à 60–120 min contre B0_LOCAL. `R\T1D_P5_IDENTIFIABILITE_DYNAMIQUE\p5.py:212`.
- **Paramètres** : kappa_I, kappa_M, Gref, SG (`p5.py:23`), cinétique nominale `f.K` pour le reste. Bornes : `p5.py:24`.
- **B1_I0** : SG fixé à la valeur nominale. **B2_I0** : les quatre paramètres libres (`p5.py:192`).
- **Objectif I0** : erreur relative (dénominateur max(y ; 2,2)) aux sept horizons, perte de Huber 0,15 (`p5.py:142-144` et `166`), sur une origine éligible sur trois (`p5.py:195`), trois départs.
- **B0_LOCAL** : ajustement continu historique, SG fixé, Huber 0,85 mmol/L (`p5.py:198`, `166`).
- **Injection dans le réseau** : les gains et SG du prior remplacent ceux d'A1 (`pilot.py:153-158`). Le réseau ne change pas.

Choix archivés, `RAPPORT_P6.md:13` et `PRIOR_SELECTION.csv` : « PAT1 B2_I0 / PAT2 B1_I0 / PAT3 B2_I0 / PAT4 B2_I0 ».

**À noter** : dans P6, P+ est comparé à `P0 = B0_LOCAL` (`pilot.py:132`). Ce n'est pas le prior HUBER de votre bras B0. Les 10,73 % de gain du prior annoncés par P6 ne prédisent donc pas le gain de B1 contre B0.

## 4. Deux décisions à prendre avant l'étape 2

La définition est claire, mais le P+ archivé dans P6 correspond au seul pli P2. Il a été ajusté sur les données allant jusqu'à environ 64 % de TRAIN, et choisi sur les suivantes, jusqu'à 80 %.

**a) Pli P1 : risque de fuite.** La validation de P1 couvre 60–80 % de TRAIN. Les paramètres P+ de P6 ont vu cette période. Il ne faut pas les utiliser sur P1.
- P5 contient déjà un ajustement propre à P1 : son pli 2, dont le bloc diagnostic commence à la même minute que la validation de P1 pour les quatre patients.
- **Proposition** : appliquer la même règle au pli 2 de P5 pour P1, et au pli 3 pour P2. Pour PAT2, le choix devient alors B2_I0 sur P1 et reste B1_I0 sur P2.

| Pli | Patient | Choix | kappa_I | kappa_M | Gref | SG |
|---|---|---|---:|---:|---:|---:|
| P1 (P5 pli 2) | PAT1 | B2_I0 | 0,0144779 | 0,0178217 | 8,19475 | 0,00723692 |
| P1 | PAT2 | B2_I0 | 0,0001 (borne) | 0,0172833 | 7,3005 | 0,0160987 |
| P1 | PAT3 | B2_I0 | 0,0001 (borne) | 0,0193712 | 5,03643 | 0,0127769 |
| P1 | PAT4 | B2_I0 | 0,0001 (borne) | 0,0276642 | 5,25736 | 0,00619273 |
| P2 (P5 pli 3) | PAT1 | B2_I0 | 0,0133561 | 0,0188889 | 7,69937 | 0,00820784 |
| P2 | PAT2 | B1_I0 | 0,0001 (borne) | 0,0122974 | 7,16116 | 0,02 (fixé) |
| P2 | PAT3 | B2_I0 | 0,0001 (borne) | 0,0175613 | 5,10171 | 0,012291 |
| P2 | PAT4 | B2_I0 | 0,0001 (borne) | 0,0234166 | 5,60447 | 0,00565477 |

**b) Passage à SELECT : aucun P+ ajusté sur tout TRAIN n'existe dans les archives consultées.** Il ne sera nécessaire que si B1, ou T incluant P+, est retenu.
- **Proposition** : réestimer P+ avec la même procédure et la même règle, ajustement et choix interne entièrement dans TRAIN, puis verrouiller avant d'ouvrir SELECT.
- **Autre choix** : garder les paramètres du pli P2, sans nouvel ajustement, mais avec un prior qui ignore la fin de TRAIN.

## 5. Limites à garder en tête

- La validation de P2 recouvre presque entièrement le bloc diagnostic C déjà consulté par P5, P6 et P6-bis. Un gain sur P2 est moins indépendant qu'un gain sur P1.
- kappa_I est à sa borne basse pour trois patients sur quatre, sur les deux plis : l'effet de l'insuline y est presque nul dans le prior.
- LightGBM n'est pas installé. L'étape 1 utiliserait scikit-learn 1.5.2, déjà présent, comme le mandat le permet.
- Les entrées préparées contiennent CGM, basal, bolus et glucides, mais ni macros, ni activité, ni fréquence cardiaque. Pour C+M, C+A et O2, il faudra les lire dans l'archive brute de Downloads ; leur alignement temporel n'a pas encore été vérifié.
- STOP_CAUSAL demeure : tout résultat sera rétrospectif, sous l'hypothèse d'événements connus à leur heure enregistrée.

## 6. Écarts et accès

- `networks.py`, `training.py`, `v5_final.py` et `gain_fit.py` n'ont pas été ouverts.
- Pour établir P+, j'ai aussi lu `p5.py` et ses tableaux de paramètres et de sélection : `pilot.py` les charge sans redéfinir les priors.
- Aucun script du projet n'a été exécuté. Écritures uniquement dans `T1D_V6_ETAPES_1_2\`.
- Aucune interruption de sécurité pendant cette reprise.
