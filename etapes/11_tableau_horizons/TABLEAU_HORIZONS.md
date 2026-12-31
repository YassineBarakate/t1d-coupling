# TABLEAU CONSOLIDÉ DES ERREURS PAR HORIZON

MARD **par sujet**, convention de 3B / 3C / étape 5 / 6C : la MARD est moyennée dans chaque
sujet, puis entre sujets, à poids égal par sujet. La fenêtre 60-90-120 est la moyenne des trois
horizons, prise par sujet. Régime unique : contexte 24 h (288 pas), largeur 64.

**Relecture seule.** Aucun entraînement, aucun réseau chargé, **aucune ouverture nouvelle de
VALIDATION** : chaque chiffre vient d'un fichier déjà écrit par l'étape qui l'a produit.
DEV : 77 sujets, 853 279 origines. VALIDATION : 137 sujets, 1 498 564 origines.

---

## 1. MARD par sujet, en %

`moy` = moyenne entre sujets (des 12 graines moyennées). `σ_gr` = écart-type **entre graines**
du MARD moyen, en points de MARD. `méd`, `q1`, `q3` = médiane et quartiles **entre sujets**.

### DEV

| Horizon | Prédicteur | moy | σ_gr | méd | q1 | q3 |
|---|---|---|---|---|---|---|
| 5 | persistance | **2,770** | sans objet | 2,710 | 2,413 | 3,092 |
| 5 | D | **2,032** | 0,147 | 1,891 | 1,638 | 2,170 |
| 5 | Pcal | **1,805** | 0,060 | 1,725 | 1,497 | 1,993 |
| 5 | Pord | **1,917** | 0,065 | 1,822 | 1,629 | 2,115 |
| 5 | Pin | **1,929** | 0,121 | 1,812 | 1,532 | 2,097 |
| 5 | prior nu Pcal | **2,106** | sans objet | non calculé | non calculé | non calculé |
| 5 | prior nu Pord | **2,428** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 10 | persistance | **5,219** | sans objet | 5,020 | 4,557 | 5,649 |
| 10 | D | **3,857** | 0,158 | 3,609 | 3,274 | 4,200 |
| 10 | Pcal | **3,646** | 0,097 | 3,460 | 3,137 | 4,027 |
| 10 | Pord | **4,127** | 0,135 | 3,938 | 3,590 | 4,454 |
| 10 | Pin | **3,681** | 0,122 | 3,437 | 3,120 | 4,015 |
| 10 | prior nu Pcal | **4,203** | sans objet | non calculé | non calculé | non calculé |
| 10 | prior nu Pord | **5,710** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 15 | persistance | **7,461** | sans objet | 7,220 | 6,511 | 8,105 |
| 15 | D | **5,685** | 0,176 | 5,384 | 4,846 | 6,302 |
| 15 | Pcal | **5,544** | 0,097 | 5,354 | 4,778 | 6,144 |
| 15 | Pord | **6,544** | 0,160 | 6,255 | 5,591 | 7,100 |
| 15 | Pin | **5,527** | 0,126 | 5,235 | 4,742 | 5,972 |
| 15 | prior nu Pcal | **6,281** | sans objet | non calculé | non calculé | non calculé |
| 15 | prior nu Pord | **9,291** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 30 | persistance | **13,069** | sans objet | 12,949 | 11,556 | 14,249 |
| 30 | D | **10,390** | 0,184 | 10,083 | 9,071 | 11,435 |
| 30 | Pcal | **10,535** | 0,154 | 10,250 | 9,180 | 11,813 |
| 30 | Pord | **12,726** | 0,172 | 12,151 | 10,748 | 13,939 |
| 30 | Pin | **10,280** | 0,088 | 9,971 | 8,956 | 11,320 |
| 30 | prior nu Pcal | **11,678** | sans objet | non calculé | non calculé | non calculé |
| 30 | prior nu Pord | **18,350** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 60 | persistance | **21,123** | sans objet | 21,114 | 18,894 | 22,869 |
| 60 | D | **16,991** | 0,165 | 16,765 | 15,400 | 18,597 |
| 60 | Pcal | **17,360** | 0,136 | 17,152 | 15,477 | 19,368 |
| 60 | Pord | **20,398** | 0,140 | 19,584 | 18,334 | 22,511 |
| 60 | Pin | **16,928** | 0,186 | 16,640 | 15,403 | 18,550 |
| 60 | prior nu Pcal | **18,796** | sans objet | non calculé | non calculé | non calculé |
| 60 | prior nu Pord | **27,036** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 90 | persistance | **26,335** | sans objet | 26,611 | 23,803 | 28,683 |
| 90 | D | **20,864** | 0,216 | 21,176 | 19,376 | 22,834 |
| 90 | Pcal | **21,326** | 0,119 | 21,682 | 19,811 | 23,322 |
| 90 | Pord | **24,000** | 0,077 | 23,751 | 21,795 | 26,104 |
| 90 | Pin | **20,709** | 0,134 | 21,061 | 19,185 | 22,726 |
| 90 | prior nu Pcal | **22,531** | sans objet | non calculé | non calculé | non calculé |
| 90 | prior nu Pord | **29,646** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 120 | persistance | **30,025** | sans objet | 30,466 | 26,899 | 33,485 |
| 120 | D | **23,134** | 0,181 | 23,397 | 21,623 | 25,249 |
| 120 | Pcal | **23,691** | 0,104 | 24,023 | 21,920 | 26,156 |
| 120 | Pord | **25,900** | 0,116 | 25,526 | 23,668 | 28,327 |
| 120 | Pin | **22,962** | 0,106 | 23,218 | 21,588 | 24,858 |
| 120 | prior nu Pcal | **24,625** | sans objet | non calculé | non calculé | non calculé |
| 120 | prior nu Pord | **30,572** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 60-90-120 | persistance | **25,828** | sans objet | 26,064 | 23,365 | 28,154 |
| 60-90-120 | D | **20,330** | 0,147 | 20,586 | 18,982 | 22,367 |
| 60-90-120 | Pcal | **20,792** | 0,099 | 21,014 | 19,329 | 22,680 |
| 60-90-120 | Pord | **23,433** | 0,092 | 23,171 | 21,322 | 25,486 |
| 60-90-120 | Pin | **20,200** | 0,106 | 20,500 | 18,825 | 22,098 |
| 60-90-120 | prior nu Pcal | **21,984** | sans objet | non calculé | non calculé | non calculé |
| 60-90-120 | prior nu Pord | **29,085** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |

