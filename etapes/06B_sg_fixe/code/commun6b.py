"""Chemins et constantes de l'etape 6B. Variante a SG fixe.

Reprend tout de commun6.py (etape 6), et ne change que la racine d'ecriture : l'etape 6B n'ecrit que
sous T1D_V6_ETAPE_6B. L'etape 6, comme 3A, 3B, 3C et l'etape 5, est ouverte en LECTURE SEULE : c'est
de la que viennent les colonnes de comparaison, sans etre recalculees.

test.parquet, PEDAP, OhioT1DM et T1D-UOM restent scelles : aucun chemin de ce module n y mene.
"""
import os
import sys
from pathlib import Path

# Le code de l'etape 6 est importe depuis la copie placee ici, pas depuis son dossier d'origine.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from commun6 import (sha, maintenant, lire, ecrire, verifier, verrou_3b, verrou_3c, verrou_5,
                     decoupage, cal_3c, a_la_borne, H, HK, WA, MG, G, JOURS_CAL, NOMS, BORNES,
                     TOL_BORNE, A3, B3, C3, E5)
from commun6 import O as E6                       # etape 6, en lecture seule
import json, numpy as np, pandas as pd            # noqa: F401 - re-exportes comme dans commun6

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6B'))
D = O / 'donnees_privees'; V = O / 'verrous'; S = O / 'sorties'; M = O / 'modeles'
for _d in (D, V, S, M):
    _d.mkdir(parents=True, exist_ok=True)

# SG est fixe, et retire du vecteur estime. Les trois parametres restants gardent les bornes de P5.
SG_FIXE = .02                                     # valeur par defaut de Kinetics, dite physiologique
ESTIMES = (0, 1, 2)                               # kappa_I, kappa_M, Gref
PARTS = ('TRAIN', 'DEV', 'VALIDATION')
REF = 'TRAIN'                                     # partition de reference du verdict


def verrou(nom, x):
    """Comme commun6.verrou, mais sous les verrous de 6B."""
    f = V / f'{nom}.json'
    assert not f.exists(), f'{nom} deja verrouille'
    ecrire(f, x); (V / f'{nom}.sha256').write_text(sha(f))
    return sha(f)


def verifier_6b(nom):
    f = V / f'{nom}.json'
    assert sha(f) == (V / f'{nom}.sha256').read_text().strip(), f'{nom} modifie'
    return lire(f)


def verrou_6(nom):
    """Un verrou de l'etape 6, en lecture seule."""
    return verifier(nom, E6 / 'verrous')
