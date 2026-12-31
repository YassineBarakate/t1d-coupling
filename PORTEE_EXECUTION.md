# Portee d'execution

Tous les scripts sont publies, mais ils ne sont pas tous rejouables.

## Rejouables

Les etapes 03A a 11, une fois `noyau/` et le `code/` de l'etape sur le `PYTHONPATH`,
et les quatre variables de `CHEMINS.md` definies. Certaines etapes importent un module
d'une etape anterieure ; ajoutez alors son `code/` au chemin :

- `c_plausibilite` : dans `etapes/03C_calibration/code`, importe par 1 script(s).
- `common` : dans `etapes/01_02_faisabilite/code2/sources/v3`, importe par 1 script(s).
- `commun` : dans `etapes/03B_decoupage/code`, importe par 3 script(s).
- `commun6c` : dans `etapes/06C_phase2_pord/code`, importe par 5 script(s).
- `commun6d` : dans `etapes/06D_diagnostic/code`, importe par 1 script(s).
- `commun8` : dans `etapes/08_ukf/code`, importe par 2 script(s).
- `data_g2` : dans `etapes/01_02_faisabilite/code2/sources/g2`, importe par 2 script(s).
- `direct_v3` : dans `etapes/01_02_faisabilite/code2/sources/v3`, importe par 1 script(s).
- `donnees` : dans `etapes/01_02_faisabilite/code`, importe par 4 script(s).
- `e_grille8` : dans `etapes/08_ukf/code`, importe par 2 script(s).
- `etape2` : dans `etapes/01_02_faisabilite/code2`, importe par 1 script(s).
- `fit_g3` : dans `etapes/01_02_faisabilite/code2/sources/g3`, importe par 3 script(s).
- `g3` : dans `etapes/01_02_faisabilite/code2/sources/g3`, importe par 3 script(s).
- `inverse_v3` : dans `etapes/01_02_faisabilite/code2/sources/v3`, importe par 3 script(s).
- `modeles6c` : dans `etapes/06C_phase2_pord/code`, importe par 6 script(s).
- `models_g2` : dans `etapes/01_02_faisabilite/code2/sources/g2`, importe par 4 script(s).
- `networks` : dans `etapes/01_02_faisabilite/code2`, importe par 1 script(s).
- `physics_g3` : dans `etapes/01_02_faisabilite/code2/sources/g3`, importe par 2 script(s).
- `stat6c` : dans `etapes/06C_phase2_pord/code`, importe par 17 script(s).
- `train_g2` : dans `etapes/01_02_faisabilite/code2/sources/g2`, importe par 2 script(s).

## Publies pour la seule tracabilite

`etapes/01_02_faisabilite/code2/sources/` reprend telles quelles les implementations
des versions V2 a V5 du projet, qui ont servi de point de depart. Elles importent des
modules de leur arborescence d'origine, qui n'est pas redistribuee, et portent sur
T1D-UOM, l'etude exclue du perimetre. Ces fichiers documentent la filiation du modele
a huit etats ; ils ne s'executent pas en l'etat.

Imports non resolus, 18 noms : `audit_final`, `common_v5`, `data_v3`, `direct_g3`, `forecast`, `forecast_v3`, `g2`, `inverse`, `kalman_v5`, `learned_observers_v5`, `linear_fast`, `observers_v5`, `physiology_v5`, `protocol_g2`, `score_final`, `setup_v3`, `validate_final`, `verify_g2`.

`physics_g3.py` est un cas a part : il n'est jamais importe comme module. Les etapes 4A
et 4B en lisent le TEXTE et en extraient cinq fonctions par analyse syntaxique,
precisement parce que ses imports exigeraient l'environnement d'entrainement. Il reste
donc dans `code/copies/`, aux cotes de `v3_core.py` et `v5_final.py` que `commun4a.py`
charge depuis ce meme dossier par `sys.path.insert`. Ces trois copies ne sont pas
factorisees dans `noyau/`, et `z_integrite.py` verifie qu'elles sont identiques a la source.
