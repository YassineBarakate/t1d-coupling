"""Chemins, constantes et outils communs de l'etape 3C.

Le decoupage, les patients et l'encodeur viennent de 3B et ne sont JAMAIS modifies :
B3 est ouvert en lecture seule. Tout ce que 3C ecrit reste sous O.
"""
import os
os.environ.update(CUBLAS_WORKSPACE_CONFIG=':4096:8', MKL_THREADING_LAYER='SEQUENTIAL',
                  OMP_NUM_THREADS=os.environ.get('OMP_NUM_THREADS', '1'))
import json, hashlib, datetime
from pathlib import Path
import numpy as np, pandas as pd

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C'))
B3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3B'))          # lecture seule
A3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3A'))          # lecture seule
D = O / 'donnees_privees'; V = O / 'verrous'; S = O / 'sorties'; M = O / 'modeles'
H = (5, 10, 15, 30, 60, 90, 120); HK = np.array(H) // 5; WA = np.array([1., 1, 1, 2, 2, 2, 2])
MG = 18.0156; G = 20261222; SEEDS = (149, 263, 397)
JOURS_CAL = 14                                                 # fenetre de calibration, en jours valides


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def maintenant(): return datetime.datetime.now().isoformat(timespec='seconds')
def lire(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def verrou(nom, x):
    f = V / f'{nom}.json'
    assert not f.exists(), f'{nom} deja verrouille'
    f.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding='utf-8')
    (V / f'{nom}.sha256').write_text(sha(f))
    return sha(f)


def verifier(nom, racine=None):
    f = (racine or V) / f'{nom}.json'
    assert sha(f) == ((racine or V) / f'{nom}.sha256').read_text().strip(), f'{nom} modifie'
    return lire(f)


def verrou_3b(nom):
    """Verrou de 3B, verifie et lu sans etre touche."""
    return verifier(nom, B3 / 'verrous')