### VALIDATION

| Horizon | Prédicteur | moy | σ_gr | méd | q1 | q3 |
|---|---|---|---|---|---|---|
| 5 | persistance | **2,822** | sans objet | 2,714 | 2,408 | 3,154 |
| 5 | D | **2,028** | 0,157 | 1,840 | 1,623 | 2,187 |
| 5 | Pcal | **1,822** | 0,052 | 1,692 | 1,503 | 2,028 |
| 5 | Pord | **1,950** | 0,065 | 1,862 | 1,643 | 2,136 |
| 5 | Pin | **1,917** | 0,108 | 1,776 | 1,536 | 2,105 |
| 5 | prior nu Pcal | **2,139** | sans objet | non calculé | non calculé | non calculé |
| 5 | prior nu Pord | **2,478** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 10 | persistance | **5,315** | sans objet | 5,156 | 4,522 | 6,009 |
| 10 | D | **3,848** | 0,134 | 3,653 | 3,285 | 4,240 |
| 10 | Pcal | **3,695** | 0,092 | 3,495 | 3,145 | 4,100 |
| 10 | Pord | **4,213** | 0,129 | 4,045 | 3,576 | 4,586 |
| 10 | Pin | **3,699** | 0,113 | 3,488 | 3,140 | 4,033 |
| 10 | prior nu Pcal | **4,269** | sans objet | non calculé | non calculé | non calculé |
| 10 | prior nu Pord | **5,840** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 15 | persistance | **7,586** | sans objet | 7,341 | 6,427 | 8,657 |
| 15 | D | **5,710** | 0,164 | 5,454 | 4,881 | 6,217 |
| 15 | Pcal | **5,623** | 0,091 | 5,380 | 4,835 | 6,273 |
| 15 | Pord | **6,664** | 0,165 | 6,324 | 5,607 | 7,471 |
| 15 | Pin | **5,560** | 0,105 | 5,320 | 4,808 | 6,145 |
| 15 | prior nu Pcal | **6,370** | sans objet | non calculé | non calculé | non calculé |
| 15 | prior nu Pord | **9,495** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 30 | persistance | **13,339** | sans objet | 12,903 | 11,191 | 15,251 |
| 30 | D | **10,494** | 0,166 | 10,137 | 8,926 | 11,753 |
| 30 | Pcal | **10,722** | 0,133 | 10,302 | 8,941 | 12,060 |
| 30 | Pord | **12,960** | 0,196 | 12,341 | 11,040 | 14,902 |
| 30 | Pin | **10,394** | 0,075 | 10,146 | 8,824 | 11,607 |
| 30 | prior nu Pcal | **11,862** | sans objet | non calculé | non calculé | non calculé |
| 30 | prior nu Pord | **18,717** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 60 | persistance | **21,690** | sans objet | 21,396 | 18,492 | 24,682 |
| 60 | D | **17,281** | 0,189 | 17,127 | 14,893 | 19,402 |
| 60 | Pcal | **17,725** | 0,129 | 17,232 | 15,127 | 19,851 |
| 60 | Pord | **20,738** | 0,160 | 19,759 | 17,918 | 23,467 |
| 60 | Pin | **17,169** | 0,139 | 17,098 | 14,778 | 19,361 |
| 60 | prior nu Pcal | **19,134** | sans objet | non calculé | non calculé | non calculé |
| 60 | prior nu Pord | **27,460** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 90 | persistance | **27,092** | sans objet | 27,480 | 23,471 | 30,288 |
| 90 | D | **21,209** | 0,179 | 21,294 | 18,727 | 23,458 |
| 90 | Pcal | **21,776** | 0,125 | 21,910 | 18,926 | 24,168 |
| 90 | Pord | **24,332** | 0,094 | 23,974 | 20,927 | 27,055 |
| 90 | Pin | **21,020** | 0,084 | 21,159 | 18,476 | 23,380 |
| 90 | prior nu Pcal | **22,907** | sans objet | non calculé | non calculé | non calculé |
| 90 | prior nu Pord | **30,033** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 120 | persistance | **30,832** | sans objet | 31,075 | 26,885 | 34,539 |
| 120 | D | **23,466** | 0,215 | 23,707 | 21,208 | 26,023 |
| 120 | Pcal | **24,126** | 0,098 | 24,432 | 21,186 | 26,735 |
| 120 | Pord | **26,160** | 0,129 | 26,345 | 22,815 | 29,169 |
| 120 | Pin | **23,285** | 0,091 | 23,739 | 21,107 | 26,015 |
| 120 | prior nu Pcal | **25,011** | sans objet | non calculé | non calculé | non calculé |
| 120 | prior nu Pord | **30,948** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |
| 60-90-120 | persistance | **26,538** | sans objet | 26,832 | 23,030 | 29,543 |
| 60-90-120 | D | **20,652** | 0,158 | 20,705 | 18,329 | 22,634 |
| 60-90-120 | Pcal | **21,209** | 0,103 | 21,282 | 18,541 | 23,331 |
| 60-90-120 | Pord | **23,743** | 0,101 | 23,390 | 20,433 | 26,407 |
| 60-90-120 | Pin | **20,491** | 0,070 | 20,570 | 18,173 | 22,559 |
| 60-90-120 | prior nu Pcal | **22,351** | sans objet | non calculé | non calculé | non calculé |
| 60-90-120 | prior nu Pord | **29,480** | sans objet | non calculé | non calculé | non calculé |
| | | | | | | |

