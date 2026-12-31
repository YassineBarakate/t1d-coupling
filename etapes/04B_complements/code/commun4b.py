"""Socle commun de l'etape 4B (repris de commun4a.py ; seul le dossier de sortie change) : chemins, copies des sources, scenarios, reference.

- Les fonctions de physics_g3.py sont extraites de la COPIE par analyse syntaxique : le texte execute est
  celui du fichier, sans ses imports (g3, models_g2), qui exigeraient l'environnement d'entrainement.
- ode_prior convertit sa sortie en float32. `ode_prior64` est le meme texte sans cette conversion.
- Ecritures : uniquement sous O. Donnees privees de 3C : lecture seule, TRAIN_CAL et DEV_CAL seulement.
"""
import os
os.environ.update(MKL_THREADING_LAYER='SEQUENTIAL', OMP_NUM_THREADS='1', CUDA_VISIBLE_DEVICES='-1')
import ast, json, sys
from dataclasses import replace
from pathlib import Path
import numpy as np, pandas as pd
from scipy.linalg import expm

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_4B'))
C, S, FIG = O / 'code', O / 'sorties', O / 'figures'
sys.path.insert(0, str(C / 'copies'))
import v3_core as core

CSV = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C', 'PLAUSIBILITE_PRIOR.csv'))
PRIVE = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C', 'donnees_privees'))
H = np.array([5, 10, 15, 30, 60, 90, 120])
NOMS = ('kappa_I', 'kappa_M', 'Gref', 'SG')
CIN = ('ke', 'p2', 'tauI', 'tauG', 'tauC')
AG = .85
K = core.K
GRAINE = 20261223


def _extraire(remplacements=()):
    src = (C / 'copies/physics_g3.py').read_text(encoding='utf-8')
    voulu = {'quad', 'factors', 'sensor_matrix', 'rolled', 'ode_prior'}
    bouts = [ast.get_source_segment(src, n) for n in ast.parse(src).body
             if isinstance(n, ast.FunctionDef) and n.name in voulu]
    texte = '\n\n'.join(bouts)
    for a, b in remplacements:
        assert texte.count(a) == 1, a
        texte = texte.replace(a, b)
    ns = dict(np=np, f=core, expm=expm)
    exec(compile(texte, 'physics_g3(copie)', 'exec'), ns)
    return ns


G3 = _extraire()
quad, factors, sensor_matrix, ode_prior = (G3[q] for q in ('quad', 'factors', 'sensor_matrix', 'ode_prior'))
ode_prior64 = _extraire([('.astype(np.float32)', '')])['ode_prior']


def rolled(gp, q, longueurs):
    """`rolled` d'origine, appele en float64 sur processeur."""
    import torch
    G3['torch'] = torch
    return [r.numpy() for r in G3['rolled'](torch.as_tensor(gp, dtype=torch.float64),
                                            torch.as_tensor(q, dtype=torch.float64), list(longueurs))]


# ---------------------------------------------------------------- copie generalisee au pas h
def factors_h(z, u, k, theta, h=5., sp=24, order=5, u_path=None, jumps=None):
    """Copie de `factors` ou le pas 5 devient h ; meme suite d'operations."""
    xx, ww = np.polynomial.legendre.leggauss(order)
    time0, weights = (xx + 1) * h / 2, ww * h / 2
    ops = [core.operators(k, t) for t in time0]
    th = np.asarray(theta)
    P, G = core.operators(k, h)
    if u_path is None:
        powers = np.array([np.linalg.matrix_power(P, j) for j in range(sp)])
        acc = np.r_[np.zeros((1, 6)), np.cumsum(powers[:-1] @ G, axis=0)]
        Z = np.einsum('nj,tij->nti', z, powers) + u[:, None, None] * acc
        drive = u[:, None]
    else:
        Z = np.empty((len(z), sp, 6)); Z[:, 0] = z
        for j in range(1, sp):
            Z[:, j] = Z[:, j - 1] @ P.T + u_path[:, j - 1, None] * G
            if jumps is not None:
                Z[:, j] += jumps[:, j - 1]
        drive = u_path
    a = np.zeros(Z.shape[:2]); b = a.copy(); c = a.copy()
    for t, q, (M, g) in zip(time0, weights, ops):
        x = Z @ M[3] + drive * g[3]
        m = Z @ M[5] + drive * g[5]
        rate = k.SG + th[0] * x
        a += q * rate * (1 - t / h); b += q * rate * t / h
        c += q * (k.SG * th[2] + th[1] * m / k.tauG)
    return np.stack([a, b, c], axis=-1)


