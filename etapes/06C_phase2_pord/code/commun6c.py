"""Chemins, constantes et outils communs de l'etape 6C.

Reprend ceux de l'etape 5 sans rien changer au regime, et ne deplace que la racine d'ecriture :
l'etape 6C n'ecrit que sous T1D_V6_ETAPE_6C. Sont ouverts en LECTURE SEULE :
  * 3A, 3B, 3C         : decoupage, patients, calibrations de 3C, parametres de population ;
  * l'etape 5          : les series preparees (donnees_privees), les reseaux D et Pcal du regime
                         retenu, les normes apprises sur TRAIN hors DEV ;
  * l'etape 6B         : les parametres du prior contraint, theta_SGFIXE.npy, poids r = 100.

test.parquet, PEDAP, OhioT1DM et T1D-UOM restent scelles : aucun chemin de ce module n y mene.

VALIDATION : la garde est `garde_validation_6c`. Elle refuse toute lecture des tableaux de VALIDATION
tant que verrous\\VERROU_6C.json n'existe pas. Les verrous d'ouverture de 3B, 3C et de l'etape 5 ne
valent PAS ouverture ici.
"""
import os
os.environ.update(CUBLAS_WORKSPACE_CONFIG=':4096:8', MKL_THREADING_LAYER='SEQUENTIAL',
                  OMP_NUM_THREADS=os.environ.get('OMP_NUM_THREADS', '1'))
import json, hashlib, datetime
from pathlib import Path
import numpy as np, pandas as pd

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6C'))
A3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3A'))          # lecture seule
B3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3B'))          # lecture seule
C3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C'))          # lecture seule
E5 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_5'))           # lecture seule
E6B = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6B'))         # lecture seule

# Les series preparees ne sont pas recopiees : 1,6 Gio pour TRAIN seul. D pointe sur celles de
# l'etape 5, en lecture seule, ce qui garantit aussi que le jeu est le meme, au bit pres.
D = E5 / 'donnees_privees'
V = O / 'verrous'; S = O / 'sorties'; M = O / 'modeles'; P = O / 'donnees_privees'
for _d in (V, S, M, P):
    _d.mkdir(parents=True, exist_ok=True)

H = (5, 10, 15, 30, 60, 90, 120); HK = np.array(H) // 5; WA = np.array([1., 1, 1, 2, 2, 2, 2])
MG = 18.0156; G = 20261225
CANAUX = 6
LONG = slice(4, 7)                                # 60, 90, 120 : la fenetre des contrastes
PARTS = ('TRAIN', 'DEV', 'VALIDATION')

SEEDS_5 = (149, 263, 397, 541, 659, 787)          # les six graines de l'etape 5, reprises telles quelles
BRAS = ('D', 'Pcal', 'Pord')
NT, W, LOT = 288, 64, 2048                        # regime retenu : 24 h, largeur 64
POIDS_ORDRE = 'r100'                              # poids principal designe par la regle de 6B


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
def verrou_5(nom): return verifier(nom, E5 / 'verrous')
def verrou_6b(nom): return verifier(nom, E6B / 'verrous')
def decoupage(): return verrou_3b('DECOUPAGE_3B_LOCK')


def sujets_de(part):
    """[(etude, id)] d'une partition, dans l'ordre fige du decoupage de 3B."""
    L = decoupage()
    return [(s, i) for s in sorted(L[part]) for i in L[part][s]]


# --------------------------------------------------------------------------- priors par bras
def theta(bras, part):
    """Le fichier de parametres par sujet que le bras utilise. D n'en utilise aucun, mais le jeu en
    charge un quand meme pour que la reprise soit identique a celle de l'etape 5 : c'est celui de 3C,
    comme la, et il n'entre dans aucun calcul puisque D ignore le prior et a lambda = 0."""
    if bras in ('D', 'Pcal'):
        return C3 / 'donnees_privees' / f'{part}_CAL' / 'theta_PCAL.npy'
    if bras == 'Pord':
        return E6B / 'donnees_privees' / POIDS_ORDRE / f'{part}_CAL' / 'theta_SGFIXE.npy'
    raise ValueError(bras)


# --------------------------------------------------------------------------- garde de VALIDATION
class ValidationFermee(PermissionError):
    pass


def garde_validation_6c(part):
    """VALIDATION reste fermee tant que VERROU_6C.json n'existe pas sous les verrous de 6C."""
    if part == 'VALIDATION' and not (V / 'VERROU_6C.json').exists():
        raise ValidationFermee(
            'VALIDATION est fermee pour l etape 6C : elle ne s ouvre qu une fois, apres le gel des '
            'empreintes consigne dans verrous\\VERROU_6C.json')