---

## 2. Gains relatifs contre `D`, en %

Signe **+** quand le prédicteur fait **mieux** que `D`. Le gain de la colonne `gain` est celui
des MARD moyennes ; les colonnes `t_*` sont le test t apparié **par graine** sur les 12 gains,
avec correction de Holm sur les sept horizons — la fenêtre 60-90-120 reste hors correction.
La persistance et les deux priors nus **n'ont pas de graine**, donc pas de test t.

### DEV

| Contraste | Horizon | gain | t_gain | IC 95 % | p Holm | graines + / − |
|---|---|---|---|---|---|---|
| persistance contre D | 5 | **-36,30** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 10 | **-35,34** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 15 | **-31,24** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 30 | **-25,78** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 60 | **-24,32** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 90 | **-26,22** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 120 | **-29,79** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 60-90-120 | **-27,04** | sans graine | sans graine | sans graine | sans graine |
| | | | | | | |
| Pcal contre D | 5 | **+11,19** | +10,70 | [+5,70 ; +15,69] | 0,003 | 11 / 1 |
| Pcal contre D | 10 | **+5,47** | +5,28 | [+1,89 ; +8,68] | 0,017 | 9 / 3 |
| Pcal contre D | 15 | **+2,49** | +2,40 | [+0,02 ; +4,78] | 0,098 | 8 / 4 |
| Pcal contre D | 30 | **-1,40** | -1,44 | [-3,27 ; +0,39] | 0,111 | 3 / 9 |
| Pcal contre D | 60 | **-2,17** | -2,18 | [-3,21 ; -1,15] | 0,003 | 1 / 11 |
| Pcal contre D | 90 | **-2,21** | -2,23 | [-3,13 ; -1,32] | 0,001 | 1 / 11 |
| Pcal contre D | 120 | **-2,41** | -2,42 | [-3,07 ; -1,76] | 4.11e-05 | 0 / 12 |
| Pcal contre D | 60-90-120 | **-2,28** | -2,28 | [-3,01 ; -1,55] | — | 1 / 11 |
| | | | | | | |
| Pord contre D | 5 | **+5,65** | +5,19 | [+0,40 ; +9,99] | 0,036 | 8 / 4 |
| Pord contre D | 10 | **-7,02** | -7,20 | [-10,86 ; -3,53] | 0,002 | 1 / 11 |
| Pord contre D | 15 | **-15,10** | -15,21 | [-18,21 ; -12,21] | 7.34e-07 | 0 / 12 |
| Pord contre D | 30 | **-22,48** | -22,51 | [-24,21 ; -20,82] | < 1e-08 | 0 / 12 |
| Pord contre D | 60 | **-20,05** | -20,06 | [-20,94 ; -19,19] | < 1e-08 | 0 / 12 |
| Pord contre D | 90 | **-15,03** | -15,04 | [-15,83 ; -14,25] | < 1e-08 | 0 / 12 |
| Pord contre D | 120 | **-11,96** | -11,96 | [-12,58 ; -11,35] | < 1e-08 | 0 / 12 |
| Pord contre D | 60-90-120 | **-15,26** | -15,27 | [-15,88 ; -14,66] | — | 0 / 12 |
| | | | | | | |
| Pin contre D | 5 | **+5,07** | +4,59 | [-1,20 ; +10,37] | 0,247 | 8 / 4 |
| Pin contre D | 10 | **+4,54** | +4,42 | [+1,65 ; +7,20] | 0,034 | 10 / 2 |
| Pin contre D | 15 | **+2,78** | +2,71 | [+0,57 ; +4,84] | 0,089 | 10 / 2 |
| Pin contre D | 30 | **+1,06** | +1,03 | [-0,16 ; +2,22] | 0,247 | 9 / 3 |
| Pin contre D | 60 | **+0,37** | +0,36 | [-0,80 ; +1,52] | 0,510 | 9 / 3 |
| Pin contre D | 90 | **+0,74** | +0,73 | [+0,03 ; +1,44] | 0,173 | 9 / 3 |
| Pin contre D | 120 | **+0,74** | +0,74 | [+0,17 ; +1,30] | 0,089 | 11 / 1 |
| Pin contre D | 60-90-120 | **+0,64** | +0,63 | [+0,05 ; +1,22] | — | 9 / 3 |
| | | | | | | |
| prior nu Pcal contre D | 5 | **-3,62** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 10 | **-8,99** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 15 | **-10,47** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 30 | **-12,39** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 60 | **-10,62** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 90 | **-7,99** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 120 | **-6,45** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 60-90-120 | **-8,14** | sans graine | sans graine | sans graine | sans graine |
| | | | | | | |
| prior nu Pord contre D | 5 | **-19,47** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 10 | **-48,05** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 15 | **-63,42** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 30 | **-76,61** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 60 | **-59,12** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 90 | **-42,09** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 120 | **-32,15** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 60-90-120 | **-43,06** | sans graine | sans graine | sans graine | sans graine |
| | | | | | | |