def sensor_matrix_h(k, n, h=5.):
    """Copie de `sensor_matrix` au pas h ; n = nombre d'intervalles."""
    rho = np.exp(-h / k.tauC); c = 1 - k.tauC * (1 - rho) / h; a = 1 - rho - c
    A = np.zeros((n + 1, n))
    for j in range(n):
        A[:, j] = (rho * A[:, j - 1] if j else 0)
        A[j, j] += a; A[j + 1, j] += c
    return A, rho ** np.arange(1, n + 1)


# ---------------------------------------------------------------- etats et reference
def etat_ref(g0, z, kI, gs0):
    """Coordonnees de `factors` -> coordonnees de official_rhs : X = kappa_I z3, Q = Ag z."""
    return np.array([g0, kI * z[3], z[2], z[0], z[1], AG * z[4], AG * z[5], gs0], float)


def reference(times, g0, z, u, theta, k, gs0=None, events=(), basals=None):
    """DOP853 de v3_core. u en U/min ; official_rhs attend U/h."""
    x0 = etat_ref(g0, z, theta[0], g0 if gs0 is None else gs0)
    return core.reference_solution(np.asarray(times, float), list(events),
                                   basals or [(0., u * 60.)], tuple(theta[:3]), k, x0)


def historique(k, u, evenements, passe=480.):
    """Etat des cascades a t=0 : regime basal exact, plus les evenements passes (age, U, g)."""
    Ac = core.cascade_matrix(k)
    z = np.linalg.solve(-Ac, np.r_[1., np.zeros(5)]) * u
    for age, bol, rep in evenements:
        z = z + expm(Ac * age) @ np.r_[bol, 0, 0, 0, core.NU * rep, 0]
    return z


def sujets():
    d = pd.read_csv(CSV, encoding='utf-8-sig')
    return d[d.partition != 'population_3B'].reset_index(drop=True)


def panel(n, graine=GRAINE):
    """n sujets du CSV et, pour chacun, un historique et une glycemie initiale tires au hasard."""
    d = sujets(); rng = np.random.default_rng(graine)
    out = []
    for i in rng.choice(len(d), n, replace=False):
        r = d.iloc[i]
        ev = [(rng.uniform(0, 240), rng.uniform(0, 8), rng.uniform(0, 80)) for _ in range(rng.integers(1, 4))]
        k = replace(K, SG=float(r.SG)); u = float(r.basal_median_U_par_min)
        out.append(dict(theta=np.array([r.kappa_I, r.kappa_M, r.Gref]), k=k, u=u, z=historique(k, u, ev),
                        g0=rng.uniform(4, 16), indice=int(r.indice), partition=r.partition))
    return out


def scenarios():
    """Quatre cas nommes, utilises en (a), (b), (c), (d)."""
    pop = pd.read_csv(CSV, encoding='utf-8-sig').query("partition=='population_3B'").iloc[0]
    kc = replace(K, SG=.017, tauC=13.)
    kp = replace(K, SG=float(pop.SG))
    nu = core.NU
    return {
        'controle_g3': dict(theta=np.array([.027, .047, 8.6]), k=kc, u=.014, g0=7.,
                            z=np.array([1., .4, .1, .08, 11., 12.])),
        'nominal_1U_18g': dict(theta=np.array([.027, .047, 8.6]), k=kc, u=.83 / 60, g0=8.,
                               z=np.array([1., 0, 0, 0, nu * 18., 0])),
        'population_6U_60g': dict(theta=np.array([pop.kappa_I, pop.kappa_M, pop.Gref]), k=kp, g0=9.,
                                  u=float(pop.basal_median_U_par_min), z=np.array([6., 0, 0, 0, nu * 60., 0])),
        'reactif_6U_60g': dict(theta=np.array([.037, .034, 8.]), k=replace(K, SG=.01), g0=9., u=.0133,
                               z=historique(K, .0133, [(0., 6., 60.)])),
    }


def ecrire(nom, x):
    def conv(o):
        if isinstance(o, np.ndarray): return o.tolist()
        if isinstance(o, np.generic): return o.item()
        raise TypeError(type(o))
    (S / nom).write_text(json.dumps(x, ensure_ascii=False, indent=1, default=conv), encoding='utf-8')


def ordre(h, e):
    """Ordres locaux entre pas successifs et pente globale log-log."""
    h, e = np.asarray(h, float), np.asarray(e, float)
    return np.log(e[:-1] / e[1:]) / np.log(h[:-1] / h[1:]), float(np.polyfit(np.log(h), np.log(e), 1)[0])


def style():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'figure.dpi': 150, 'savefig.bbox': 'tight', 'font.size': 9, 'axes.grid': True,
                         'grid.alpha': .25, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.prop_cycle': plt.cycler(color=['#2a6fbb', '#d1602b', '#3a8f5c', '#7d55a8',
                                                              '#b08a1e', '#5b6470'])})
    return plt
