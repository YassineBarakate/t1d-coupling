"""Origines reduites de 3C et origines de calibration. python a_origines3c.py TRAIN|DEV|VALIDATION

Fenetre de calibration : les JOURS_CAL (14) premiers jours VALIDES du patient (regle de 3A/3B :
CGM >= 70 %, basal >= 80 %, au moins un bolus et un apport de glucides). Soit jfin le numero de ce
14e jour valide (ou du dernier jour valide si le patient en a moins de 14).

- Origines de CALIBRATION : jour valide, jour <= jfin, ET leur cible a 120 min reste dans la fenetre
  (jour de k+24 <= jfin). Au plus 100 par patient, regulierement reparties.
- Origines de MODELE : toute la fenetre d'entree de 60 min est APRES la fenetre (jour de k-12 > jfin).
  Pour le reste, regles de 3B : TRAIN sur jours valides avec plafond de 2000 ; DEV et VALIDATION sur
  tous les jours, sans plafond ; patients communs avec TEST prives de leurs dernieres 24 h.

Causalite : aucune donnee posterieure a la fin du jour jfin n'entre dans la calibration ;
aucune donnee anterieure ou egale a cette fin n'entre dans les entrees de modele.
"""
from commun import *
import sys, time
from concurrent.futures import ProcessPoolExecutor
from numba import njit
import acces, v3_core as core

P = pd.read_pickle(A3 / 'sorties/passe1_train.pkl')
PHI, GAM = core.operators(core.K, 5.)
SS = np.array([1., 1., 1., .10, 50., 50.])
CAP = 2000
CAL = 100


@njit(cache=False)
def cascade5(b, B, C, Phi, Gam, nu):
    n = len(b); Z = np.zeros((n + 1, 6)); w = np.zeros(6)
    for k in range(n):
        w[:] = Z[k]; w[0] += B[k]; w[4] += nu * C[k]; Z[k + 1] = Phi @ w + Gam * (b[k] / 5.)
    return Z


def grille(d):
    t = ((d.date - d.date.iloc[0]).dt.total_seconds().to_numpy() / 300).round().astype(int)
    n = t[-1] + 1; r = {}
    for c in ('CGM', 'basal', 'bolus', 'insulin', 'carbs'):
        r[c] = np.full(n, np.nan); r[c][t] = d[c].to_numpy(float)
    m = d.date.iloc[0]; r['slot0'] = m.hour * 12 + m.minute // 5
    return r


def fen(c, k, w): return c[k] - c[np.maximum(k - w, 0)]


def variables(r, k):
    """Entrees aux origines k ; n'utilise que CGM[<=k] et insuline/glucides[<=k-1]."""
    g = r['CGM']; y = np.where((g > 40) & (g < 400), g / MG, np.nan); n = len(g)
    b, B, C = r['basal'], r['bolus'], r['carbs']
    i = np.maximum.accumulate(np.where(np.isfinite(b), np.arange(n), -1))
    bk = np.where(i >= 0, b[np.maximum(i, 0)], 0.); B0, C0 = np.nan_to_num(B), np.nan_to_num(C)
    Z = cascade5(bk, B0, C0, PHI, GAM, core.NU)[k]
    q = k[:, None] - np.arange(11, -1, -1); x = np.zeros((len(k), 12, 6), np.float32)
    x[:, :, 0] = y[q]; x[:, :, 1] = 1.; x[:, :, 3] = np.log1p(B0[q - 1] / 2.)
    x[:, :, 4] = np.log1p(C0[q - 1] / 20.); x[:, :, 5] = bk[q - 1] * 12.
    cs = lambda v: np.r_[0., np.cumsum(v, dtype=float)]
    phi = 2 * np.pi * ((r['slot0'] + k) % 288) / 288
    c = [np.sin(phi), np.cos(phi), (y[k] - y[k - 3]) / 2]
    for v, s1, s2 in ((C0, 20., 30.), (B0, 2., 3.)):
        l = np.maximum.accumulate(np.where(v > 0, np.arange(n), -10 ** 6))[k - 1]; cv = cs(v)
        c += [np.clip(np.log1p((k - l) * 5.) / np.log(1441), 0, 1), np.log1p(fen(cv, k, 6) / s1),
              np.log1p(fen(cv, k, 24) / s2)]
    c += list((Z / SS).T)
    for v in (b, B, C):
        cv = cs(np.isnan(v)); c += [fen(cv, k, w) / np.minimum(k, w) for w in (12, 288)]
    I = r['insulin']; ok = np.isfinite(I); nb = fen(cs(ok), k, 2016)
    tdd = np.where(nb >= 288, fen(cs(np.nan_to_num(I)), k, 2016) / np.maximum(nb, 1) * 288, np.nan)
    pente = y[k[:, None] + np.array([-3, -2, -1, 0])] @ np.array([-.06, -.02, .02, .06])
    gp0 = np.clip(y[k] + core.K.tauC * pente, .1, 30.)
    return dict(x=x, c=np.column_stack(c).astype(np.float32), z=Z.astype(np.float32),
                u=(bk[k - 1] / 5).astype(np.float32), gp0=gp0.astype(np.float32),
                g0=y[k].astype(np.float32), tdd=tdd.astype(np.float32)), y