### VALIDATION

| Contraste | Horizon | gain | t_gain | IC 95 % | p Holm | graines + / − |
|---|---|---|---|---|---|---|
| persistance contre D | 5 | **-39,11** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 10 | **-38,11** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 15 | **-32,86** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 30 | **-27,10** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 60 | **-25,51** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 90 | **-27,74** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 120 | **-31,39** | sans graine | sans graine | sans graine | sans graine |
| persistance contre D | 60-90-120 | **-28,50** | sans graine | sans graine | sans graine | sans graine |
| | | | | | | |
| Pcal contre D | 5 | **+10,15** | +9,62 | [+4,57 ; +14,66] | 0,006 | 11 / 1 |
| Pcal contre D | 10 | **+3,97** | +3,82 | [+0,65 ; +7,00] | 0,045 | 9 / 3 |
| Pcal contre D | 15 | **+1,52** | +1,43 | [-0,82 ; +3,69] | 0,190 | 8 / 4 |
| Pcal contre D | 30 | **-2,17** | -2,20 | [-3,73 ; -0,68] | 0,026 | 3 / 9 |
| Pcal contre D | 60 | **-2,57** | -2,58 | [-3,59 ; -1,57] | 7.64e-04 | 0 / 12 |
| Pcal contre D | 90 | **-2,67** | -2,68 | [-3,42 ; -1,94] | 3.86e-05 | 0 / 12 |
| Pcal contre D | 120 | **-2,82** | -2,82 | [-3,54 ; -2,11] | 2.17e-05 | 0 / 12 |
| Pcal contre D | 60-90-120 | **-2,70** | -2,71 | [-3,41 ; -2,00] | — | 0 / 12 |
| | | | | | | |
| Pord contre D | 5 | **+3,87** | +3,37 | [-1,58 ; +8,31] | 0,162 | 8 / 4 |
| Pord contre D | 10 | **-9,49** | -9,61 | [-12,76 ; -6,46] | 6.61e-05 | 0 / 12 |
| Pord contre D | 15 | **-16,71** | -16,81 | [-19,85 ; -13,77] | 3.06e-07 | 0 / 12 |
| Pord contre D | 30 | **-23,49** | -23,53 | [-25,37 ; -21,69] | < 1e-08 | 0 / 12 |
| Pord contre D | 60 | **-20,00** | -20,01 | [-21,07 ; -18,95] | < 1e-08 | 0 / 12 |
| Pord contre D | 90 | **-14,73** | -14,73 | [-15,39 ; -14,07] | < 1e-08 | 0 / 12 |
| Pord contre D | 120 | **-11,48** | -11,49 | [-12,25 ; -10,73] | < 1e-08 | 0 / 12 |
| Pord contre D | 60-90-120 | **-14,97** | -14,98 | [-15,65 ; -14,30] | — | 0 / 12 |
| | | | | | | |
| Pin contre D | 5 | **+5,46** | +4,95 | [-0,58 ; +10,49] | 0,224 | 9 / 3 |
| Pin contre D | 10 | **+3,88** | +3,81 | [+1,57 ; +6,05] | 0,019 | 11 / 1 |
| Pin contre D | 15 | **+2,62** | +2,56 | [+0,64 ; +4,48] | 0,054 | 11 / 1 |
| Pin contre D | 30 | **+0,96** | +0,94 | [-0,20 ; +2,07] | 0,224 | 8 / 4 |
| Pin contre D | 60 | **+0,65** | +0,64 | [-0,38 ; +1,65] | 0,224 | 8 / 4 |
| Pin contre D | 90 | **+0,89** | +0,89 | [+0,43 ; +1,35] | 0,009 | 11 / 1 |
| Pin contre D | 120 | **+0,77** | +0,76 | [+0,25 ; +1,28] | 0,039 | 11 / 1 |
| Pin contre D | 60-90-120 | **+0,78** | +0,77 | [+0,31 ; +1,24] | — | 10 / 2 |
| | | | | | | |
| prior nu Pcal contre D | 5 | **-5,47** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 10 | **-10,94** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 15 | **-11,57** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 30 | **-13,04** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 60 | **-10,72** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 90 | **-8,01** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 120 | **-6,59** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pcal contre D | 60-90-120 | **-8,22** | sans graine | sans graine | sans graine | sans graine |
| | | | | | | |
| prior nu Pord contre D | 5 | **-22,16** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 10 | **-51,76** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 15 | **-66,29** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 30 | **-78,36** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 60 | **-58,90** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 90 | **-41,61** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 120 | **-31,89** | sans graine | sans graine | sans graine | sans graine |
| prior nu Pord contre D | 60-90-120 | **-42,75** | sans graine | sans graine | sans graine | sans graine |
| | | | | | | |

