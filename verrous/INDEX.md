# Index des verrous

Chaque verrou a ete ecrit avant l etape qu il regit. Les empreintes sont celles des
fichiers **d origine**, avant la mise en forme de publication decrite dans
`noyau/COPIES.md`. Les dates sont celles du systeme de fichiers : ce depot n offre
**aucun horodatage tiers**, et l anteriorite y est coherente, non opposable.

| etape | verrou | date | ce qu il fige | sha256 (origine) |
|---|---|---|---|---|
| 01_02_faisabilite | `CHOIX_ETAPE1_LOCK.json` | 2026-12-22 14:32:18 | pieces de l etape | `edb32868a5962f97...` |
| 01_02_faisabilite | `CONFIG_ETAPE1.json` | 2026-12-22 14:27:14 | pieces de l etape | `209bf9d0b1dda382...` |
| 01_02_faisabilite | `PROTOCOLE_ETAPE_1_LOCK.json` | 2026-12-22 14:22:10 | protocole, regles de verdict | `808830c6364d1f33...` |
| 01_02_faisabilite | `TESTS.json` | 2026-12-22 14:21:27 | pieces de l etape | `400491030da4bac8...` |
| 01_02_faisabilite | `CHOIX_ETAPE2_LOCK.json` | 2026-12-22 14:53:50 | pieces de l etape | `59328a9ab8452e13...` |
| 01_02_faisabilite | `MESURE_DUREE.json` | 2026-12-22 14:41:38 | pieces de l etape | `9f3df5b28405e840...` |
| 01_02_faisabilite | `OUVERTURE_SELECT.json` | 2026-12-22 14:53:57 | pieces de l etape | `5ca4514d614db0f8...` |
| 01_02_faisabilite | `PASSES.json` | 2026-12-22 14:53:28 | pieces de l etape | `adb091d92ad83926...` |
| 01_02_faisabilite | `PROTOCOLE_ETAPE_2_LOCK.json` | 2026-12-22 14:42:09 | protocole, regles de verdict | `c23f8a507de3ffa6...` |
| 01_02_faisabilite | `TESTS_ETAPE_2.json` | 2026-12-22 14:40:31 | pieces de l etape | `d08c5df195c0b704...` |
| 03B_decoupage | `DECOUPAGE_3B_LOCK.json` | 2026-12-22 18:00:51 | les partitions | `b469baf4e0d491b5...` |
| 03B_decoupage | `OUVERTURE_VALIDATION.json` | 2026-12-22 21:41:42 | l autorisation d ouvrir VALIDATION | `3e40697468b991a7...` |
| 03B_decoupage | `PARAMETRES_POPULATION_LOCK.json` | 2026-12-22 18:02:28 | les parametres de population | `4aaa4c5b2eac8982...` |
| 03B_decoupage | `PROTOCOLE_3B_LOCK.json` | 2026-12-22 18:24:12 | protocole, regles de verdict | `870d28e115156fd7...` |
| 03B_decoupage | `TAUX_LOCK.json` | 2026-12-22 18:57:08 | les taux de reference | `f8d6e2ecc50b60df...` |
| 03C_calibration | `OUVERTURE_VALIDATION_3C.json` | 2026-12-23 01:12:13 | l autorisation d ouvrir VALIDATION | `22a0949da2bd96fc...` |
| 03C_calibration | `PROTOCOLE_3C_LOCK.json` | 2026-12-22 22:57:22 | protocole, regles de verdict | `4ac058d05bb430a4...` |
| 05_contexte_capacite | `CORRECTIONS_APRES_VERROU.json` | 2026-12-24 09:35:08 | toute modification posterieure, avant/apres | `66ebb6e05cd0045b...` |
| 05_contexte_capacite | `OUVERTURE_VALIDATION_5.json` | 2026-12-24 09:46:42 | l autorisation d ouvrir VALIDATION | `356e85e61a05b189...` |
| 05_contexte_capacite | `PROTOCOLE_5_PHASE1.json` | 2026-12-23 16:01:08 | protocole, regles de verdict | `0dd45a3a9c94a8b2...` |
| 05_contexte_capacite | `PROTOCOLE_5_PHASE2.json` | 2026-12-24 01:51:46 | protocole, regles de verdict | `c5758ed89f573285...` |
| 06_contrainte_ordre | `CODE_HORS_VERROU_6.json` | 2026-12-24 17:53:37 | le code ecrit apres le verrou | `0f1dd42443b76fa9...` |
| 06_contrainte_ordre | `CORRECTIONS_APRES_VERROU.json` | 2026-12-24 19:51:32 | toute modification posterieure, avant/apres | `7231f4c70b4b6537...` |
| 06_contrainte_ordre | `PROTOCOLE_6_PHASE1.json` | 2026-12-24 14:26:37 | protocole, regles de verdict | `4bac2edf99ccf648...` |
| 06B_sg_fixe | `CODE_HORS_VERROU_6B.json` | 2026-12-25 00:19:01 | le code ecrit apres le verrou | `437bd3910a763393...` |
| 06B_sg_fixe | `CORRECTIONS_APRES_VERROU_6B.json` | 2026-12-24 21:41:35 | toute modification posterieure, avant/apres | `ff6c6c6943770c30...` |
| 06B_sg_fixe | `PROTOCOLE_6B.json` | 2026-12-24 21:29:56 | protocole, regles de verdict | `5dd8a678ee3002f6...` |
| 06C_phase2_pord | `CODE_HORS_VERROU_6C.json` | 2026-12-25 11:52:50 | le code ecrit apres le verrou | `927eac79c8863990...` |
| 06C_phase2_pord | `PROTOCOLE_6C.json` | 2026-12-25 11:47:02 | protocole, regles de verdict | `332b1bae0ae58f25...` |
| 06C_phase2_pord | `VERROU_6C.json` | 2026-12-26 05:12:47 | empreintes des reseaux et des resultats | `f6889ce8e6ba8ea8...` |
| 07_couplage_informatif | `CAPACITE_7.json` | 2026-12-26 14:04:01 | le regime retenu (contexte, largeur) | `dea418ebeb78de28...` |
| 07_couplage_informatif | `CONTRASTES_PREVUS_7.json` | 2026-12-26 14:04:01 | contrastes et seuils preenregistres | `d290037094d258d1...` |
| 07_couplage_informatif | `CORRECTIONS_APRES_VERROU_7.json` | 2026-12-26 14:11:41 | toute modification posterieure, avant/apres | `2c094c6071b036fd...` |
| 07_couplage_informatif | `GRAINES_7.json` | 2026-12-26 14:04:01 | les graines et leur ordre | `3179b2faca469999...` |
| 07_couplage_informatif | `PROTOCOLE_7.json` | 2026-12-26 14:04:01 | protocole, regles de verdict | `420a5bae30c01fe8...` |
| 07_couplage_informatif | `VERROU_7.json` | 2026-12-26 23:19:10 | empreintes des reseaux et des resultats | `fd3b34d9a3966e10...` |
| 07B_pcal0 | `CAPACITE_7B.json` | 2026-12-27 15:23:39 | le regime retenu (contexte, largeur) | `1dfef9192a891ef5...` |
| 07B_pcal0 | `CONTRASTES_PREVUS_7B.json` | 2026-12-27 15:23:39 | contrastes et seuils preenregistres | `f2c2aa4c2be45314...` |
| 07B_pcal0 | `CORRECTIONS_APRES_VERROU_7B.json` | 2026-12-28 00:29:51 | toute modification posterieure, avant/apres | `ed68e3c466fe4c63...` |
| 07B_pcal0 | `GRAINES_7B.json` | 2026-12-27 15:23:39 | les graines et leur ordre | `3a19697185693f67...` |
| 07B_pcal0 | `PROTOCOLE_7B.json` | 2026-12-27 15:23:39 | protocole, regles de verdict | `bf78428efc1454fc...` |
| 07B_pcal0 | `VERROU_7B.json` | 2026-12-28 00:30:07 | empreintes des reseaux et des resultats | `a61beb47b297303b...` |
| 08_ukf | `CONTRASTES_PREVUS_8.json` | 2026-12-28 14:41:02 | contrastes et seuils preenregistres | `97ac6838b4663a6e...` |
| 08_ukf | `PROTOCOLE_8.json` | 2026-12-28 14:41:02 | protocole, regles de verdict | `d5eb6f4a6e306cd8...` |
| 08_ukf | `REGLAGE_PREVU_8.json` | 2026-12-28 14:41:02 | pieces de l etape | `e450ea181eb3b57f...` |
| 08_ukf | `VERROU_8.json` | 2026-12-28 22:50:27 | empreintes des reseaux et des resultats | `25780aeec2ce7374...` |
| 08_ukf | `VERROU_8BIS.json` | 2026-12-28 23:29:47 | empreintes des reseaux et des resultats | `27d11d97e8e6f7a8...` |
| 10_robustesse_nfev | `VERROU_ESSAIS.json` | 2026-12-30 16:22:52 | empreintes des reseaux et des resultats | `c766636a723fb6a8...` |
| 10_robustesse_nfev | `VERROU_NFEV.json` | 2026-12-30 15:45:38 | empreintes des reseaux et des resultats | `6a78a26219dab201...` |

Empreintes completes : `verrous/EMPREINTES_ORIGINE.json`.
