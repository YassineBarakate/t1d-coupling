# Rapport de l'étape 2 : correctifs isolés

**Réponse courte.** Aucun des quatre correctifs (B1, B2, G, F) ne passe ses critères. T n'a donc pas été exécuté. La moyenne fixe E passe sur les deux plis internes, mais SELECT ne la confirme pas : gain de -0,06 % à 60/90/120 min (IC 95 % : -1,89 à 1,41).

Tous les résultats sont rétrospectifs et supposent que chaque événement est connu à son heure enregistrée (STOP_CAUSAL).

## Protocole et exécution

- Verrou : `etape2/PROTOCOLE_ETAPE_2_LOCK.json`, SHA-256 `c23f8a50…d255`, écrit avant tout entraînement retenu.
- 120 ajustements sur les plis (5 bras × 4 patients × 3 graines × 2 plis) et 12 réajustements de B0 sur tout TRAIN. Environ 11 minutes de calcul GPU.
- 25 époques fixes, dernière époque retenue : la validation du pli ne sert jamais à choisir l'époque. L'ordre des lots est identique entre bras.
- P1 est la preuve principale : gain d'au moins 1 %, au moins 3 patients sur 4, aucune perte de plus de 0,25 point de 5 à 30 min. P2 : ne pas perdre.
- Tests : tous PASS (`etape2/TESTS_ETAPE_2.json`). Ils couvrent la causalité, la positivité, l'ancrage du CGM, les gradients, l'initialisation et la reprise identique au bit. Les 4 modèles A1 archivés testés (graine 149, P2) sont rejoués à moins de 1e-14 point de MARD.
- P+ : pour les 8 couples patient-pli, la dernière cible d'ajustement ou de choix précède la première origine de validation. La marge minimale est de 5 minutes.

## Décision sur les plis internes

Gain relatif de MARD contre B0 (positif = meilleur). Bloc 5/10/15 min pour G, 60/90/120 min pour les autres. E est comparé à B0 moyenné sur ses trois graines.

| Bras | P1 : gain [IC 95 %] | Patients gagnants, P1 | P2 : gain [IC 95 %] | Verdict |
|---|---|---|---|---|
| B1 (prior P+) | 0,05 % [-1,38 ; 1,57] | 2/4 | 0,92 % [0,15 ; 1,78] | **NO_GO** |
| B2 (C0 + P+) | -0,25 % [-2,31 ; 1,96] | 1/4 | -0,10 % [-1,01 ; 1,24] | **NO_GO** |
| G (Gp0 corrigé) | -1,29 % [-1,84 ; -0,77] | 0/4 | -1,11 % [-1,52 ; -0,72] | **NO_GO** |
| F (fiabilité) | 0,04 % [-1,17 ; 1,22] | 2/4 | -0,15 % [-0,95 ; 0,62] | **NO_GO** |
| T | non exécuté | – | non exécuté | sans objet |
| E (0,5 B0 + 0,5 C) | 1,66 % [0,25 ; 3,07] | 4/4 | 2,65 % [0,59 ; 5,07] | passe sur les plis |

Après correction de Holm : E a p = 0,072 sur P1 et 0,020 sur P2 ; la perte de G a p = 0,005 sur les deux plis.

## Par patient et par groupe (P1, même bloc)

| Bras | PAT1 | PAT2 | {PAT1, PAT2} | PAT3 | PAT4 | {PAT3, PAT4} |
|---|---|---|---|---|---|---|
| B1 | -0,58 | 1,85 | 0,79 | **-1,33** | 0,02 | -0,66 |
| B2 | -0,90 | -0,13 | -0,46 | **-1,08** | 1,01 | -0,04 |
| G | **-1,46** | -0,16 | **-0,76** | **-1,56** | **-2,16** | **-1,86** |
| F | -2,58 | **0,81** | -0,67 | 1,96 | -0,55 | 0,71 |
| E | 0,69 | 0,66 | 0,67 | 0,15 | **5,04** | **2,59** |

En gras : l'IC 95 % exclut 0. IC complets, P2 et chaque horizon : `etape2/CONTRASTES_PLIS.csv`.

## MARD par horizon (%)

| Bras | 5 | 10 | 15 | 30 | 60 | 90 | 120 |
|---|---|---|---|---|---|---|---|
| **P1** B0 | 2,63 | 4,78 | 6,76 | 11,51 | 17,90 | 21,10 | 22,35 |
| B1 | 2,63 | 4,78 | 6,77 | 11,48 | 17,80 | 21,14 | 22,37 |
| B2 | 2,68 | 4,86 | 6,81 | 11,61 | 17,92 | 21,20 | 22,37 |
| G | 2,74 | 4,82 | 6,79 | 11,51 | 17,90 | 21,10 | 22,35 |
| F | 2,63 | 4,78 | 6,78 | 11,53 | 17,86 | 21,10 | 22,35 |
| C (étape 1) | 2,28 | 4,33 | 6,24 | 10,96 | 17,47 | 21,21 | 22,97 |
| E | 2,37 | 4,44 | 6,35 | 11,04 | 17,38 | 20,68 | 22,11 |
| **P2** B0 | 2,16 | 4,03 | 5,85 | 10,45 | 17,15 | 20,62 | 22,44 |
| B1 | 2,16 | 4,03 | 5,84 | 10,38 | 16,98 | 20,39 | 22,28 |
| B2 | 2,20 | 4,07 | 5,88 | 10,47 | 17,13 | 20,68 | 22,47 |
| G | 2,28 | 4,06 | 5,84 | 10,40 | 17,11 | 20,59 | 22,41 |
| F | 2,16 | 4,04 | 5,87 | 10,48 | 17,21 | 20,63 | 22,45 |
| C (étape 1) | 1,91 | 3,66 | 5,39 | 10,11 | 16,83 | 20,16 | 22,07 |
| E | 1,96 | 3,74 | 5,49 | 10,07 | 16,64 | 19,97 | 21,86 |
| **SELECT** B0 | 2,80 | 5,14 | 7,36 | 12,64 | 19,01 | 21,96 | 23,49 |
| B0 moyenné | 2,77 | 5,10 | 7,32 | 12,61 | 18,95 | 21,90 | 23,43 |
| C (étape 1) | 2,45 | 4,76 | 6,96 | 12,47 | 19,65 | 22,56 | 24,03 |
| E | 2,54 | 4,82 | 7,01 | 12,38 | 19,02 | 21,93 | 23,38 |

