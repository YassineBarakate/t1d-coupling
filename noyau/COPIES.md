# Mise en forme de publication

Ce depot n est pas une copie bit a bit des dossiers de travail. Trois transformations
ont ete appliquees, et elles sont la raison pour laquelle **les empreintes des verrous
ne correspondent plus aux fichiers publies**. Les empreintes d origine sont conservees
dans `verrous/EMPREINTES_ORIGINE.json` et dans le tableau ci-dessous.

## 1. Factorisation

Cinq fichiers etaient presents en plusieurs exemplaires strictement identiques. Ils sont
publies une seule fois, dans `noyau/`, et retires des dossiers d etape. Ajoutez `noyau/`
au `PYTHONPATH` : les imports `import v3_core`, `import v5_final`, `import pied`,
`import acces` et `import acces5` les retrouvent sans modification.

`physics_g3.py` n est PAS factorise : il n est jamais importe comme module, et les
etapes 4A et 4B en lisent le texte depuis `code/copies/`. Voir `PORTEE_EXECUTION.md`.

| fichier | exemplaires d origine | sha256 d origine |
|---|---|---|
| `noyau/v3_core.py` | 11 | `e11f686f0221...` |
| `noyau/v5_final.py` | 10 | `966b9a4411db...` |
| `noyau/pied.py` | 7 | `3d7d527ea837...` |
| `noyau/acces.py` | 3 (03C, 06, 06B) | `750820b25014...` |
| `noyau/acces5.py` | 3 (05, 06C, 06D) | `e7bb7ca23b57...` |

Les variantes de `acces.py` propres a 03A et 03B, et celle de `commun.py` propre a 03B,
different du fichier factorise : elles restent dans leur etape, sous leur nom.

Restent en double, parce que le gain serait nul et le risque de confusion reel :
`b_calibration.py`, `b_mesures.py`, `c_plausibilite.py`, `commun5.py`, `commun6.py`,
`commun6c.py`, `modeles3c.py`, `modeles5.py`, `stat6c.py`, `h_persistance.py`,
`i_evaluer.py`, `k_placebo.py`, `m_contrastes.py`, `o_placebo_apparie.py`,
`p_profil_horizon.py`, `q_lien_4a.py`, `z_recalcul.py`, `z_predictions.py`.

## 2. Chemins

Les chemins absolus de la machine d origine ont ete remplaces par quatre variables
d environnement (voir `CHEMINS.md`). Dans les fichiers de sortie, le prefixe a ete
retire pour laisser un chemin relatif.

## 3. Encodage

Les fichiers portant une marque d ordre d octets UTF-8 ont ete normalises en UTF-8 sans
BOM, et les fins de ligne en LF.

## 4. Pseudonymisation de la cohorte de faisabilite

Les quatre sujets des etapes 1 et 2 viennent de T1D-UOM, etude sous accord
d'utilisation et exclue du perimetre. Des metriques par sujet issues d'un jeu
restreint en sont un derive : leurs identifiants de source ne sont pas publies.
Ils sont remplaces par `PAT1` a `PAT4`, dans une correspondance ordonnee et stable
**qui ne figure nulle part dans ce depot** — la publier annulerait la
pseudonymisation.

La substitution porte sur 235 fichiers, 12823 occurrences, et 182 noms de dossiers du
type `B0_PAT1_P1_s149`.

### Pourquoi `PAT` et non `P` ni `S`

`P1` et `P2` designent deja les deux plis de validation croisee de l'etape 1-2 :
10 326 occurrences, 170 dossiers. Un sujet `P1` sur un pli `P1` aurait rendu les
noms de runs et les tables par pli illisibles.

`S1` et `S2` sont les deux depots d'insuline sous-cutanes du modele a huit etats.
Ils apparaissent dans `noyau/v3_core.py`, dans les rapports et dans l'article :
un sujet `S1` et un etat `S1` dans le meme depot seraient indiscernables a la
lecture.

`PAT` ne collisionne avec rien et dit ce qu'il designe.

### Valeurs numeriques preservees

Vingt-sept nombres du depot contiennent la sequence d'un identifiant apres leur
separateur decimal — `58.2301`, `-0.2308`, `22.2307`. Le motif de substitution
les exclut, et trois d'entre eux servent de temoins au controle de verification.

## 5. Autres corrections avant publication

- `verrous/DECOUPAGE_PUBLIC.json` : la liste des 88 sujets de TRAIN communs avec
  `test.parquet` a ete retiree ; seul l'effectif par etude est conserve. Publier
  ces identifiants aurait revele une partie de la composition du jeu scelle.
- `LICENSE`, `LICENSE-DONNEES`, `CITATION.cff` : titulaire renseigne.
- `README.md` : mention de la pseudonymisation dans la section « Les donnees ».

Les `.sha256` des dossiers `verrous/` decrivent les fichiers **d'origine** et
n'ont pas ete touches : ils restent la reference du preenregistrement.

## Fichiers transformes