def jours_valides(r):
    """Masque de jours valides (regle de 3A/3B) et numero de jour de chaque ligne."""
    g = r['CGM']; n = len(g); j = (r['slot0'] + np.arange(n)) // 288; J = j[-1] + 1
    f = np.isfinite(g); pos = np.flatnonzero(f); base = max(1, int(np.median(np.diff(pos))))
    N = lambda q: np.bincount(j[q], minlength=J)
    v = (N(f) * base / 288 >= .7) & (N(np.isfinite(r['basal'])) / 288 >= .8) & \
        (N(r['bolus'] > 0) > 0) & (N(r['carbs'] > 0) > 0)
    return v, j


def fenetre(r):
    """jfin : numero du 14e jour valide, ou du dernier si le patient en a moins de 14."""
    v, j = jours_valides(r)
    val = np.flatnonzero(v)
    if len(val) == 0:
        return -1, v, j, 0
    return int(val[min(JOURS_CAL, len(val)) - 1]), v, j, int(len(val))


def _formees(r, fin_exclu):
    """Origines bien formees : pas de 30 min, 13 CGM passes, 7 cibles presentes."""
    g = r['CGM']; y = np.where((g > 40) & (g < 400), g / MG, np.nan); ok = np.isfinite(y); n = len(g)
    k = np.arange(12, max(12, fin_exclu - 24))
    k = k[(r['slot0'] + k) % 6 == 0]
    m = np.ones(len(k), bool)
    for q in range(13):
        m &= ok[k - q]
    for h in HK:
        m &= ok[k + h]
    return k[m]


def origines(r, part, commun):
    """(calibration, modele) : indices de lignes, plus le journal de la fenetre."""
    jfin, v, j, nval = fenetre(r)
    n = len(r['CGM']); fin = n - 288 if commun else n
    k = _formees(r, fin)
    cal = k[(j[k] <= jfin) & (j[np.minimum(k + 24, n - 1)] <= jfin) & v[j[k]]] if jfin >= 0 else k[:0]
    if len(cal) > CAL:
        cal = cal[np.linspace(0, len(cal) - 1, CAL).round().astype(int)]
    m = j[k - 12] > jfin                      # toute la fenetre d'entree est apres la calibration
    if part == 'TRAIN':
        m &= v[j[k]]
    mod = k[m]
    if part == 'TRAIN' and len(mod) > CAP:
        mod = mod[np.linspace(0, len(mod) - 1, CAP).round().astype(int)]
    return cal, mod, dict(jours_valides=nval, jfin=jfin, jours_total=int(j[-1] + 1),
                          jours_valides_apres=int(v[jfin + 1:].sum()) if jfin >= 0 else nval)


def un(a):
    s, i, part, commun = a
    r = grille(acces.patient(s, i, P))
    cal, mod, log = origines(r, part, commun)
    out = {}
    for nom, k in (('cal', cal), ('mod', mod)):
        if len(k) == 0:
            out[nom] = None
            continue
        e, y = variables(r, k)
        e['y'] = y[k[:, None] + HK].astype(np.float32)
        e['k'] = k.astype(np.int32)
        assert all(np.isfinite(e[q]).all() for q in ('x', 'c', 'z', 'u', 'gp0', 'g0', 'y'))
        out[nom] = e
    log['basal_median_U_par_min'] = float(np.nanmedian(r['basal']) / 5.) if np.isfinite(r['basal']).any() else 0.
    return out, log


if __name__ == '__main__':
    part = sys.argv[1]
    L = verrou_3b('DECOUPAGE_3B_LOCK')
    T = [(s, i, part, i in L['communs'].get(s, [])) for s in sorted(L[part]) for i in L[part][s]]
    t0 = time.time()
    tab = pd.read_pickle(A3 / 'sorties/f_table.pkl').set_index(['s', 'i'])
    with ProcessPoolExecutor(8) as ex:
        R = list(ex.map(un, T, chunksize=2))
    for nom, dossier in (('mod', part), ('cal', part + '_CAL')):
        ex_ = [o[nom] for o, _ in R if o[nom] is not None]
        n = np.array([0 if o[nom] is None else len(o[nom]['g0']) for o, _ in R])
        d = D / dossier; d.mkdir(parents=True, exist_ok=True)
        for q in ex_[0]:
            np.save(d / f'{q}.npy', np.concatenate([e[q] for e in ex_]))
        np.save(d / 'pat.npy', np.repeat(np.arange(len(T)), n).astype(np.int32))
        m = pd.DataFrame([dict(etude=s, id=i, commun=c, n=int(z), **lg)
                          for (s, i, _, c), z, (_, lg) in zip(T, n, R)])
        for q in ('age', 'cgm_device', 'insulin_delivery_modality'):
            m[q] = [tab.loc[(s, i), q] for s, i in zip(m.etude, m.id)]
        m.to_pickle(d / 'patients.pkl')
        print(dossier, 'patients', len(T), 'sans origine', int((n == 0).sum()), 'origines', int(n.sum()),
              'min/med/max', n.min(), np.median(n), n.max(), flush=True)
        print(m.groupby('etude').n.agg(['size', 'sum']))
    q = pd.DataFrame([lg for _, lg in R])
    print('jours valides : median', int(q.jours_valides.median()), 'min', int(q.jours_valides.min()),
          '| moins de 14 jours valides :', int((q.jours_valides < JOURS_CAL).sum()),
          '| s', round(time.time() - t0))
