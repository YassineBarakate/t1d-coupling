# Décision — Étape 3B

## Verdict

**NO_GO pour la structure physiologique telle que testée.** À encodeur identique, origines identiques, perte identique et budget identique, aucune brique de la structure n'améliore la prévision à 60/90/120 min chez des patients jamais vus. Aucune ne la dégrade non plus.

| Brique | Contraste | Gain relatif | IC 95 % | p Holm | Lecture | Décision |
|---|---|---|---|---|---|---|
| Structure complète | P contre D | +0,04 % | −0,10 à +0,22 | — | ÉQUIVALENCE | **NO_GO** |
| Résidu intégral (λ) | P contre P0 | +0,08 % | −0,02 à +0,18 | 0,246 | ÉQUIVALENCE | **NO_GO** |
| Prior physiologique | P0 contre S | −0,12 % | −0,30 à +0,01 | 0,233 | ÉQUIVALENCE | **NO_GO** |
| Capteur analytique | S contre D | +0,08 % | −0,11 à +0,39 | 0,682 | ÉQUIVALENCE | **NO_GO** |
| Modèle tabulaire | T contre D | −0,96 % | −1,32 à −0,39 | 0,018 | INDÉTERMINÉ | **NO_GO** |

L'ÉQUIVALENCE est stricte : l'intervalle tient entièrement entre −1 % et +1 %. Ce n'est pas l'indécision d'un échantillon trop petit, c'est un encadrement serré sur 137 patients et 1 875 660 origines. La question de généralité ne s'applique pas, faute de BÉNÉFICE à confirmer : `JUGEMENT_3B.json` porte `general: false`.

## Ce que le résultat dit, et ne dit pas

**Il dit** qu'un prior physiologique **de population**, un capteur analytique et une contrainte intégrale n'ajoutent rien à un encodeur Crossformer qui voit déjà 60 min de CGM. L'écart entre bras (au plus 0,02 point de MARD) est plus petit que l'écart entre graines d'un même bras (jusqu'à 0,026 point) : la structure est noyée dans le bruit d'entraînement.

**Il ne dit pas** qu'un prior calibré par patient serait sans effet — cela n'a pas été testé — ni que le gradient boosting est inférieur : le bras T a buté sur son plafond de 500 arbres, sa MARD DEV s'améliorant encore à la dernière itération.

Deux faits valent au-delà du contraste. **Le prior seul, sans réseau, atteint 22,50 % de MARD à 60-120 min**, contre 26,62 % pour la persistance et 20,90 % pour les réseaux : la physique porte une information réelle, simplement redondante avec ce que l'encodeur extrait déjà du CGM. Et **aucun modèle ne prévoit utilement l'hypoglycémie** à ces horizons, où la MARD dépasse 65 % pour tous les bras : c'est le vrai mur, et il est le même pour tous.

## Limites

Prior **de population**, non calibré par patient — choix du mandat, et explication plausible de l'absence d'effet. Taux d'apprentissage réglé **sur le seul bras D**, ce qui favorise D ; le mandat l'impose et demande de le dire. **Traitement confondu avec l'étude et le capteur** : aucune conclusion sur le traitement. **CGM de Loop sous G6 apparemment lissé** : prudence à 5 et 10 min. **AZT1D : 3 patients**, descriptif seulement. **Licences non établies** : MetaboNet, Loop et ReplaceBG restent À CONFIRMER. Résultats **rétrospectifs**, sous l'hypothèse que les événements sont connus à leur heure enregistrée.

## Écarts au protocole

1. **Modèle d'assistant passé d'Opus 5.6 à Opus 5**, après les 14 tests et avant le verrou du protocole, sur autorisation explicite. Aucun entraînement retenu n'avait eu lieu. Inscrit dans `PROTOCOLE_3B_LOCK.json`. Après le changement : mandat et code relus en entier, verrous vérifiés par SHA-256, 14 tests rejoués à l'identique.
2. **Le verrou couvre treize des vingt et un fichiers de `code\`.** Les treize sont inchangés. Les huit autres mesurent, rapportent ou contrôlent, sans toucher aux modèles ni aux métriques ; parmi eux, `verrou_protocole.py` a écrit le verrou, qui donc ne se couvre pas lui-même.
3. Aucun autre écart. VALIDATION a été ouverte une seule fois, après figement des empreintes des 19 modèles.

**STOP.** Ni 3C, ni 3D, ni ouverture de `test.parquet` ou des études réservées sans nouveau mandat.