---

## 3. Trous — les cases non calculées, et pourquoi

| Case | Partition | Statut | Pourquoi, et où elle aurait dû l'être |
|---|---|---|---|
| médiane et quartiles entre sujets, `prior nu Pcal` | DEV | **non calculé** | 6E n'a conservé que les agrégats de `BALAYAGE_AMPLITUDE_6E.csv` (`MARD_par_sujet`, moyenne entre sujets, et `MARD_groupee`), jamais le vecteur par sujet. Aurait dû l'être à l'**étape 6E**, test A. Recalculable sur DEV, mais c'est un calcul **nouveau** : non lancé. |
| médiane et quartiles entre sujets, `prior nu Pord` | DEV | **non calculé** | idem, étape 6E. |
| médiane et quartiles entre sujets, `prior nu Pcal` | VALIDATION | **non calculé** | idem, et **non recalculable sans rouvrir VALIDATION**, ce que ce mandat interdit. Aurait dû l'être à l'étape **6E**, dont le protocole ouvrait VALIDATION pour évaluer α*. |
| médiane et quartiles entre sujets, `prior nu Pord` | VALIDATION | **non calculé** | idem, étape 6E. |
| écart-type entre graines, `persistance` | les deux | **sans objet** | la persistance n'a pas de graine : elle vaut `g0` répété aux sept horizons. |
| écart-type entre graines, les deux priors nus | les deux | **sans objet** | le prior nu est déterministe : c'est la trajectoire physique à facteur de correction 1, sans réseau. |
| test t apparié, `persistance` et priors nus contre `D` | les deux | **sans objet** | même raison : pas de graine, donc pas de gains appariés à tester. |

