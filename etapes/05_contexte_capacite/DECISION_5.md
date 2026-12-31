# DÉCISION — ÉTAPE 5

Décidé sur DEV. VALIDATION a été ouverte une seule fois, après gel des empreintes, et n'a servi à aucune
décision. `test.parquet`, PEDAP, OhioT1DM et T1D-UOM restent scellés.

---

## 1. Cellule retenue en phase 1

**24 heures de contexte (288 pas), largeur 64, patch 12, 24 jetons, 110 303 paramètres pour D.**
Verrouillée dans `verrous/PROTOCOLE_5_PHASE2.json` avant la phase 2.

La règle 1.e du mandat **ne départage pas** : ses deux lectures désignent des cellules différentes, et
**23 paires de cellules sur 28 sont NON SÉPARABLES** du bruit entre graines. Le choix repose donc sur trois
motifs déclarés — meilleure moyenne sur DEV (20,354), étendue entre graines de 0,198 point contre 0,570 pour
1 semaine / 24, et trois graines confirmées — **et non sur une supériorité démontrée**. Il a été arrêté par
l'utilisateur après que les deux lectures lui ont été soumises.

Réserve maintenue : la cellule **1 semaine / largeur 64** est dix fois plus stable (étendue 0,019) pour
0,022 point de MARD de plus. Le motif de stabilité, pris seul, désignerait celle-là.

## 2. Le prior calibré par sujet, au meilleur régime

**PERTE.** Pcal contre D à 24 h / 64, MARD 60/90/120 sur DEV complet, bootstrap apparié par sujet,
5 000 tirages : gain relatif **−2,304 %**, IC 95 % **[−3,266 ; −1,441]**, p = 0,0002, 22,1 % des sujets
améliorés. Plancher de bruit entre graines 1,098, soit sous la moitié de l'effet (1,152) : le contraste est
**mesurable**, mais **avec 4,7 % de marge seulement**. Un autre jeu de graines pourrait le faire basculer
vers NON MESURABLE.

**Le gain du prior change de signe avec l'horizon** : +10,49 % à 5 minutes, +5,69 % à 10 minutes, avant de
basculer à partir de 30 minutes. **Ce gain court n'est pas mesurable.** La part de sujets améliorés — 98,7 %
à 5 minutes — ne le sauve pas : les contrastes placebo en atteignent 97 à 100 % aux mêmes horizons, et le
contraste réel ne les dépasse à aucun horizon (`COMPLEMENTS_5.md`, section 5).
`COMPLEMENTS_5.md`, section 4, corrige sur ce point la première version de cette décision, qui le lisait
BÉNÉFICE : recalculé à l'horizon même, le plancher de bruit vaut 9,39 à 5 minutes et 4,65 à 10 minutes,
contre des moitiés d'effet de 5,24 et 2,85. Ce qui subsiste est la constance du **signe**, sur les deux
partitions, les deux régimes et les six graines — une direction reproductible, pas une amplitude mesurée,
et elle doit figurer comme telle dans toute suite donnée à ce travail.

**Le témoin de placebo correct ne change pas ce verdict.** Comparer deux moyennes de trois graines, au lieu
de deux graines isolées, abaisse le plancher de 1,098 à **0,770** et porte la marge du contraste principal
de 4,7 % à **33,1 %**. La lecture PERTE tenait donc au fond, non au choix du témoin (`COMPLEMENTS_5.md`,
section 1).

## 3. Le gain de contexte et de capacité

**NON MESURABLE**, et c'est la première question du mandat. L'effet brut est de **+2,676 %**, IC
[1,981 ; 3,688], mais le plancher de bruit de la configuration de 3C atteint **4,086 %** : la graine 397 y
donne 21,40 contre 20,56 pour la graine 659. Sous le critère de placebo que vous avez fixé, aucun gain de
contexte ou de capacité n'est séparable du bruit. Six graines n'y suffisent pas.

**Le témoin apparié ne sauve pas ce contraste non plus** : il abaisse le plancher de 4,086 à **1,945**,
contre une moitié d'effet de 1,338. Il rapproche sans franchir (`COMPLEMENTS_5.md`, section 1).

Ce n'est pas le régime long qui est instable, c'est la référence à laquelle on le compare.

## 4. Ce qui est établi sans réserve

Contre la **persistance**, tous les bras gagnent largement et loin du bruit : D à 24 h / 64 gagne
**21,35 %** sur 60/90/120, IC [20,30 ; 22,26], 98,7 % des sujets améliorés. C'est la seule comparaison que
le mandat tient pour rigoureuse, avec celles entre nos propres bras, et elle est franche.

## 5. Ce qui n'est pas décidé ici

- Aucune conclusion sur la qualité de prévision clinique.
- Aucune comparaison de supériorité ou d'infériorité avec un travail publié. Les chiffres de Karagoz, Breton
  et El Fathi figurent au rapport **à titre de contexte seulement**, avec cinq réserves explicites.
- L'étude optionnelle sur DCLP3 est **impossible dans les règles données** : DCLP3 n'est pas dans nos
  partitions, qui ne contiennent que Loop, ReplaceBG et AZT1D. L'y inclure exigerait de rouvrir la sélection
  de 3A, que le mandat interdit de modifier.
- VALIDATION n'est plus une confirmation indépendante : elle a été ouverte en 3B, en 3C et maintenant ici.
  Une confirmation propre exigera `test.parquet`, qui reste scellé.

## 6. Pour la suite

Deux points de 4B restent à faire et attendaient ce résultat : les **démonstrations LaTeX** (point 1) et le
**plan d'article** (point 5).

Trois faits de cette étape pèsent sur ce plan. D'abord, le prior ne peut pas y être présenté comme un apport
aux horizons longs : il les dégrade, sur DEV comme sur VALIDATION. Ensuite, le gain de contexte ne peut pas
être présenté comme établi : il ne passe pas le critère de séparabilité, même sous le témoin apparié. Enfin,
le renversement du prior selon l'horizon ne peut être présenté que comme une **direction reproductible** :
ni son amplitude (`COMPLEMENTS_5.md`, section 2) ni la part de sujets qu'il touche (section 5) ne sont
séparables du bruit entre graines aux horizons courts. La section 2 chiffre ce qu'il faudrait de graines
pour y parvenir ; rien d'autre dans les données présentes ne peut y suppléer.

Ce que l'étape 5 établit sans réserve : la dégradation par le prior aux horizons longs, et l'écart franc à
la persistance. Le complément 3 y ajoute un lien quantifié avec 4A : le gain du prior suit la part de
sensibilité de `tauC` (+0,91) et l'inverse de celle de `kappa_I` (−0,83), c'est-à-dire le paramètre le mieux
déterminé et le plus mal déterminé.

---

**STOP.** Rien n'est ouvert au-delà de ce que le mandat autorise.
