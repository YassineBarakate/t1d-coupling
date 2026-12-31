## Contrôle de plausibilité du prior calibré (TRAIN)

| Quantité | Min | Q1 | Médiane | Q3 | Max | Population 3B |
|---|---|---|---|---|---|---|
| Sensibilité à 1 U (mmol/L) | 0,001 | 0,049 | 0,227 | 0,471 | 3,154 | 0,180 |
| Repas de 10 g (mmol/L) | 0,001 | 0,029 | 0,213 | 0,463 | 2,551 | 0,127 |
| 60 g + 6 U sur 120 min (mmol/L) | 0,003 | 0,424 | 0,947 | 1,663 | 10,010 | 0,163 |
| Dérive vers Gref sur 120 min (mmol/L) | 0,004 | 0,546 | 1,030 | 1,766 | 4,163 | 1,057 |
| Part des événements | 0,001 | 0,389 | 1,054 | 2,377 | 228,878 | 0,154 |

## MARD par bras et horizon

| Bras | 5 min | 10 min | 15 min | 30 min | 60 min | 90 min | 120 min | 60-90-120 |
|---|---|---|---|---|---|---|---|---|
| D2 (direct) | 1,77 | 3,66 | 5,51 | 10,48 | 17,52 | 21,73 | 24,05 | 21,10 |
| Pcal0 (prior calibré, λ=0) | 1,79 | 3,70 | 5,66 | 10,64 | 17,85 | 21,85 | 24,27 | 21,32 |
| Pcal (prior calibré, λ=0,003) | 1,79 | 3,64 | 5,62 | 10,75 | 17,83 | 21,88 | 24,29 | 21,33 |
| M (moyenne seule) | 1,79 | 3,65 | 5,62 | 10,83 | 17,75 | 21,68 | 24,02 | 21,15 |
| Prior calibré seul | 2,14 | 4,27 | 6,38 | 11,87 | 19,15 | 22,93 | 25,04 | 22,37 |
| Prior M seul | 2,14 | 4,27 | 6,37 | 11,87 | 19,08 | 22,80 | 24,86 | 22,25 |
| Prior de population seul | 2,15 | 4,26 | 6,33 | 11,75 | 19,09 | 22,92 | 24,99 | 22,33 |
| Persistance | 2,82 | 5,32 | 7,59 | 13,34 | 21,68 | 27,08 | 30,82 | 26,53 |

## Autres métriques à 60-90-120 min

| Bras | MAE (mmol/L) | RMSE (mmol/L) | Biais (mmol/L) | MARD hypo <3,9 | MARD hyper >10 |
|---|---|---|---|---|---|
| D2 (direct) | 1,73 | 2,39 | -0,83 | 66,43 | 28,03 |
| Pcal0 (prior calibré, λ=0) | 1,75 | 2,40 | -0,86 | 69,09 | 29,25 |
| Pcal (prior calibré, λ=0,003) | 1,76 | 2,41 | -0,88 | 67,38 | 29,35 |
| M (moyenne seule) | 1,73 | 2,38 | -0,81 | 68,91 | 28,76 |
| Prior calibré seul | 1,84 | 2,50 | -0,88 | 73,63 | 30,95 |
| Prior M seul | 1,82 | 2,48 | -0,85 | 74,91 | 30,88 |
| Prior de population seul | 1,84 | 2,51 | -0,93 | 70,37 | 30,24 |
| Persistance | 1,99 | 2,67 | 0,02 | 82,72 | 24,45 |

## Contrastes à 60-90-120 min

| Contraste | Rôle | Gain relatif (%) | IC 95 % | p | p Holm | Patients améliorés | Lecture |
|---|---|---|---|---|---|---|---|
| Pcal contre D2 | principal | -1,11 | -2,64 à 0,36 | 0,146 | — | 42 % | INDETERMINE |
| Pcal contre Pcal0 | residu physique | -0,06 | -0,25 à 0,12 | 0,497 | 0,994 | 51 % | EQUIVALENCE |
| Pcal contre M | insuline et repas | -0,87 | -2,47 à 0,97 | 0,313 | 0,940 | 35 % | INDETERMINE |
| M contre D2 | retour vers la moyenne | -0,24 | -1,59 à 0,86 | 0,746 | 0,994 | 53 % | INDETERMINE |
| prior calibre seul contre prior M seul | prior sans reseau | -0,56 | -1,48 à 0,14 | 0,150 | 0,598 | 58 % | INDETERMINE |

## Contraste principal Pcal contre D2, par groupe