**Aucun autre trou.** Les cinq prédicteurs à graines (`D`, `Pcal`, `Pord`, `Pin`) et la
persistance ont leur MARD **par sujet** stocké aux deux partitions, donc moyenne, écart-type
entre graines, médiane et quartiles sont tous recalculables — et le sont ici.

**Ce qui n'a PAS été fait, et que je n'ai pas lancé de moi-même** : recalculer le prior nu
par sujet sur DEV. Cela demande de rejouer `prior_nu` sur les 853 279 origines de DEV — pas de
réseau, pas d'entraînement, quelques minutes de GPU. Il reste à décider.

---

## 4. Provenance

| Prédicteur | Fichier d'origine | Colonne / clé |
|---|---|---|
| persistance | `T1D_V6_ETAPE_7\donnees_privees\{part}\mard_sujets_persistance.npz` | clé `persistance\|0\|0\|0`, tableau (sujets, 7) |
| D | `T1D_V6_ETAPE_7\donnees_privees\{part}\mard_sujets_D.npz` | clés `D\|288\|64\|<graine>`, 12 graines |
| Pcal | `T1D_V6_ETAPE_7\donnees_privees\{part}\mard_sujets_Pcal.npz` | clés `Pcal\|288\|64\|<graine>`, 12 graines |
| Pin | `T1D_V6_ETAPE_7\donnees_privees\{part}\mard_sujets_Pin.npz` | clés `Pin\|288\|64\|<graine>`, 12 graines |
| Pord | `T1D_V6_ETAPE_6C\donnees_privees\{part}\mard_sujets_Pord.npz` | clés `Pord\|288\|64\|<graine>`, 12 graines |
| prior nu Pcal, prior nu Pord | `T1D_V6_ETAPE_6E\BALAYAGE_AMPLITUDE_6E.csv` | lignes `alpha == 1.0`, colonne **`MARD_par_sujet`** ; `horizon == -1` est la fenêtre 60-90-120 |

**`TABLEAU_HORIZONS.csv` est en forme longue** : une ligne par case, soit 1840 lignes, avec les
colonnes `tableau`, `partition`, `horizon`, `predicteur`, `mesure`, `valeur`, `statut`, `source`
et `raison`. Toute case du rapport s'y retrouve, avec le fichier dont elle vient et, quand elle
est vide, pourquoi. Les deux tableaux en forme large sont à côté, dans
`sorties\TABLEAU_MARD.csv` et `sorties\TABLEAU_GAINS.csv`.

