# ÉTAPE 7B — PROPOSITION, AVANT TOUT VERROU

**Rien n'est verrouillé, rien n'est entraîné.** Ce document répond au §10 du mandat : le contrôle des
chiffres, l'implémentation proposée, et les quatre points qui demandent votre arbitrage.

Dossier de sortie : `T1D_V6_ETAPE_7B\`. Seuls fichiers écrits à ce stade :
ce document, `code\a_controle7b.py` et `sorties\CONTROLE_MANDAT_7B.json`.

---

## 1. Contrôle du mandat — 40 pièces sur 43 se retrouvent

Détail complet dans `sorties\CONTROLE_MANDAT_7B.json`. Ce qui est vérifié et juste :

- les bornes du facteur, `exp(-1,2) = 0,30119` et `exp(1,2) = 3,32012` ;
- la tête de `Pcal` : `h = round(48 × 64 / 24) = 128`, 24 sorties ; l'encodeur à **94 336** paramètres ;
- **108 696** paramètres pour `Pcal` ;
- le régime et le découpage, relus dans `PROTOCOLE_7.json` ;
- l'ensemble des 12 graines ;
- **les quatre MARD du §4, aux neuf décimales**, et les deux excès :

| | MARD `Pcal` | MARD `D` | excès |
|---|---|---|---|
| DEV | 20,792250618 | 20,329747368 | **0,46250325** |
| VALIDATION | 21,209254671 | 20,651975918 | **0,55727875** |

- les quatre valeurs du contraste 4 : −2,27501 / −2,69843 (bootstrap), −2,28229 / −2,70561 (test t) ;
- **la bascule de `Pcal` est bien entre 15 et 30 minutes**, et c'est le seul changement de signe du
  profil, aux deux partitions ;
- les huit valeurs du prior nu de `Pcal` reprises de `TABLEAU_HORIZONS.csv` sont **inchangées** par
  rapport à `BALAYAGE_AMPLITUDE_6E.csv`, aux deux partitions ;
- le compte des ouvertures de VALIDATION est cohérent avec les verrous présents.

### Les trois écarts

**(a) L'ordre des graines.** Le mandat donne les 12 graines **triées** — 101, 149, 263, 397, 541, 647,
659, 673, 727, 787, 829, 983 — en les présentant comme « l'ordre employé depuis 6C ». L'ordre
réellement employé depuis 6C, celui du verrou, est :

```
149, 263, 397, 541, 659, 787, 101, 647, 673, 727, 829, 983
```

soit les 6 graines de l'étape 5 puis les 6 ajoutées en 6C. **Sans aucune conséquence** : les tests sont
appariés par graine, donc invariants à l'ordre, et l'ensemble est le même. Je propose de garder l'ordre
du verrou, pour que `GRAINES_7B.json` soit comparable aux verrous précédents.

**(b) La prémisse du §6 décrit `Pord`, pas `Pcal`.** Le §6 justifie votre attente ainsi : *« Aux horizons
longs le prior dérive dans le mauvais sens (6E) et un facteur borné ne peut pas le rattraper. »* Mesuré
en 6D pour le prior de `Pcal` :

| | rapport d'amplitude médian | mauvais sens | prior nu bat la persistance |
|---|---|---|---|
| `Pcal`, 60 à 120 min | **0,55 à 0,63** | 34 à 36 % des origines | **oui, aux 7 horizons, DEV et VALIDATION** |
| `Pord`, 30 à 60 min | 1,42 à 1,45 | 37 à 40 % | non, pire que la persistance dès 10 min |

Le défaut du prior de `Pcal` est une amplitude **trop petite** — il bouge à peine plus de la moitié du
mouvement réel — et non une dérive inversée. C'est le prior de `Pord` qui sur-réagit et se trompe de
sens avec une grande amplitude.

**Votre conclusion tient quand même, pour une autre raison.** Le prior nu de `Pcal` reste **moins bon
que `D`** aux horizons longs : 21,984 contre 20,330 sur la fenêtre 60-90-120 (DEV), 22,351 contre
20,652 (VALIDATION). Un facteur borné dans [0,30119 ; 3,32012] ne peut pas transformer un prédicteur
inférieur en prédicteur supérieur, quelle que soit la perte. L'argument structurel est donc intact ;
c'est sa formulation qui est à corriger, et je la corrigerai dans le rapport plutôt que de la recopier.

**(c) La durée.** Le mandat annonce « environ 9 heures d'après la médiane de `Pcal` en 6C ». La médiane
mesurée sur les 12 `fini.json` de `Pcal` en 6C vaut **2 535,0 s**, soit **8,45 h** pour 12 réseaux. Sans
conséquence, mais le rapport écrira 8,45 h.

---

## 2. Contrôle de capacité — déjà passé, et mesuré

Le §1 dit que c'est « un contrôle à passer, pas une question ouverte ». Il est passé, **avant toute
dérivation**, en instanciant un bras nommé `Pcal0` sous `modeles6c.py` **tel quel** :

```
colonnes de contexte : 23
  D       110303 parametres | tete h = 168, 7 sorties | encodeur 94336
  Pcal    108696 parametres | tete h = 128, 24 sorties | encodeur 94336
  Pord    108696 parametres | tete h = 128, 24 sorties | encodeur 94336
  Pcal0   108696 parametres | tete h = 128, 24 sorties | encodeur 94336
