# QUESTIONS OUVERTES — ÉTAPE 3A

## Décisions à prendre
1. **Licences.** Pouvez-vous fournir le dictionnaire, les notes de version et la licence de chaque étude ? À vérifier en priorité : OhioT1DM, qui est à ma connaissance distribuée sous accord d'utilisation (non vérifié ici).
2. **Test externe.** Approuvez-vous PEDAP et OhioT1DM ?
3. **Patients de PEDAP dans test.parquet (11).** Les compter dans le test externe et non dans le TEST officiel ?
4. **Patients communs TRAIN/TEST (88 éligibles).** Les garder dans TRAIN sans leurs dernières 24 h, ou les retirer de TRAIN ?
5. **Poids de Loop.** Tirage équilibré par étude, plafond par patient, ou les deux ?
6. **Nouveaux patients.** Comment obtenir leurs gains physiologiques : premiers jours du patient, ou valeurs de population ?
7. **HUPA-UCM.** Un seul patient reste éligible. Le retirer ?
8. **Insuline future.** Confirmez-vous que le basal automatique futur ne sera jamais une entrée ?
9. **Études sans glucides** (IOBP2, Flair, DCLP3, DCLP5 : 592 patients). Les écarter, ou les réserver à un pré-entraînement sans repas ?

## Inconnu
- Licence et conditions d'usage de chaque étude.
- Version exacte de MetaboNet : le numéro 1.3 n'est pas dans les fichiers.
- Unités officielles : elles sont déduites des valeurs.
- Fuseau, changements d'heure et décalage éventuel des dates (OhioT1DM va jusqu'en 2027).
- Convention du pas de 5 minutes : dose du début ou de la fin de l'intervalle.
- Sens du zéro pour le basal : suspension réelle ou donnée manquante.
- Cause du lissage de Loop sous Dexcom G6.
- Basal d'AZT1D : 23 changements par jour contre 123 dans DCLP3 avec le même algorithme. Il est peut-être agrégé à l'heure.
- Basal de PEDAP : présent sur 54 % des lignes. Le sens des vides n'a pas été examiné, car l'étude est réservée.
- Doublons impliquant TEST, les études réservées ou T1D-UOM : non recherchés, car cela demanderait de lire leurs mesures.
- Causes des deux doublons partiels de Loop.
- Traitement de 14 patients de BrisT1D et 6 de ReplaceBG : non renseigné.