Les 12 graines sont, dans l'ordre employé : 101, 149, 263, 397, 541, 647, 659, 673, 727, 787,
829, 983.

---

## 5. Quand deux fichiers donnent deux valeurs

### 5.1 `D` et `Pcal` : étape 5, 6C et étape 7 donnent-ils la même chose ?

**Oui, au bit.** MARD par sujet comparé sujet par sujet, graine par graine :

| Bras | Partition | Fichier comparé | Graines | Écart max |
|---|---|---|---|---|
| D | DEV | 6C | 12 | **0.000e+00** |
| D | DEV | etape 5 | 6 | **0.000e+00** |
| D | VALIDATION | 6C | 12 | **0.000e+00** |
| D | VALIDATION | etape 5 | — | fichier absent |
| Pcal | DEV | 6C | 12 | **0.000e+00** |
| Pcal | DEV | etape 5 | 6 | **0.000e+00** |
| Pcal | VALIDATION | 6C | 12 | **0.000e+00** |
| Pcal | VALIDATION | etape 5 | — | fichier absent |

Le fichier de VALIDATION de l'étape 5 est `metriques_sujets.npz`, d'un autre format : il n'y
a pas de `mard_sujets_*.npz` à comparer. L'étape 5 n'a que 6 graines au régime 288/64, les 6
autres ayant été ajoutées en 6C ; les 6 communes coïncident exactement.

### 5.2 Le prior nu : 6D et 6E ne donnent PAS la même valeur, et c'est une question de convention

Sur les 28 cases comparables :

- `AMPLITUDE_PRIOR_6D.csv`, colonne `MARD_prior_nu`, **coïncide exactement** avec la colonne
  `MARD_groupee` de 6E : écart max **0.000e+00** ;
- elle **s'écarte** de `MARD_par_sujet` de 6E jusqu'à **0.6405** point de MARD.

**L'écart vient de la convention, pas d'un désaccord de calcul.** 6D rapporte la MARD
*groupée* — toutes les origines dans une seule moyenne, donc les sujets à nombreuses origines
pèsent plus — là où ce tableau, comme 3B, 3C, l'étape 5, 6C et l'étape 7, emploie la MARD
*par sujet*. Les deux valeurs sont dans `sorties\CONCORDANCE_PRIOR_NU.csv`, colonne par
colonne. Je ne choisis pas : le tableau emploie `MARD_par_sujet` parce que c'est la convention
du mandat, et la valeur de 6D est reportée à côté.

6D n'a pas de ligne pour la fenêtre 60-90-120 : ce croisement-là n'existe que dans 6E.

### 5.3 Les gains recalculés ici contre ceux déjà publiés

64 lignes de `CONTRASTES_7.csv` et `CONTRASTES_6C.csv` reprises et recalculées :
écart max **4.983e-06** sur le gain, **4.926e-06** sur
le gain du test t. C'est l'arrondi à cinq décimales des fichiers publiés, et rien d'autre.
(`sorties\CONCORDANCE_GAINS_PUBLIES.csv`)

---

## 6. Recalcul indépendant

`sorties\RECALCUL_TABLEAU.json` : **3332 contrôles, 0 hors tolérance**, verdict **ACCORD**. Quatre passes, dont aucune ne réutilise une fonction du script qui a construit le tableau :

- **(a)** les 112 lignes du tableau 1 re-dérivées depuis les `npz` et le CSV de 6E, les
  quartiles par un **tri explicite avec interpolation linéaire** au lieu de `np.percentile`,
  les moyennes par une boucle au lieu de `.mean()` sur l'axe ;
- **(b)** les 96 lignes du tableau 2, avec le test t, l'IC de Student et Holm réécrits ;
- **(c)** les **752 nombres imprimés dans ce fichier**
  relus dans le markdown et comparés au CSV **à la décimale d'écriture** — trois décimales
  au tableau 1, deux au tableau 2. Cette passe attrape une erreur de mise en page, et pas
  seulement de calcul ;
- **(d)** les 1840 cases du livrable `TABLEAU_HORIZONS.csv` confrontées une à une aux
  deux tableaux larges, et toute case vide doit porter un statut qui l'explique.

La comparaison porte sur la **valeur brute**, jamais sur une valeur déjà arrondie.