```

La raison est dans le code : `Reseau.__init__` (ligne 68) écrit
`h = round((63 if bras == 'D' else 48) * w / 24)` et `n = 7 if bras == 'D' else 24`, et `forward`
(ligne 74) teste `if s.bras == 'D'`. Les trois branches testent **l'égalité à `'D'`**, jamais une liste.
Tout bras qui n'est pas `D` reçoit donc l'architecture de `Pcal`, le couplage multiplicatif compris,
**sans qu'une seule ligne soit touchée**. λ n'est pas un paramètre : il n'apparaît que dans `perte()` et
dans `(ob + LAM[bras] * ph).backward()`.

---

## 3. Implémentation proposée — trois substitutions, et trois seulement

`modeles7b.py` dérivé de `modeles6c.py`, comme `modeles7.py` l'a été, par `b_deriver_modeles7b.py` qui
imprime le diff et scelle les deux empreintes dans `DERIVATION_MODELES_7B.json` :

| # | Substitution | Pourquoi |
|---|---|---|
| 1 | `from commun6c import *` → `from commun7b import *` | racine d'écriture de l'étape 7B |
| 2 | `LAM = {'D': 0., 'Pcal': .003, 'Pord': .003}` → `+ 'Pcal0': 0.`<br>`BRAS = ('D', 'Pcal', 'Pord')` → `('D', 'Pcal', 'Pord', 'Pcal0')` | **la seule différence de fond** |
| 3 | `garde_validation_6c` → `garde_validation_7b` (2 occurrences) | VALIDATION fermée tant que `VERROU_7B.json` n'existe pas |

`modeles7.py` en avait eu six ; ici trois suffisent, parce que `Pcal0` n'a besoin d'aucun changement
d'architecture. **C'est la coupe la plus propre que ce projet ait pu faire** : une seule constante
change, et elle n'entre ni dans le compte de paramètres, ni dans la passe avant, ni dans l'état initial.

`commun7b.py` reprend `commun6c` et ne déplace que les racines d'écriture, avec trois ajouts :

- **`verrou()` et `verifier()` redéfinies pour viser le `V` de l'étape 7B.** Vous le demandez
  explicitement au §8, et c'est exactement l'incident de l'étape 7 : ces deux fonctions sont définies
  dans `commun6c` et se referment sur le `V` de ce module-là, donc redéfinir `V` ne suffit pas.
  `e_verrous7b.py` imprimera le chemin absolu de chaque verrou écrit, et un contrôle vérifiera
  qu'aucun fichier `*_7B.*` ne se trouve ailleurs que sous `T1D_V6_ETAPE_7B\verrous`.
- `theta('Pcal0', part)` → le `theta_PCAL.npy` de 3C, **le même fichier que `Pcal`**.
- `avec_q = False` pour `Pcal0`, comme pour `D` et `Pin`. C'est sûr : `perte()` renvoie
  `obs, torch.zeros(())` dès `lam == 0` sans toucher `J.q`, et `entrainer()` ne lit `J.q` nulle part
  ailleurs. `v5.integral_defect` ne sera donc jamais appelée.

### Le contrôle 2.1, tel que je le lancerai

Une précision qui compte : le contrôle rejoue `Pcal|149` **dans sa propre configuration de 6C**, donc
avec λ = 0,003 et `avec_q = True`. C'est le seul moyen que `phys` soit non nul et reproduise son
`fini.json`. `Pcal0` est un bras **nouveau**, ajouté à côté ; `LAM['Pcal']` n'est pas modifié. Le
contrôle porte donc sur `D|149` (λ = 0) et `Pcal|149` (λ = 0,003), et exige 0,000e+00 sur `obs`, `phys`,
les 7 MARD de DEV et `DEV_long`. S'il échoue, j'arrête et je vous le dis.

---

## 4. Ce qui demande votre arbitrage

### 4.1 L'IC du partage — une subtilité que la formule ne tranche pas

Le §4 fixe la formule, et je ne la rediscute pas :

```
part de lambda   = (MARD_Pcal - X) / excès        part du couplage = (X - MARD_D) / excès
```

avec l'excès **constant**, celui des moyennes à 12 graines que vous déclarez. Les deux parts somment
alors à 1 exactement, comme vous l'écrivez. Mais vous demandez aussi un IC 95 % « en propageant les
douze gains appariés par graine », et là deux propagations sont possibles :

- **(i) dénominateur fixe** : `part_λ(s) = (Pcal_s − X_s) / excès`, l'excès restant la constante
  déclarée. L'IC se lit directement sur les 12 valeurs. Mais par graine les deux parts somment à
  `(Pcal_s − D_s) / excès`, qui ne vaut 1 qu'**en moyenne**.
- **(ii) dénominateur apparié** : `part_λ(s) = (Pcal_s − X_s) / (Pcal_s − D_s)`. Les deux parts somment
  à 1 **pour chaque graine**, ce qui est plus cohérent avec l'idée de partage, mais la moyenne des 12
  rapports ne coïncide pas exactement avec le rapport des moyennes, donc l'IC n'est pas centré sur
  l'estimation ponctuelle de la formule.

**Je propose** : estimation ponctuelle par votre formule, telle quelle ; IC par **(ii)**, qui préserve
la somme à 1 ; et **(i)** rapportée à côté, dans `PARTAGE_LAMBDA_7B.json`, avec la différence entre les
deux. Aucune des deux n'est choisie après coup — les deux seront écrites au verrou. Dites-moi si vous
préférez (i) comme IC principal.

### 4.2 Le dénominateur de tau peut être petit

Le §7 demande `tau = (MARD_bras − MARD_D) / (MARD_prior_nu_Pcal − MARD_D)`. Aux horizons courts ce
dénominateur est **petit et change de signe** : sur DEV il vaut 2,106 − 2,032 = **+0,074** à 5 min,
4,203 − 3,857 = +0,346 à 10 min, mais 6,281 − 5,685 = +0,596 à 15 min et 21,984 − 20,330 = +1,654 sur la
fenêtre longue. À 5 minutes, tau sera donc très sensible : une variation de 0,01 point de MARD au
numérateur déplace tau de 0,14. Je le calculerai comme demandé, aux sept horizons, **et j'imprimerai le
dénominateur dans `TAU_7B.csv`** pour que la fragilité soit visible, plutôt que de la masquer dans un
seul nombre. Je ne tronque ni ne filtre rien.

### 4.3 Et si `Pcal0` tombe hors des quatre lectures

Le §5 prévoit les quatre cas par la **part de λ**, mais la lecture A ajoute une condition sur `Pcal0`
(« perd encore à `D` ») et la lecture B aussi (« ne perd plus »). Une part de λ de 10 % avec une
non-infériorité établie, ou une part de 80 % avec `Pcal0` qui perd encore, ne seraient dans aucune des
quatre. Je suivrai votre §5 : je nommerai la lecture que la part désigne, **et je dirai en toutes
lettres** si la condition sur le contraste 1 ne suit pas — comme à l'étape 7, où la combinaison obtenue
n'était dans aucune des quatre lectures. La règle de décision sera écrite dans le script **avant** que
le moindre contraste ne soit calculé, et son code figurera au verrou.

### 4.4 Rien d'autre

Pas de bras supplémentaire, pas de balayage, pas de variante. Je ne vois aucune expérience à ajouter.

---

## 5. Ce que je lancerai, dans l'ordre, sur votre accord

1. `b_deriver_modeles7b.py` — dérivation, diff imprimé, empreintes scellées.
2. `d_reprise7b.py` — contrôle 2.1. **S'il n'est pas à 0,000e+00 partout, j'arrête.**
3. `e_verrous7b.py` — `GRAINES_7B.json`, `CONTRASTES_PREVUS_7B.json` (les 4 contrastes, la marge de
   −1,1375 %, la formule du partage et ses deux propagations, les 4 lectures, la règle de décision),
   `CAPACITE_7B.json`, `PROTOCOLE_7B.json`. Écrits **sous `T1D_V6_ETAPE_7B\verrous`**, chemin absolu
   imprimé, et vérifiés là.
4. `f_campagne7b.py` — 12 entraînements, **≈ 8,45 h**, après vérification au bit des 24 réseaux de 6C.
5. Évaluation sur DEV, puis **plancher de placebo apparié avant toute lecture des contrastes**, puis
   les 4 contrastes, le partage et tau.
6. `VERROU_7B.json`, puis **la sixième ouverture de VALIDATION, une seule fois**.
7. Recalcul indépendant sujet par sujet, intégrité, rapport, décision, jugement.

`test.parquet`, PEDAP, OhioT1DM et T1D-UOM **restent scellés**. Aucune lecture, à aucun moment.
