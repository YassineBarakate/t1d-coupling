# Chemins et espace de travail

Aucun chemin absolu ne subsiste dans le code. Quatre variables d'environnement
les remplacent, lues dans `noyau/acces.py` et `noyau/acces5.py`.

## Les quatre variables

| variable | ce qu'elle désigne | exemple |
|---|---|---|
| `T1D_DONNEES` | le dossier des parquet d'entrée | `D:\t1d\donnees` |
| `T1D_SORTIES` | l'espace de travail où les étapes lisent et écrivent | `D:\t1d\travail` |
| `T1D_DECOUPAGE` | le découpage verrouillé | `<dépôt>\verrous\DECOUPAGE_PUBLIC.json` |
| `T1D_OUVERTURE` | le verrou d'ouverture de VALIDATION, **propre à l'étape en cours** | `D:\t1d\travail\T1D_V6_ETAPE_5\verrous\OUVERTURE_VALIDATION_5.json` |

Sous PowerShell :

```powershell
$env:T1D_DONNEES = 'D:\t1d\donnees'
```

```powershell
$env:T1D_SORTIES = 'D:\t1d\travail'
```

```powershell
$env:T1D_DECOUPAGE = 'D:\t1d\t1d-coupling\verrous\DECOUPAGE_PUBLIC.json'
```

`T1D_OUVERTURE` ne se définit que lorsque vous décidez d'ouvrir VALIDATION, et
pointe vers le verrou de l'étape que vous exécutez. Tant que le fichier n'existe
pas, `garde_validation` lève `ValidationFermee` sur tout sujet de VALIDATION.
C'est le mécanisme de protection du protocole : ne le contournez pas.

`T1D_DONNEES` et `T1D_SORTIES` sont obligatoires : leur absence interrompt l'import
avec un message qui les nomme. `T1D_DECOUPAGE` et `T1D_OUVERTURE`, elles, peuvent
rester **non definies** — c'est le cas normal. Le code les lit alors comme une chaine
vide, le fichier pointe n'existe pas, et la garde se declenche : `ValidationFermee`
sur tout sujet de VALIDATION, exactement comme dans le code d'origine.

## Le PYTHONPATH

Cinq fichiers partagés vivent dans `noyau/` (voir `noyau/COPIES.md`). Ajoutez ce
dossier au chemin d'import avant d'exécuter une étape :

```powershell
$env:PYTHONPATH = 'D:\t1d\t1d-coupling\noyau'
```

Le dossier `code/` de l'étape exécutée passe automatiquement en tête du chemin,
de sorte que les variantes locales de `acces.py` et de `commun.py` — celles de
03A et 03B, qui diffèrent du fichier factorisé — restent prioritaires.

## Les noms de dossiers

Le dépôt publie le code sous des noms lisibles. À l'exécution, les scripts
lisent et écrivent sous les noms d'origine, dans `$T1D_SORTIES`. La
correspondance est la suivante.

| dans le dépôt | sous `$T1D_SORTIES` |
|---|---|
| `etapes/01_02_faisabilite` | `T1D_V6_ETAPES_1_2` |
| `etapes/03A_audit` | `T1D_V6_ETAPE_3A` |
| `etapes/03B_decoupage` | `T1D_V6_ETAPE_3B` |
| `etapes/03C_calibration` | `T1D_V6_ETAPE_3C` |
| `etapes/04A_analyse_numerique` | `T1D_V6_ETAPE_4A` |
| `etapes/04B_complements` | `T1D_V6_ETAPE_4B` |
| `etapes/05_contexte_capacite` | `T1D_V6_ETAPE_5` |
| `etapes/06_contrainte_ordre` | `T1D_V6_ETAPE_6` |
| `etapes/06B_sg_fixe` | `T1D_V6_ETAPE_6B` |
| `etapes/06C_phase2_pord` | `T1D_V6_ETAPE_6C` |
| `etapes/06D_diagnostic` | `T1D_V6_ETAPE_6D` |
| `etapes/06E_amplitude` | `T1D_V6_ETAPE_6E` |
| `etapes/07_couplage_informatif` | `T1D_V6_ETAPE_7` |
| `etapes/07B_pcal0` | `T1D_V6_ETAPE_7B` |
| `etapes/08_ukf` | `T1D_V6_ETAPE_8` |
| `etapes/09_figures` | `T1D_V6_FIGURES_4_5` |
| `etapes/10_robustesse_nfev` | `T1D_V6_NFEV300` |
| `etapes/11_tableau_horizons` | `T1D_V6_TABLEAU_HORIZONS` |

Pour exécuter une étape, copiez son dossier `code/` dans le dossier de travail
correspondant, ou placez `$T1D_SORTIES\<nom d'origine>\code` sur le chemin.

## Deux chemins qui ne sont pas couverts par les quatre variables

Les scripts de l'étape 1-2 lisent des entrées préparées par les versions V2 à V5
du projet, et l'archive T1D-UOM. Ils sont résolus sous
`$T1D_DONNEES\archive_v5\` et `$T1D_DONNEES\ManchesterCSCoordinatedDiabetesStudy-V1.0.4 (1).zip`.
Ni l'une ni l'autre n'est redistribuée : T1D-UOM est exclue du périmètre, et les
sorties des versions antérieures ne font pas partie de ce dépôt. Ces scripts
sont publiés pour la traçabilité, non pour être rejoués.
