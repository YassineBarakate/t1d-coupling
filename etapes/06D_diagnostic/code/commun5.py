"""Chemins, constantes et outils communs de l'etape 5.

Le decoupage, les patients, les calibrations par sujet et les parametres de population viennent de 3B et 3C
et ne sont JAMAIS modifies : B3 et C3 sont ouverts en lecture seule. Tout ce que l'etape 5 ecrit reste sous O.
VALIDATION reste fermee jusqu'a la phase 3 : la garde est dans acces.py.
"""
import os
os.environ.update(CUBLAS_WORKSPACE_CONFIG=':4096:8', MKL_THREADING_LAYER='SEQUENTIAL',
                  OMP_NUM_THREADS=os.environ.get('OMP_NUM_THREADS', '1'))
import json, hashlib, datetime
from pathlib import Path
import numpy as np, pandas as pd

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_5'))
A3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3A'))          # lecture seule
B3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3B'))          # lecture seule
C3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C'))          # lecture seule
D = O / 'donnees_privees'; V = O / 'verrous'; S = O / 'sorties'; M = O / 'modeles'
for d in (D, V, S, M):
    d.mkdir(parents=True, exist_ok=True)

H = (5, 10, 15, 30, 60, 90, 120); HK = np.array(H) // 5; WA = np.array([1., 1, 1, 2, 2, 2, 2])
MG = 18.0156; G = 20261223
SEEDS = (149, 263, 397, 541, 659, 787)        # phase 1 : les deux premieres ; phase 2 : les six
CONTEXTES = (12, 48, 288, 2016)               # 60 min, 4 h, 24 h, 1 semaine
LARGEURS = (24, 64, 128)
CANAUX = 6


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def maintenant(): return datetime.datetime.now().isoformat(timespec='seconds')
def lire(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def ecrire(p, x):
    def conv(o):
        if isinstance(o, np.ndarray): return o.tolist()
        if isinstance(o, (np.generic,)): return o.item()
        if isinstance(o, Path): return str(o)
        raise TypeError(type(o))
    Path(p).write_text(json.dumps(x, ensure_ascii=False, indent=1, default=conv), encoding='utf-8')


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


def decoupage(): return verrou_3b('DECOUPAGE_3B_LOCK')


def sujets_de(part):
    """[(etude, id)] d'une partition, dans l'ordre fige du decoupage de 3B."""
    L = decoupage()
    return [(s, i) for s in sorted(L[part]) for i in L[part][s]]