| Groupe | Patients | MARD Pcal | MARD D2 | Gain relatif (%) | IC 95 % | Lecture |
|---|---|---|---|---|---|---|
| TOTAL | 137 | 21,33 | 21,10 | -1,11 | -2,64 à 0,36 | INDETERMINE |
| Loop | 107 | 21,75 | 21,47 | -1,31 | -3,21 à 0,42 | INDETERMINE |
| ReplaceBG | 27 | 19,99 | 19,89 | -0,52 | -1,82 à 0,77 | INDETERMINE |
| <18 | 42 | 24,02 | 23,56 | -1,92 | -3,53 à -0,33 | PERTE |
| >=18 | 95 | 20,15 | 20,01 | -0,68 | -2,96 à 1,27 | INDETERMINE |
| Q1 (prior le moins reactif) | 35 | 20,87 | 20,98 | 0,55 | -2,28 à 4,03 | INDETERMINE |
| Q2 | 34 | 22,07 | 21,74 | -1,52 | -6,47 à 1,88 | INDETERMINE |
| Q3 | 34 | 21,20 | 20,84 | -1,74 | -3,02 à -0,39 | PERTE |
| Q4 (prior le plus reactif) | 34 | 21,22 | 20,85 | -1,76 | -3,83 à 0,23 | INDETERMINE |

## MARD à 60-90-120 min par étude

| Groupe | Patients | Origines | D2 (direct) | Pcal (prior calibré, λ=0,003) | M (moyenne seule) | Prior calibré seul | Persistance |
|---|---|---|---|---|---|---|---|
| AZT1D | 3 | 1 665 | 19,01 | 18,73 | 18,70 | 19,63 | 23,14 |
| Loop | 107 | 1 339 309 | 21,47 | 21,75 | 21,57 | 22,66 | 27,02 |
| ReplaceBG | 27 | 236 960 | 19,89 | 19,99 | 19,78 | 21,52 | 24,95 |

## MARD à 60-90-120 min par âge

| Groupe | Patients | Origines | D2 (direct) | Pcal (prior calibré, λ=0,003) | M (moyenne seule) | Prior calibré seul | Persistance |
|---|---|---|---|---|---|---|---|
| <18 | 42 | 450 837 | 23,56 | 24,02 | 23,63 | 25,24 | 30,29 |
| >=18 | 95 | 1 127 097 | 20,01 | 20,15 | 20,06 | 21,10 | 24,87 |

## MARD à 60-90-120 min par quartile de part des événements

| Groupe | Patients | Origines | D2 (direct) | Pcal (prior calibré, λ=0,003) | M (moyenne seule) | Prior calibré seul | Persistance |
|---|---|---|---|---|---|---|---|
| Q1 (prior le moins reactif) | 35 | 441 762 | 20,98 | 20,87 | 20,78 | 21,52 | 25,77 |
| Q2 | 34 | 447 273 | 21,74 | 22,07 | 22,12 | 22,84 | 27,45 |
| Q3 | 34 | 381 323 | 20,84 | 21,20 | 20,91 | 22,56 | 26,68 |
| Q4 (prior le plus reactif) | 34 | 307 576 | 20,85 | 21,22 | 20,81 | 22,59 | 26,24 |

## Dispersion entre graines

| Bras | Graine 149 | Graine 263 | Graine 397 | Étendue |
|---|---|---|---|---|
| D2 (direct) | 20,969 | 21,153 | 21,181 | 0,213 |
| Pcal0 (prior calibré, λ=0) | 21,068 | 21,200 | 21,695 | 0,627 |
| Pcal (prior calibré, λ=0,003) | 21,299 | 21,324 | 21,379 | 0,080 |
| M (moyenne seule) | 21,152 | 21,250 | 21,051 | 0,200 |

## Seuils exploratoires

| Bras | MARD 30 min | Seuil 7 % | MARD 60-90-120 | Seuil 12 % |
|---|---|---|---|---|
| D2 (direct) | 10,48 | non atteint | 21,10 | non atteint |
| Pcal0 (prior calibré, λ=0) | 10,64 | non atteint | 21,32 | non atteint |
| Pcal (prior calibré, λ=0,003) | 10,75 | non atteint | 21,33 | non atteint |
| M (moyenne seule) | 10,83 | non atteint | 21,15 | non atteint |
| Prior calibré seul | 11,87 | non atteint | 22,37 | non atteint |
| Prior M seul | 11,87 | non atteint | 22,25 | non atteint |
| Prior de population seul | 11,75 | non atteint | 22,33 | non atteint |
| Persistance | 13,34 | non atteint | 26,53 | non atteint |
