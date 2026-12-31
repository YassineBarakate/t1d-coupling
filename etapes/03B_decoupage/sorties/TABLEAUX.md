## MARD par bras et horizon (VALIDATION, moyenne des graines)

| Bras | 5 min | 10 min | 15 min | 30 min | 60 min | 90 min | 120 min | 60-90-120 |
|---|---|---|---|---|---|---|---|---|
| T (tabulaire) | 1,82 | 3,73 | 5,67 | 10,64 | 17,58 | 21,65 | 24,08 | 21,11 |
| D (direct) | 1,67 | 3,44 | 5,31 | 10,23 | 17,26 | 21,45 | 24,01 | 20,90 |
| S (capteur) | 1,67 | 3,45 | 5,34 | 10,28 | 17,26 | 21,43 | 23,97 | 20,89 |
| P0 (prior, λ=0) | 1,67 | 3,46 | 5,35 | 10,27 | 17,28 | 21,47 | 23,99 | 20,91 |
| P (prior, λ=0,003) | 1,72 | 3,47 | 5,34 | 10,25 | 17,26 | 21,45 | 23,98 | 20,90 |
| Prior seul (sans réseau) | 2,15 | 4,26 | 6,34 | 11,77 | 19,15 | 23,08 | 25,26 | 22,50 |
| Persistance | 2,82 | 5,32 | 7,59 | 13,33 | 21,68 | 27,17 | 31,00 | 26,62 |

## Autres métriques à 60-90-120 min

| Bras | MAE (mmol/L) | RMSE (mmol/L) | Biais (mmol/L) | MARD hypo <3,9 | MARD hyper >10 |
|---|---|---|---|---|---|
| T (tabulaire) | 1,73 | 2,39 | -0,81 | 67,74 | 27,47 |
| D (direct) | 1,71 | 2,36 | -0,78 | 66,12 | 26,73 |
| S (capteur) | 1,71 | 2,36 | -0,80 | 65,59 | 26,85 |
| P0 (prior, λ=0) | 1,71 | 2,36 | -0,78 | 66,07 | 26,74 |
| P (prior, λ=0,003) | 1,71 | 2,35 | -0,75 | 66,71 | 26,50 |
| Prior seul (sans réseau) | 1,85 | 2,52 | -0,91 | 70,88 | 29,55 |
| Persistance | 2,00 | 2,68 | 0,01 | 81,98 | 24,12 |

## Contrastes à 60-90-120 min, VALIDATION entière

| Contraste | Rôle | Gain relatif (%) | IC 95 % | p | p Holm | Patients améliorés | Lecture |
|---|---|---|---|---|---|---|---|
| P contre D | principal | 0,04 | -0,10 à 0,22 | 0,690 | — | 49 % | EQUIVALENCE |
| P contre P0 | residu physique | 0,08 | -0,02 à 0,18 | 0,123 | 0,246 | 51 % | EQUIVALENCE |
| P0 contre S | prior | -0,12 | -0,30 à 0,01 | 0,078 | 0,233 | 42 % | EQUIVALENCE |
| S contre D | capteur | 0,08 | -0,11 à 0,39 | 0,682 | 0,682 | 51 % | EQUIVALENCE |
| T contre D | modele tabulaire | -0,96 | -1,32 à -0,39 | 0,004 | 0,018 | 11 % | INDETERMINE |

## Contraste principal P contre D, par groupe

| Groupe | Patients | MARD P | MARD D | Gain relatif (%) | IC 95 % | Lecture |
|---|---|---|---|---|---|---|
| TOTAL | 137 | 20,90 | 20,90 | 0,04 | -0,10 à 0,22 | EQUIVALENCE |
| Loop | 107 | 21,24 | 21,24 | 0,00 | -0,15 à 0,23 | EQUIVALENCE |
| ReplaceBG | 27 | 19,68 | 19,68 | 0,01 | -0,13 à 0,14 | EQUIVALENCE |
| <18 | 42 | 23,59 | 23,55 | -0,15 | -0,32 à 0,02 | EQUIVALENCE |
| >=18 | 95 | 19,71 | 19,73 | 0,14 | -0,04 à 0,39 | EQUIVALENCE |

## MARD à 60-90-120 min par étude