MAE, RMSE, biais et ratio à la persistance : `RESULTATS.csv`.

## SELECT (une ouverture, B0 et E)

E a été proposé **après lecture de C sur SELECT**. Cette partition n'était donc plus totalement vierge pour ce bras.

| E contre | Bloc | Macro [IC 95 %] | {PAT1, PAT2} | {PAT3, PAT4} |
|---|---|---|---|---|
| B0 moyenné | 60/90/120 | **-0,06 % [-1,89 ; 1,41]** | -1,37 [-4,46 ; 0,93] | 1,49 [-0,14 ; 3,10] |
| B0 moyenné | 5/10/15 | 5,31 % [4,84 ; 5,76] | 5,32 [4,63 ; 6,00] | 5,30 [4,72 ; 5,81] |
| C | 60/90/120 | 2,89 % [1,15 ; 5,01] | 4,34 [1,70 ; 7,69] | 1,08 [-0,75 ; 2,82] |
| C | 5/10/15 | -1,52 % [-2,33 ; -0,72] | -1,42 [-2,67 ; -0,25] | -1,68 [-2,56 ; -0,76] |

Par patient à 60/90/120 min, contre B0 moyenné : PAT1 1,11 % ; PAT2 -3,78 % ; PAT3 1,43 % ; PAT4 1,55 %. **Verdict : NON CONFIRMÉ.**

## Ce que ces résultats apprennent

- **G dégrade le court terme.** Le `tauC` calibré archivé vaut 8,2237 pour les quatre patients, comme la valeur nominale : la première moitié du correctif ne change donc rien. La correction apprise (facteur 0,80 à 1,16) augmente l'erreur à 5 min de 0,11 point.
- **P+ n'aide pas de façon fiable.** Le gain de P2 (0,92 %) ne se retrouve pas sur P1 (0,05 %). `kappa_I` étant à sa borne pour 3 patients sur 4, rien ne permet d'attribuer un effet à l'insuline.
- **L'architecture compte peu ici.** B2 contre B1 : -0,29 % [-1,17 ; 0,59] sur P1 et -1,03 % [-1,93 ; 0,08] sur P2 à 60/90/120 min.
- **À court terme, le modèle tabulaire C fait mieux que B0 et que E.** L'avantage de E sur B0 à 5/10/15 min vient de C.

## Contrôle de l'insuline (TRAIN, descriptif)

| | PAT1 | PAT2 | PAT3 | PAT4 |
|---|---|---|---|---|
| Pompe publiée (fournie par l'utilisateur) | Tandem t:slim X2 | Tandem t:slim X2 | MiniMed 780G | MiniMed 780G |
| Jours complets | 41 | 17 | 47 | 50 |
| Insuline totale, médiane (U/j) | 29,5 | 21,2 | 26,3 | 29,9 |
| Insuline par kg, médiane (U/kg/j) | 0,46 | 0,34 | 0,38 | 0,29 |
| Part basale | 62 % | 34 % | 37 % | 65 % |
| Bolus par jour, médiane | 7 | 10 | 5 | 3 |
| Jours sans insuline / sans bolus | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 2 |
| Bolus sans repas à ±30 min / ±60 min | 53 / 43 % | 48 / 38 % | 30 / 27 % | 76 / 64 % |
| Enregistrements de basal par jour | 158 | 119 | 9 | 7 |
| Débits de basal distincts | 1 717 | 778 | 7 | 6 |

- **PAT1 et PAT2 :** basal modulé en continu, cohérent avec une Tandem en mode automatique. Aucun manque évident.
- **PAT3 et PAT4 :** 6 ou 7 débits seulement, comme un programme fixe. La 780G peut ajuster l'insuline automatiquement ; soit ce mode était inactif, soit ces doses manquent dans l'export. Les données ne permettent pas de trancher, donc la complétude n'est **pas établie**.
- Le basal est maintenu à sa dernière valeur entre deux enregistrements (prétraitement d'origine). Pour PAT3, 21 % du temps se trouve dans des maintiens de plus de 6 h.

Source : `controle_insuline/CONTROLE_INSULINE_TRAIN.csv`.

## Écarts au protocole

- 49 ajustements avaient démarré sous un premier verrou, avant la réception des compléments. Ils ont été arrêtés et écartés sans lecture. Après la fin des jugements, comparaison : les 49 sont identiques au bit aux ajustements retenus.
- La validation de P2 avait déjà été consultée par P5, P6 et P6-bis.
- Le critère de P2 (« ne pas perdre ») a été précisé dans le verrou : gain d'au moins 0 sur le bloc principal et mêmes garde-fous à court terme.
