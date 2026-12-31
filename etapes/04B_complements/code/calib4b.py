"""Objectif I0 de P5 tel qu'utilise en 3C (b_calibration.py), repris a l'identique.

least_squares, perte de Huber 0,15 sur l'erreur relative (denominateur max(y ; 2,2)), 7 horizons,
espace log, bornes de P5, trois departs, max_nfev=55, ftol=1e-9, gtol=1e-8, xtol=1e-9.
Donnees : <PART>_CAL de 3C (14 premiers jours valides), ouvertes en lecture seule.
VALIDATION est refusee. patients.pkl n'est jamais lu.
"""
from commun4b import *
from scipy.optimize import least_squares
import v5_final as v5

B = np.array([[1e-4, 1], [1e-4, .3], [2., 60.], [.002, .04]])
LO, UP = np.log(B).T
# Departs lus dans 3C\sorties\CALIBRATION_TRAIN.json (cle "departs")
DEPARTS = np.array([[0.00671569340632999, 0.004469021812985844, 6.744818560080318, 0.0048497890238788565],
                    [.01, .03, 8., .02], [.001, .06, 9., .01]])
HI = H // 5 - 1
_cache = {}


def charger(part):
    assert part in ('TRAIN', 'DEV'), 'VALIDATION reste fermee pour toute l etape 4B'
    if part not in _cache:
        d = PRIVE / f'{part}_CAL'
        _cache[part] = {q: np.array(np.load(d / f'{q}.npy', mmap_mode='r')) for q in
                        ('pat', 'gp0', 'z', 'u', 'g0', 'y', 'k')}
    return _cache[part]


class Sujet:
    def __init__(self, part, indice):
        a = charger(part); i = a['pat'] == indice
        fl = lambda q: np.array(a[q][i], float)
        self.x = np.column_stack((fl('gp0'), fl('z'), fl('g0')))
        self.y, self.k = fl('y'), np.array(a['k'][i])
        self.comp = v5.quadrature_components(self.x, fl('u'), K)
        self.n = self.y.size

    def residus(self, th):
        q = v5.coefficients(self.comp, th[:3], th[3])
        return ((v5.prior_and_sensor(self.x, q, K.tauC)[1][:, HI] - self.y) / np.maximum(self.y, 2.2))

    def ajuste(self, depart, libres=(0, 1, 2, 3), bornes=True, **kw):
        """Retourne (cout total, theta, objet scipy). Parametres non libres figes a leur valeur de depart."""
        libres = list(libres); th0 = np.array(depart, float)

        def plein(v):
            t = th0.copy(); t[libres] = np.exp(v); return t
        o = dict(loss='huber', f_scale=.15, max_nfev=55, ftol=1e-9, gtol=1e-8, xtol=1e-9); o.update(kw)
        v0 = np.log(th0[libres])
        if bornes:
            v0 = np.clip(v0, LO[libres] + 1e-12, UP[libres] - 1e-12); o['bounds'] = (LO[libres], UP[libres])
        r = least_squares(lambda v: self.residus(plein(v)).ravel(), v0, **o)
        return float(r.cost), plein(r.x), r

    def optimum(self, departs=DEPARTS, **kw):
        F = [self.ajuste(s, **kw) for s in departs]
        F = [f for f in F if np.isfinite(f[0]) and f[2].status > 0]
        return min(F, key=lambda f: f[0])

    def cout(self, th):
        z = (self.residus(th).ravel() / .15) ** 2
        return float(.5 * .15 ** 2 * np.where(z <= 1, z, 2 * np.sqrt(z) - 1).sum())


def a_la_borne(th):
    """Critere de 3C : 1 % relatif des bornes."""
    th = np.atleast_2d(th)
    return (th <= B[:, 0] * 1.01) | (th >= B[:, 1] * .99)


def tirage(n=30, graine=GRAINE):
    """Tirage simple sans stratification parmi les 773 sujets de TRAIN et DEV."""
    d = sujets(); d = d[d.partition.isin(['TRAIN', 'DEV'])].reset_index(drop=True)
    assert len(d) == 773
    return d, np.random.default_rng(graine).choice(len(d), n, replace=False)