| Groupe | Patients | Origines | T (tabulaire) | D (direct) | S (capteur) | P0 (prior, λ=0) | P (prior, λ=0,003) | Prior seul (sans réseau) | Persistance |
|---|---|---|---|---|---|---|---|---|---|
| AZT1D | 3 | 5 733 | 19,53 | 19,96 | 19,97 | 19,90 | 19,66 | 20,86 | 24,87 |
| Loop | 107 | 1 606 736 | 21,41 | 21,24 | 21,22 | 21,26 | 21,24 | 22,65 | 27,05 |
| ReplaceBG | 27 | 263 191 | 20,07 | 19,68 | 19,69 | 19,67 | 19,68 | 22,07 | 25,09 |

## MARD à 60-90-120 min par capteur

| Groupe | Patients | Origines | T (tabulaire) | D (direct) | S (capteur) | P0 (prior, λ=0) | P (prior, λ=0,003) | Prior seul (sans réseau) | Persistance |
|---|---|---|---|---|---|---|---|---|---|
| Dexcom G4 | 27 | 274 057 | 20,23 | 19,82 | 19,83 | 19,82 | 19,83 | 22,24 | 25,40 |
| Dexcom G5 | 12 | 211 258 | 19,64 | 19,44 | 19,48 | 19,45 | 19,49 | 20,84 | 24,48 |
| Dexcom G6 | 91 | 1 294 960 | 21,66 | 21,53 | 21,49 | 21,54 | 21,51 | 22,90 | 27,39 |
| non renseigne | 7 | 95 385 | 19,75 | 19,46 | 19,53 | 19,48 | 19,43 | 21,07 | 24,94 |

## MARD à 60-90-120 min par âge

| Groupe | Patients | Origines | T (tabulaire) | D (direct) | S (capteur) | P0 (prior, λ=0) | P (prior, λ=0,003) | Prior seul (sans réseau) | Persistance |
|---|---|---|---|---|---|---|---|---|---|
| <18 | 42 | 588 136 | 23,82 | 23,55 | 23,56 | 23,61 | 23,59 | 25,25 | 30,41 |
| >=18 | 95 | 1 287 524 | 19,91 | 19,73 | 19,71 | 19,72 | 19,71 | 21,28 | 24,94 |

## MARD à 60-90-120 min par étude et capteur

| Groupe | Patients | Origines | T (tabulaire) | D (direct) | S (capteur) | P0 (prior, λ=0) | P (prior, λ=0,003) | Prior seul (sans réseau) | Persistance |
|---|---|---|---|---|---|---|---|---|---|
| AZT1D / Dexcom G6 | 3 | 5 733 | 19,53 | 19,96 | 19,97 | 19,90 | 19,66 | 20,86 | 24,87 |
| Loop / Dexcom G5 | 12 | 211 258 | 19,64 | 19,44 | 19,48 | 19,45 | 19,49 | 20,84 | 24,48 |
| Loop / Dexcom G6 | 88 | 1 289 227 | 21,74 | 21,58 | 21,54 | 21,60 | 21,58 | 22,97 | 27,48 |
| Loop / non renseigne | 6 | 91 057 | 19,90 | 19,60 | 19,68 | 19,62 | 19,57 | 21,21 | 25,35 |
| ReplaceBG / Dexcom G4 | 26 | 258 863 | 20,12 | 19,72 | 19,73 | 19,71 | 19,72 | 22,14 | 25,19 |

## Dispersion entre graines

| Bras | Graine 149 | Graine 263 | Graine 397 | Étendue |
|---|---|---|---|---|
| D (direct) | 20,896 | 20,921 | 20,897 | 0,025 |
| S (capteur) | 20,886 | 20,893 | 20,885 | 0,008 |
| P0 (prior, λ=0) | 20,923 | 20,911 | 20,906 | 0,017 |
| P (prior, λ=0,003) | 20,881 | 20,903 | 20,907 | 0,026 |

## Seuils exploratoires

| Bras | MARD 30 min | Seuil 7 % | MARD 60-90-120 | Seuil 12 % |
|---|---|---|---|---|
| T (tabulaire) | 10,64 | non atteint | 21,11 | non atteint |
| D (direct) | 10,23 | non atteint | 20,90 | non atteint |
| S (capteur) | 10,28 | non atteint | 20,89 | non atteint |
| P0 (prior, λ=0) | 10,27 | non atteint | 20,91 | non atteint |
| P (prior, λ=0,003) | 10,25 | non atteint | 20,90 | non atteint |
| Prior seul (sans réseau) | 11,77 | non atteint | 22,50 | non atteint |
| Persistance | 13,33 | non atteint | 26,62 | non atteint |