| fichier | chemins remplaces | BOM retire | sha256 d origine |
|---|---|---|---|
| `etapes/01_02_faisabilite/ETAPE_0.md` | 3 | non | `a78b71f4c9e2c5ed...` |
| `etapes/01_02_faisabilite/code/analyse_etape1.py` | 0 | oui | `80a8945bf3fb7144...` |
| `etapes/01_02_faisabilite/code/donnees.py` | 2 | oui | `be5a88b66c321b0e...` |
| `etapes/01_02_faisabilite/code/etape1.py` | 0 | oui | `784c0ead267fb8ae...` |
| `etapes/01_02_faisabilite/code/explo_o1.py` | 0 | oui | `7ed3610dc2c7b0ff...` |
| `etapes/01_02_faisabilite/code/tests_etape1.py` | 0 | oui | `5a646952f202f5a3...` |
| `etapes/01_02_faisabilite/code/variables.py` | 0 | oui | `5a5be015ee9560ff...` |
| `etapes/01_02_faisabilite/code2/bras.py` | 1 | non | `667d7df11a8fbab8...` |
| `etapes/01_02_faisabilite/code2/essai_blanc.py` | 0 | oui | `94cdac908cd97565...` |
| `etapes/01_02_faisabilite/code2/etape2.py` | 0 | oui | `2ed6ced96354b1cb...` |
| `etapes/01_02_faisabilite/code2/mesure.py` | 0 | oui | `d19890eedf72a870...` |
| `etapes/01_02_faisabilite/code2/pplus_full.py` | 0 | oui | `477b07fad462f4a5...` |
| `etapes/01_02_faisabilite/code2/sources/v3/t1d_framework.py` | 1 | non | `cb7f869f3b530d9b...` |
| `etapes/01_02_faisabilite/etape2/ecarte_avant_complements/bras.py` | 1 | non | `e49eef95f94aa851...` |
| `etapes/01_02_faisabilite/scripts/e0_controles.py` | 1 | oui | `59efd2c93d7c87f3...` |
| `etapes/01_02_faisabilite/scripts/e0_environnement.py` | 1 | oui | `a7a28f7808e4fe80...` |
| `etapes/01_02_faisabilite/scripts/e0_pplus.py` | 1 | oui | `1bd97a175de1f1ad...` |
| `etapes/01_02_faisabilite/scripts/e0_structure.py` | 1 | oui | `86c460b01dd042cd...` |
| `etapes/01_02_faisabilite/scripts/e1_alignement.py` | 2 | oui | `ddec1b6e80acc0ae...` |
| `etapes/01_02_faisabilite/scripts/e1_basal.py` | 1 | oui | `aaf5524cfb815a6f...` |
| `etapes/01_02_faisabilite/scripts/e1_fc.py` | 1 | oui | `31c0d9694095e77e...` |
| `etapes/01_02_faisabilite/scripts/e1_structure_brut.py` | 1 | oui | `10d1ba8ba94ed942...` |
| `etapes/01_02_faisabilite/scripts/e2_doc_insuline.py` | 1 | oui | `1b6e79e141e60a53...` |
| `etapes/01_02_faisabilite/scripts/e2_insuline.py` | 1 | oui | `adb2837cca828430...` |
| `etapes/01_02_faisabilite/scripts/e2_livrables.py` | 1 | oui | `023e2eefc1edfd26...` |
| `etapes/01_02_faisabilite/scripts/e2_patch.py` | 1 | oui | `a52202af8c54700d...` |
| `etapes/01_02_faisabilite/scripts/e2_verif.py` | 1 | oui | `0c59e3ee66db8992...` |
| `etapes/03A_audit/AUDIT_METABONET.md` | 1 | oui | `641e3e60ef854090...` |
| `etapes/03A_audit/COMPATIBILITE_MODELE.csv` | 0 | oui | `b59a97da22b3f028...` |
| `etapes/03A_audit/ELIGIBILITE.csv` | 0 | oui | `5e2370e752dcf6b4...` |
| `etapes/03A_audit/ETUDES.csv` | 0 | oui | `a2cfbce004e042ad...` |
| `etapes/03A_audit/QUESTIONS.md` | 0 | oui | `91b22358f024a0ab...` |
| `etapes/03A_audit/code/a1_schema.py` | 0 | oui | `3661d4dd3128901a...` |
| `etapes/03A_audit/code/acces.py` | 2 | oui | `48133501c7e92d03...` |
| `etapes/03A_audit/code/b1_effectifs.py` | 0 | oui | `f65eba95f0d1130b...` |
| `etapes/03A_audit/code/b2_decoupage_meta.py` | 0 | oui | `7b9dfa837ab31304...` |
| `etapes/03A_audit/code/d0_unites.py` | 0 | oui | `ce612e8402ea90d7...` |
| `etapes/03A_audit/code/d1_qualite.py` | 0 | oui | `518876e4620e67df...` |
| `etapes/03A_audit/code/d2_resume.py` | 0 | oui | `c8179e39867fcb71...` |
| `etapes/03A_audit/code/d3_complements.py` | 0 | oui | `021193204b72ad0e...` |
| `etapes/03A_audit/code/f1_eligibilite.py` | 1 | oui | `6abdca309e4fe5fc...` |
| `etapes/03A_audit/code/g1_persistance.py` | 0 | oui | `e0db3d2f89a4f56e...` |
| `etapes/03A_audit/code/h1_livrables.py` | 1 | oui | `113cb7d50dc3b01f...` |
| `etapes/03A_audit/code/i1_verification.py` | 1 | oui | `691a3d3a03c36b49...` |
| `etapes/03A_audit/code/test_pied.py` | 0 | oui | `1fbaf9d2340ac261...` |
| `etapes/03A_audit/sorties/ETUDES_RESERVEES_AVANT_AUDIT.json` | 0 | oui | `258aaff21b937122...` |
| `etapes/03A_audit/sorties/d2_resume.txt` | 0 | oui | `9f54b25a41b4cae3...` |
| `etapes/03A_audit/sorties/d3_resume.txt` | 0 | oui | `4edca4d9a5ffa5f9...` |
| `etapes/03A_audit/sorties/f1_resume.txt` | 0 | oui | `0e07b39e7717c6b8...` |
| `etapes/03A_audit/sorties/g1_resume.txt` | 0 | oui | `4b3946207aa66baa...` |
| `etapes/03A_audit/sorties/h1_resume.txt` | 0 | oui | `fbe86687f0dffeab...` |
| `etapes/03A_audit/sorties/i1_verification.txt` | 0 | oui | `7e4a4730bb16b5f2...` |
| `etapes/03B_decoupage/CITATIONS.md` | 0 | oui | `607856586751b403...` |
| `etapes/03B_decoupage/CONTRASTES_3B.csv` | 0 | oui | `b86cbd8b119319e1...` |
| `etapes/03B_decoupage/PARAMETRES_POPULATION.csv` | 0 | oui | `cf22923fa1ed219b...` |
| `etapes/03B_decoupage/RESULTATS_3B.csv` | 0 | oui | `ff3c79287a6f3e83...` |
| `etapes/03B_decoupage/code/a_decoupage.py` | 0 | oui | `14cce294dfcca017...` |
| `etapes/03B_decoupage/code/acces.py` | 3 | oui | `0ea35d61dbdf581c...` |
| `etapes/03B_decoupage/code/b_origines.py` | 0 | oui | `a0259a231aa6fa46...` |
| `etapes/03B_decoupage/code/bras_t.py` | 0 | oui | `0f6bc487aee15ffe...` |
| `etapes/03B_decoupage/code/c_population.py` | 0 | oui | `39a010a440d3a80a...` |
| `etapes/03B_decoupage/code/commun.py` | 2 | oui | `0b449ebdee7f36fd...` |
| `etapes/03B_decoupage/code/duree3b.py` | 0 | oui | `2662606b538a408a...` |
| `etapes/03B_decoupage/code/evaluer.py` | 0 | oui | `3e432c5cef091fd2...` |
| `etapes/03B_decoupage/code/livrables.py` | 0 | oui | `2e987d43e93ef795...` |
| `etapes/03B_decoupage/code/modeles3b.py` | 0 | oui | `750c32094d8e394d...` |
| `etapes/03B_decoupage/code/pilote.py` | 0 | oui | `8770d641df37dc8c...` |
| `etapes/03B_decoupage/code/tests3b.py` | 0 | oui | `eda322097f4a29b7...` |
| `etapes/03B_decoupage/code/verif_livrables.py` | 1 | non | `05f4fb1c0cbcd3de...` |
| `etapes/03B_decoupage/code/verrou_protocole.py` | 0 | oui | `7a53afeb902f2ca4...` |
| `etapes/03B_decoupage/sorties/TABLEAUX.md` | 0 | oui | `79db597af80a052e...` |
| `etapes/03C_calibration/CONTRASTES_3C.csv` | 0 | oui | `58064e13ed8af1a6...` |
| `etapes/03C_calibration/PLAUSIBILITE_PRIOR.csv` | 0 | oui | `fade9852bda99e53...` |
| `etapes/03C_calibration/RESULTATS_3C.csv` | 0 | oui | `38f0777d2182bc07...` |
| `etapes/03C_calibration/code/acces.py` | 4 | non | `750820b250142980...` |
| `etapes/03C_calibration/code/commun.py` | 3 | non | `5739fcc9188f4c6b...` |
| `etapes/03C_calibration/code/verif_livrables3c.py` | 1 | non | `f82c7a03033468bc...` |
| `etapes/03C_calibration/sorties/CALIBRATION_DEV.csv` | 0 | oui | `806bc703bdc3ee0d...` |
| `etapes/03C_calibration/sorties/CALIBRATION_TRAIN.csv` | 0 | oui | `9619e6527507e5d7...` |
| `etapes/03C_calibration/sorties/CALIBRATION_VALIDATION.csv` | 0 | oui | `625e03d379533fa4...` |
| `etapes/03C_calibration/sorties/PLAUSIBILITE_DEV.csv` | 0 | oui | `130779812f46898c...` |
| `etapes/03C_calibration/sorties/PLAUSIBILITE_TRAIN.csv` | 0 | oui | `ba060f01b726dc27...` |
| `etapes/03C_calibration/sorties/PLAUSIBILITE_VALIDATION.csv` | 0 | oui | `cc18a3173122d664...` |
| `etapes/03C_calibration/sorties/TABLEAUX.md` | 0 | oui | `14b402a96b65b782...` |
| `etapes/04A_analyse_numerique/code/commun4a.py` | 3 | non | `1f84834acda574e3...` |
| `etapes/04A_analyse_numerique/code/z_integrite.py` | 2 | non | `8f4a467fdfc95072...` |
| `etapes/04B_complements/code/commun4b.py` | 3 | non | `880f932a29efc5c7...` |
| `etapes/05_contexte_capacite/CONTRASTES_5.csv` | 0 | oui | `dd360ce952985fb8...` |
| `etapes/05_contexte_capacite/CONTRASTES_APPARIE_5.csv` | 0 | oui | `09de2d574abb0b35...` |
| `etapes/05_contexte_capacite/DENSITE_ORIGINES.csv` | 0 | oui | `b4ccf7fa179225a9...` |
| `etapes/05_contexte_capacite/GRILLE_CAPACITE.csv` | 0 | oui | `d3322b894ec544c4...` |
| `etapes/05_contexte_capacite/LIEN_4A_HORIZON_5.csv` | 0 | oui | `c29d5023b9184232...` |
| `etapes/05_contexte_capacite/PLACEBO_APPARIE_5.csv` | 0 | oui | `76c36f1432957995...` |
| `etapes/05_contexte_capacite/PLACEBO_GRAINES_5.csv` | 0 | oui | `6a9f1ffa906c4094...` |
| `etapes/05_contexte_capacite/PLACEBO_SUJETS_5.csv` | 0 | oui | `1581f20f6f041dba...` |
| `etapes/05_contexte_capacite/PROFIL_HORIZON_5.csv` | 0 | oui | `2c09fe542853a2e6...` |
| `etapes/05_contexte_capacite/RESULTATS_5.csv` | 0 | oui | `dd7b465d091c9712...` |
| `etapes/05_contexte_capacite/VALIDATION_5.csv` | 0 | oui | `5b2de2c5182d827b...` |
| `etapes/05_contexte_capacite/code/acces5.py` | 4 | non | `e7bb7ca23b57fe7d...` |
| `etapes/05_contexte_capacite/code/commun5.py` | 4 | non | `95793dfa930cbdcb...` |
| `etapes/05_contexte_capacite/code/q_lien_4a.py` | 1 | non | `208b609f0d5b1483...` |
| `etapes/05_contexte_capacite/sorties/DEV_COMPLET.csv` | 0 | oui | `50ab1e7b739ac71e...` |
| `etapes/05_contexte_capacite/sorties/RECALCUL_D_DEV.csv` | 0 | oui | `3da50d63820029ae...` |
| `etapes/05_contexte_capacite/sorties/RECALCUL_D_VALIDATION.csv` | 0 | oui | `9481c8799f4b3592...` |
| `etapes/05_contexte_capacite/sorties/RECALCUL_Pcal_DEV.csv` | 0 | oui | `4b28d21eb024ebe0...` |
| `etapes/05_contexte_capacite/sorties/RECALCUL_Pcal_VALIDATION.csv` | 0 | oui | `2a98cbd5f0a4ce40...` |
| `etapes/05_contexte_capacite/sorties/RECALCUL_persistance_DEV.csv` | 0 | oui | `4519534a2c1361c5...` |
| `etapes/05_contexte_capacite/sorties/RECALCUL_persistance_VALIDATION.csv` | 0 | oui | `c89e1429c03ba0b0...` |
| `etapes/05_contexte_capacite/sorties/SEPARABILITE.csv` | 0 | oui | `68b792312baf49e7...` |
| `etapes/06B_sg_fixe/PLAUSIBILITE_SG_FIXE_6B.csv` | 0 | oui | `9b49d98e662ae120...` |
| `etapes/06B_sg_fixe/code/acces.py` | 4 | non | `750820b250142980...` |
| `etapes/06B_sg_fixe/code/commun.py` | 3 | non | `5739fcc9188f4c6b...` |
| `etapes/06B_sg_fixe/code/commun6.py` | 5 | non | `baed0ec543768933...` |
| `etapes/06B_sg_fixe/code/commun6b.py` | 1 | non | `e13d634a75112a95...` |
| `etapes/06B_sg_fixe/code/f_recalcul.py` | 0 | oui | `c57e43f4a9b81280...` |
| `etapes/06B_sg_fixe/code/f_recalcul6b.py` | 0 | oui | `7ac287f198976605...` |
| `etapes/06B_sg_fixe/code/h_chiffres6b.py` | 1 | non | `e663a198c052f9b7...` |
| `etapes/06B_sg_fixe/sorties/RECALCUL_sans_contrainte.csv` | 0 | oui | `5bc6cd04bcfd7e85...` |
| `etapes/06B_sg_fixe/sorties/RECALCUL_sg_fixe_r1.csv` | 0 | oui | `22b41ad0c531da71...` |
| `etapes/06B_sg_fixe/sorties/RECALCUL_sg_fixe_r10.csv` | 0 | oui | `9a90ee6608c9203b...` |
| `etapes/06B_sg_fixe/sorties/RECALCUL_sg_fixe_r100.csv` | 0 | oui | `446861f6037db904...` |
| `etapes/06B_sg_fixe/sorties/RECALCUL_sg_fixe_r100_DEV.csv` | 0 | oui | `f51d439805c5f904...` |
| `etapes/06B_sg_fixe/sorties/RECALCUL_sg_fixe_r100_VALIDATION.csv` | 0 | oui | `1f6ece944a6f27d4...` |
| `etapes/06B_sg_fixe/verrous/CODE_HORS_VERROU_6B.json` | 7 | non | `437bd3910a763393...` |
| `etapes/06C_phase2_pord/CONTRASTES_6C.csv` | 0 | oui | `be8b091643d2b960...` |
| `etapes/06C_phase2_pord/LIEN_INSULINE_6C.csv` | 0 | oui | `6c8d994524af302f...` |
| `etapes/06C_phase2_pord/PLACEBO_APPARIE_6C.csv` | 0 | oui | `6fac94f8bf8436fe...` |
| `etapes/06C_phase2_pord/PROFIL_HORIZON_6C.csv` | 0 | oui | `56c84afea964fed0...` |
| `etapes/06C_phase2_pord/RESULTATS_6C.csv` | 0 | oui | `723d552cec9d60d3...` |
| `etapes/06C_phase2_pord/VALIDATION_6C.csv` | 0 | oui | `01bce2a5487b211f...` |
| `etapes/06C_phase2_pord/code/acces5.py` | 4 | non | `e7bb7ca23b57fe7d...` |
| `etapes/06C_phase2_pord/code/commun5.py` | 4 | non | `95793dfa930cbdcb...` |
| `etapes/06C_phase2_pord/code/commun6c.py` | 6 | non | `b8aad231f5c7e2df...` |
| `etapes/06C_phase2_pord/code/q_lien_4a.py` | 1 | non | `208b609f0d5b1483...` |
| `etapes/06C_phase2_pord/code/x_lien_insuline6c.py` | 1 | non | `e2d66c25648d2abb...` |
| `etapes/06C_phase2_pord/code/zz_integrite6c.py` | 1 | non | `381863803c1330e8...` |
| `etapes/06C_phase2_pord/sorties/CONTROLE_PORD.json` | 1 | non | `d6593b089d97d20d...` |
| `etapes/06C_phase2_pord/sorties/DERIVATION_MODELES.json` | 2 | non | `7a522665d4188300...` |
| `etapes/06C_phase2_pord/sorties/DEV_COMPLET_6C.csv` | 0 | oui | `e1ebb23b0430cd99...` |
| `etapes/06C_phase2_pord/sorties/PLACEBO_APPARIE_6C_avant_correction_paires.csv` | 0 | oui | `7db5c98ffd6b9bb9...` |
| `etapes/06C_phase2_pord/sorties/RECALCUL_6C_DEV.csv` | 0 | oui | `596a73f07bac9be8...` |
| `etapes/06C_phase2_pord/sorties/RECALCUL_6C_VALIDATION.csv` | 0 | oui | `62ee8bdd52d21f3b...` |
| `etapes/06C_phase2_pord/sorties/REPRISE_ETAPE_5.json` | 2 | non | `202c66294c3d79c5...` |
| `etapes/06C_phase2_pord/sorties/VALIDATION_COMPLET_6C.csv` | 0 | oui | `0dc22c471f13e9fd...` |
| `etapes/06C_phase2_pord/sorties/gel_DEV/CONTRASTES_6C.csv` | 0 | oui | `ab47f39cf7bc7b0c...` |
| `etapes/06C_phase2_pord/sorties/gel_DEV/PLACEBO_APPARIE_6C.csv` | 0 | oui | `f985d3f15f262131...` |
| `etapes/06C_phase2_pord/sorties/gel_DEV/PROFIL_HORIZON_6C.csv` | 0 | oui | `377e119842c666e4...` |
| `etapes/06C_phase2_pord/sorties/gel_DEV/RESULTATS_6C.csv` | 0 | oui | `723d552cec9d60d3...` |
| `etapes/06C_phase2_pord/verrous/PROTOCOLE_6C.json` | 3 | non | `332b1bae0ae58f25...` |
| `etapes/06D_diagnostic/AMPLITUDE_PRIOR_6D.csv` | 0 | oui | `d59f6493243e586b...` |
| `etapes/06D_diagnostic/BASAL_SUJETS_6D.csv` | 0 | oui | `3c811a8f77e8abc4...` |
| `etapes/06D_diagnostic/ORIGINES_6D.csv` | 0 | oui | `8c8e9772b736c3db...` |
| `etapes/06D_diagnostic/QUALITE_JOURNAUX_6D.csv` | 0 | oui | `0f769a861ffd1272...` |
| `etapes/06D_diagnostic/SATURATION_6D.csv` | 0 | oui | `33175e2fe69a904f...` |
| `etapes/06D_diagnostic/STRATES_REPAS_6D.csv` | 0 | oui | `69e8ca09ff35ef56...` |
| `etapes/06D_diagnostic/code/acces5.py` | 4 | non | `e7bb7ca23b57fe7d...` |
| `etapes/06D_diagnostic/code/commun5.py` | 4 | non | `95793dfa930cbdcb...` |
| `etapes/06D_diagnostic/code/commun6c.py` | 6 | non | `b8aad231f5c7e2df...` |
| `etapes/06D_diagnostic/code/commun6d.py` | 1 | non | `a8adf46ca4b6b5fa...` |
| `etapes/06D_diagnostic/code/zx_chiffres6d.py` | 0 | oui | `f33e4a9add6913a8...` |
| `etapes/06D_diagnostic/sorties/RECALCUL_6D_DEV.csv` | 0 | oui | `5bf0c14fd68f2eb9...` |
| `etapes/06D_diagnostic/sorties/RECALCUL_6D_VALIDATION.csv` | 0 | oui | `ad3620d85a40dbb7...` |
| `etapes/06E_amplitude/ALPHA_ETOILE_6E.csv` | 0 | oui | `bae8fd8422e0902f...` |
| `etapes/06E_amplitude/APPARIE_ALPHA_6E.csv` | 0 | oui | `774bb4c028f5fd3d...` |
| `etapes/06E_amplitude/BALAYAGE_AMPLITUDE_6E.csv` | 0 | oui | `9922ffa2a5a50a48...` |
| `etapes/06E_amplitude/INSULINE_STRATES_6E.csv` | 0 | oui | `d3b2531ae527bdf5...` |
| `etapes/06E_amplitude/LISIBILITE_CELLULES_6E.csv` | 0 | oui | `472ad131abe457a3...` |
| `etapes/06E_amplitude/PREMISSE_INSULINE_6E.csv` | 0 | oui | `07649d5356d8de04...` |
| `etapes/06E_amplitude/code/commun6e.py` | 1 | non | `40a2472b57386444...` |
| `etapes/06E_amplitude/code/e_insuline6e.py` | 0 | oui | `26da63ba3b875861...` |
| `etapes/06E_amplitude/code/f_apparie6e.py` | 0 | oui | `1d49277613b4bd71...` |
| `etapes/06E_amplitude/code/zz_integrite6e.py` | 1 | non | `1124b8dba8856200...` |
| `etapes/06E_amplitude/sorties/INSULINE_STRATES_6E_3graines.csv` | 0 | oui | `750053c048761ff8...` |
| `etapes/06_contrainte_ordre/PLAUSIBILITE_ORDRE_6.csv` | 0 | oui | `5c3203eac1c2f63f...` |
| `etapes/06_contrainte_ordre/code/acces.py` | 4 | non | `750820b250142980...` |
| `etapes/06_contrainte_ordre/code/commun.py` | 3 | non | `5739fcc9188f4c6b...` |
| `etapes/06_contrainte_ordre/code/commun6.py` | 5 | non | `baed0ec543768933...` |
| `etapes/06_contrainte_ordre/code/f_recalcul.py` | 0 | oui | `c57e43f4a9b81280...` |
| `etapes/06_contrainte_ordre/sorties/DIAGNOSTIC_SG.csv` | 0 | oui | `2c0e9e98e10f11cd...` |
| `etapes/06_contrainte_ordre/sorties/RECALCUL_avec_contrainte_r1.csv` | 0 | oui | `d6c50510cb44953f...` |
| `etapes/06_contrainte_ordre/sorties/RECALCUL_avec_contrainte_r10.csv` | 0 | oui | `dfc70995a551d8b7...` |
| `etapes/06_contrainte_ordre/sorties/RECALCUL_avec_contrainte_r100.csv` | 0 | oui | `4831ca91b51634f6...` |
| `etapes/06_contrainte_ordre/sorties/RECALCUL_sans_contrainte.csv` | 0 | oui | `5bc6cd04bcfd7e85...` |
| `etapes/07B_pcal0/CONTRASTES_7B.csv` | 0 | oui | `7ee50b95ccb9e906...` |
| `etapes/07B_pcal0/PROFIL_HORIZON_7B.csv` | 0 | oui | `bc8b544acf089e10...` |
| `etapes/07B_pcal0/PROPOSITION_7B.md` | 1 | non | `6e0d68a58c5e41d0...` |
| `etapes/07B_pcal0/RESULTATS_7B.csv` | 0 | oui | `f04b6969ccbd7af4...` |
| `etapes/07B_pcal0/TAU_7B.csv` | 0 | oui | `07f9527d1222d4b6...` |
| `etapes/07B_pcal0/VALIDATION_7B.csv` | 0 | oui | `7c1c07f4aebf62c7...` |
| `etapes/07B_pcal0/code/a_controle7b.py` | 1 | non | `374f634a25d60909...` |
| `etapes/07B_pcal0/code/commun7b.py` | 7 | non | `f53dda6c1f12fa90...` |
| `etapes/07B_pcal0/code/zx_chiffres7b.py` | 0 | oui | `765665afd0294144...` |
| `etapes/07B_pcal0/code/zz_integrite7b.py` | 1 | non | `b151b70fb6968ba2...` |
| `etapes/07B_pcal0/sorties/CONTRASTES_7B_AU_GEL.csv` | 0 | oui | `6dd1378d6c22d686...` |
| `etapes/07B_pcal0/sorties/DERIVATION_MODELES_7B.json` | 3 | non | `93e1c62959034a30...` |
| `etapes/07B_pcal0/sorties/DEV_COMPLET_7B.csv` | 0 | oui | `a1533a0a667d9748...` |
| `etapes/07B_pcal0/sorties/INTEGRITE_7B.json` | 2 | non | `7f388f95ace0f12b...` |
| `etapes/07B_pcal0/sorties/PROFIL_HORIZON_7B_AU_GEL.csv` | 0 | oui | `e5f2db21c60602e1...` |
| `etapes/07B_pcal0/sorties/TAU_7B_AU_GEL.csv` | 0 | oui | `c02509ec429e3399...` |
| `etapes/07B_pcal0/sorties/TAU_CONTROLE_7B.csv` | 0 | oui | `36e7c8f06c2dbf70...` |
| `etapes/07B_pcal0/sorties/VALIDATION_COMPLET_7B.csv` | 0 | oui | `0a0bef385bf7ea42...` |
| `etapes/07B_pcal0/verrous/PROTOCOLE_7B.json` | 3 | non | `bf78428efc1454fc...` |
| `etapes/07_couplage_informatif/CONTRASTES_7.csv` | 0 | oui | `e797f757c2b14cda...` |
| `etapes/07_couplage_informatif/PROFIL_HORIZON_7.csv` | 0 | oui | `13396b1f7c4b886b...` |
| `etapes/07_couplage_informatif/RESULTATS_7.csv` | 0 | oui | `7ec7281607fea6b6...` |
| `etapes/07_couplage_informatif/VALIDATION_7.csv` | 0 | oui | `581e80b1295d249c...` |
| `etapes/07_couplage_informatif/code/a_controle7.py` | 5 | non | `24368baef6cb0fce...` |
| `etapes/07_couplage_informatif/code/commun7.py` | 3 | non | `374b043d667fd2b7...` |
| `etapes/07_couplage_informatif/code/zz_integrite7.py` | 1 | non | `f2bf8c93a3ab08f2...` |
| `etapes/07_couplage_informatif/sorties/CONTRASTES_7_AU_GEL.csv` | 0 | oui | `707eb64a16b49a44...` |
| `etapes/07_couplage_informatif/sorties/DERIVATION_MODELES_7.json` | 3 | non | `37a3748d21e0cd2c...` |
| `etapes/07_couplage_informatif/sorties/DEV_COMPLET_7.csv` | 0 | oui | `55969e2cf3c418e0...` |
| `etapes/07_couplage_informatif/sorties/INCIDENT_VERROUS_7.json` | 16 | non | `f6e96119d969ff0d...` |
| `etapes/07_couplage_informatif/sorties/INTEGRITE_7.json` | 2 | non | `9adeff5eb282ad3d...` |
| `etapes/07_couplage_informatif/sorties/PROFIL_HORIZON_7_AU_GEL.csv` | 0 | oui | `ae607a76938c4927...` |
| `etapes/07_couplage_informatif/sorties/VALIDATION_COMPLET_7.csv` | 0 | oui | `829a446cd4cf59bf...` |
| `etapes/07_couplage_informatif/verrous/PROTOCOLE_7.json` | 3 | non | `420a5bae30c01fe8...` |
| `etapes/08_ukf/BOOTSTRAP_F_8.csv` | 0 | oui | `4a2a2b85600edf25...` |
| `etapes/08_ukf/CONTRASTES_8.csv` | 0 | oui | `0d2774600bdd85f3...` |
| `etapes/08_ukf/RESULTATS_UKF_8.csv` | 0 | oui | `5025b480027ee462...` |
| `etapes/08_ukf/TAU_SENSIBILITE_8.csv` | 0 | oui | `7c3511a948c768a9...` |
| `etapes/08_ukf/UNITES_BASAL_8.json` | 5 | non | `5cb6bc342d2a06ed...` |
| `etapes/08_ukf/code/commun8.py` | 8 | non | `fbe2c419e9e76608...` |
| `etapes/08_ukf/code/n_unites_basal8.py` | 5 | non | `586465fcea71fd93...` |
| `etapes/08_ukf/code/o_dop853_4a8.py` | 1 | non | `12c7b104dc1b84ca...` |
| `etapes/08_ukf/code/zz_integrite8.py` | 1 | non | `d40bd7bb82dc344a...` |
| `etapes/08_ukf/sorties/CONTROLE_MANDAT_8.json` | 1 | non | `fdfc698073d7aeb4...` |
| `etapes/08_ukf/sorties/INTEGRITE_8.json` | 50 | non | `949954dffe07cdf7...` |
| `etapes/09_figures/COMPROMIS_PHI.csv` | 14 | oui | `7d4fbb8b38f9bfe6...` |
| `etapes/09_figures/MARD_PCAL0_VALIDATION_PAR_GRAINE.csv` | 0 | oui | `ff661e643a1e13aa...` |
| `etapes/09_figures/MARD_PORD_PAR_GRAINE.csv` | 0 | oui | `3f932b65e25a2c45...` |
| `etapes/09_figures/PLAUSIBILITE_PAR_BRAS.csv` | 0 | oui | `4252b4b2e4a932fa...` |
| `etapes/09_figures/UKF_PLAUSIBILITE.json` | 3 | non | `0681bc7b741ddd9c...` |
| `etapes/09_figures/code/compromis_phi.py` | 5 | non | `d693e00e99e6a296...` |
| `etapes/09_figures/code/figures45.py` | 8 | non | `682aeccbb5a93c0f...` |
| `etapes/10_robustesse_nfev/ACCORD_DEPARTS.csv` | 0 | oui | `0dbaff7a197e9612...` |
| `etapes/10_robustesse_nfev/CALIBRATION_DEV_nfev300.csv` | 0 | oui | `2d1d2877086f768b...` |
| `etapes/10_robustesse_nfev/CALIBRATION_DEV_nfev55.csv` | 0 | oui | `f2943842d4cbe864...` |
| `etapes/10_robustesse_nfev/CALIBRATION_TRAIN_nfev300.csv` | 0 | oui | `487a0478678cb0b7...` |
| `etapes/10_robustesse_nfev/CALIBRATION_TRAIN_nfev55.csv` | 0 | oui | `35a0935e767f2a7f...` |
| `etapes/10_robustesse_nfev/RESULTATS_NFEV.csv` | 0 | oui | `86d03342e57bec4f...` |
| `etapes/10_robustesse_nfev/code/a_copie.py` | 2 | non | `1a4e3cd016134cfa...` |
| `etapes/10_robustesse_nfev/code/b_pilote.py` | 1 | non | `d324307e8391220d...` |
| `etapes/10_robustesse_nfev/code/c_evaluer.py` | 3 | non | `6258c38a533d5cdb...` |
| `etapes/10_robustesse_nfev/code/d_verrou.py` | 1 | non | `e2d370cd52c4d646...` |
| `etapes/10_robustesse_nfev/code/e_essais.py` | 1 | non | `6539816b9cc03386...` |
| `etapes/10_robustesse_nfev/code/f_accord.py` | 1 | non | `f8593c5d94f18fd0...` |
| `etapes/10_robustesse_nfev/code/g_verrou_essais.py` | 1 | non | `3dcd9521fa2b3ca0...` |
| `etapes/10_robustesse_nfev/sorties/COPIE.json` | 2 | non | `cbed47f2a71635fa...` |
| `etapes/10_robustesse_nfev/sorties/ESSAIS.json` | 4 | non | `b2191996a2921631...` |
| `etapes/10_robustesse_nfev/verrous/VERROU_NFEV.json` | 1 | non | `6a78a26219dab201...` |
| `etapes/11_tableau_horizons/TABLEAU_HORIZONS.csv` | 0 | oui | `beb5b3872dfccbc8...` |
| `etapes/11_tableau_horizons/code/a_tableau.py` | 1 | non | `a6934610a8ee1a02...` |
| `etapes/11_tableau_horizons/code/b_rendu.py` | 1 | non | `4bf242f44b9ed799...` |
| `etapes/11_tableau_horizons/code/c_recalcul.py` | 1 | non | `32ce5d14a6d4361c...` |
| `etapes/11_tableau_horizons/sorties/CONCORDANCE_GAINS_PUBLIES.csv` | 0 | oui | `35782b3f72b9048e...` |
| `etapes/11_tableau_horizons/sorties/CONCORDANCE_PRIOR_NU.csv` | 0 | oui | `8b78a36644abd1fc...` |
| `etapes/11_tableau_horizons/sorties/TABLEAU_GAINS.csv` | 0 | oui | `e357e985272c8239...` |
| `etapes/11_tableau_horizons/sorties/TABLEAU_MARD.csv` | 0 | oui | `626efed121b786a8...` |
| `noyau/pied.py` | 0 | oui | `3d7d527ea8373c2e...` |

Total : 260 fichiers transformes, dont 162 pour le seul encodage.
