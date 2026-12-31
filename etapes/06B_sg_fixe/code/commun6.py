"""Chemins, constantes et outils communs de l'etape 6.

Tout ce qui vient de 3A, 3B, 3C et de l'etape 5 est ouvert en LECTURE SEULE. L'etape 6 n'ecrit que sous O.
test.parquet, PEDAP, OhioT1DM et T1D-UOM restent scelles : aucun chemin de ce module n y mene.
"""
import os
os.environ.update(CUBLAS_WORKSPACE_CONFIG=':4096:8', MKL_THREADING_LAYER='SEQUENTIAL',
                  OMP_NUM_THREADS=os.environ.get('OMP_NUM_THREADS', '1'))
import json, hashlib, datetime
from pathlib import Path
import numpy as np, pandas as pd

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6'))
A3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3A'))          # lecture seule
B3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3B'))          # lecture seule
C3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C'))          # lecture seule
E5 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_5'))           # lecture seule
D = O / 'donnees_privees'; V = O / 'verrous'; S = O / 'sorties'; M = O / 'modeles'
for _d in (D, V, S, M):
    _d.mkdir(parents=True, exist_ok=True)

H = (5, 10, 15, 30, 60, 90, 120); HK = np.array(H) // 5; WA = np.array([1., 1, 1, 2, 2, 2, 2])
MG = 18.0156; G = 20261224
JOURS_CAL = 14                                                # fenetre de calibration, en jours valides
NOMS = ('kappa_I', 'kappa_M', 'Gref', 'SG')
BORNES = np.array([[1e-4, 1], [1e-4, .3], [2., 60.], [.002, .04]])   # bornes de P5, inchangees
TOL_BORNE = (1.01, .99)                                       # detection a la borne, comme 3C


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def maintenant(): return datetime.datetime.now().isoformat(timespec='seconds')
def lire(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def ecrire(p, x):
    Path(p).write_text(json.dumps(x, ensure_ascii=False, indent=1, default=float), encoding='utf-8')


def verrou(nom, x):
    f = V / f'{nom}.json'
    assert not f.exists(), f'{nom} deja verrouille'
    ecrire(f, x); (V / f'{nom}.sha256').write_text(sha(f))
    return sha(f)


def verifier(nom, racine=None):
    r = racine or V
    f = r / f'{nom}.json'
    assert sha(f) == (r / f'{nom}.sha256').read_text().strip(), f'{nom} modifie'
    return lire(f)


def verrou_3b(nom): return verifier(nom, B3 / 'verrous')
def verrou_3c(nom): return verifier(nom, C3 / 'verrous')
def verrou_5(nom): return verifier(nom, E5 / 'verrous')
def decoupage(): return verrou_3b('DECOUPAGE_3B_LOCK')


def cal_3c(part):
    """Dossier de calibration de 3C, en lecture seule."""
    return C3 / 'donnees_privees' / (part + '_CAL')


def a_la_borne(th, q):
    """Vrai si le parametre q de chaque ligne de th touche une borne, au sens de 3C."""
    return (th[:, q] <= BORNES[q, 0] * TOL_BORNE[0]) | (th[:, q] >= BORNES[q, 1] * TOL_BORNE[1])
