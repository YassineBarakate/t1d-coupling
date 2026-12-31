"""Phase 0a et 0c : series completes par sujet, index des origines, masque de validite.
python c_series.py TRAIN|DEV|VALIDATION

CE QUI CHANGE PAR RAPPORT A 3B ET 3C
Les fenetres ne sont plus materialisees. On garde la serie complete du sujet (float32) et chaque origine
n'est qu'une position dans cette serie. A 2016 pas, materialiser serait 48 384 octets par origine contre
6 pour un index.

SERIE : 6 canaux, exactement ceux de 3B/3C (b_origines.variables), decales pour que la fenetre
[k-nt+1 .. k] reproduise x :
  0 glucose en mmol/L, 0 si manquant     3 log1p(bolus[t-1]/2)
  1 masque de validite du glucose        4 log1p(glucides[t-1]/20)
  2 zero (canal inutilise en 3B/3C, conserve tel quel pour reproduire 3C)
                                         5 basal[t-1] x 12
Le canal 0 reste BRUT ici ; la normalisation est appliquee au chargement, comme en 3B/3C.

ORIGINES : un seul jeu, commun a TOUTES les cellules du balayage, defini par la contrainte du contexte
le PLUS LONG. Sans cela les cellules ne seraient pas comparables.
  1. k >= NMAX (la fenetre d'une semaine existe)
  2. pas de 30 min, comme 3B et 3C
  3. les 13 glucoses de k-12 a k sont valides : la cellule 60 min voit donc exactement ce que voyait 3C
  4. les 7 cibles sont presentes
  5. j[k-NMAX] > jfin : AUCUNE donnee de la fenetre de calibration de 3C n'entre dans l'entree
  6. TRAIN : jour valide, comme 3B et 3C
  7. au moins COUV du contexte de NMAX pas est present
  8. sujets communs avec TEST : prives de leurs dernieres 24 h, comme 3B et 3C
Le plafond par sujet n'est PAS applique ici : c_series stocke jusqu'a CAP_STOCK et d_plafond.py choisit.
"""
from commun5 import *
import sys, time
from concurrent.futures import ProcessPoolExecutor
from numba import njit
import acces5 as acces, v3_core as core

P = pd.read_pickle(A3 / 'sorties/passe1_train.pkl')
PHI, GAM = core.operators(core.K, 5.)
SS = np.array([1., 1., 1., .10, 50., 50.])
NMAX = max(CONTEXTES)          # 2016 pas = 1 semaine
COUV = .70
CAP_STOCK = 2500
JOURS_CAL = 14                 # fenetre de calibration de 3C, inchangee


@njit(cache=False)
def cascade5(b, B, C, Phi, Gam, nu):
    n = len(b); Z = np.zeros((n + 1, 6)); w = np.zeros(6)
    for k in range(n):
        w[:] = Z[k]; w[0] += B[k]; w[4] += nu * C[k]; Z[k + 1] = Phi @ w + Gam * (b[k] / 5.)
    return Z


def grille(d):
    """Identique a 3B/3C : tableau par pas de 5 min, de dmin a dmax."""
    t = ((d.date - d.date.iloc[0]).dt.total_seconds().to_numpy() / 300).round().astype(int)
    n = t[-1] + 1; r = {}
    for c in ('CGM', 'basal', 'bolus', 'insulin', 'carbs'):
        r[c] = np.full(n, np.nan); r[c][t] = d[c].to_numpy(float)
    m = d.date.iloc[0]; r['slot0'] = m.hour * 12 + m.minute // 5
    return r


def canaux(r):
    """La serie 6 canaux. serie[t] correspond au pas t ; les evenements sont ceux de t-1, comme en 3B."""
    g = r['CGM']; n = len(g)
    y = np.where((g > 40) & (g < 400), g / MG, np.nan); ok = np.isfinite(y)
    b = r['basal']
    i = np.maximum.accumulate(np.where(np.isfinite(b), np.arange(n), -1))
    bk = np.where(i >= 0, b[np.maximum(i, 0)], 0.)
    B0, C0 = np.nan_to_num(r['bolus']), np.nan_to_num(r['carbs'])
    dec = lambda v: np.r_[0., v[:-1]]                    # valeur du pas precedent ; 0 au premier pas
    s = np.zeros((n, CANAUX), np.float32)
    s[:, 0] = np.where(ok, y, 0.); s[:, 1] = ok
    s[:, 3] = np.log1p(dec(B0) / 2.); s[:, 4] = np.log1p(dec(C0) / 20.); s[:, 5] = dec(bk) * 12.
    return s, y, ok, bk, B0, C0


def jours_valides(r):
    """Regle de 3A/3B/3C, inchangee."""
    g = r['CGM']; n = len(g); j = (r['slot0'] + np.arange(n)) // 288; J = j[-1] + 1
    f = np.isfinite(g); pos = np.flatnonzero(f); base = max(1, int(np.median(np.diff(pos))))
    N = lambda q: np.bincount(j[q], minlength=J)
    v = (N(f) * base / 288 >= .7) & (N(np.isfinite(r['basal'])) / 288 >= .8) & \
        (N(r['bolus'] > 0) > 0) & (N(r['carbs'] > 0) > 0)
    return v, j


def fenetre(r):
    """jfin de 3C : numero du 14e jour valide, ou du dernier si le sujet en a moins de 14."""
    v, j = jours_valides(r)
    val = np.flatnonzero(v)
    if len(val) == 0:
        return -1, v, j, 0
    return int(val[min(JOURS_CAL, len(val)) - 1]), v, j, int(len(val))


def origines(r, ok, part, commun):
    """Indices retenus et journal. Voir les huit conditions de l'en-tete."""
    jfin, v, j, nval = fenetre(r)
    n = len(r['CGM']); fin = n - 288 if commun else n
    cs = np.r_[0., np.cumsum(ok, dtype=float)]
    k = np.arange(NMAX, max(NMAX, fin - 24))
    k = k[(r['slot0'] + k) % 6 == 0]
    m = np.ones(len(k), bool)
    for q in range(13):
        m &= ok[k - q]
    for h in HK:
        m &= ok[k + h]
    if jfin >= 0:
        m &= j[k - NMAX] > jfin
    else:
        m[:] = False
    if part == 'TRAIN':
        m &= v[j[k]]
    m &= (cs[k + 1] - cs[k + 1 - NMAX]) / NMAX >= COUV
    k = k[m]
    log = dict(jours_valides=nval, jfin=jfin, jours_total=int(j[-1] + 1), pas=n,
               origines_avant_plafond=int(len(k)),
               jours_couverts=float((j[k].max() - j[k].min() + 1)) if len(k) else 0.)
    # Plafond sur TRAIN seulement, comme en 3B et 3C ; DEV et VALIDATION gardent toutes leurs origines.
    if part == 'TRAIN' and len(k) > CAP_STOCK:
        k = k[np.linspace(0, len(k) - 1, CAP_STOCK).round().astype(int)]
    return k, {c: (cs[k + 1] - cs[k + 1 - c]) / c for c in CONTEXTES}, log


def variables(r, k, y, ok, bk, B0, C0):
    """Entrees scalaires aux origines : identiques a 3B/3C (b_origines.variables), sans la fenetre x."""
    n = len(y)
    Z = cascade5(bk, B0, C0, PHI, GAM, core.NU)[k]
    cs = lambda v: np.r_[0., np.cumsum(v, dtype=float)]
    fen = lambda c, kk, w: c[kk] - c[np.maximum(kk - w, 0)]
    phi = 2 * np.pi * ((r['slot0'] + k) % 288) / 288
    c = [np.sin(phi), np.cos(phi), (y[k] - y[k - 3]) / 2]
    for v, s1, s2 in ((C0, 20., 30.), (B0, 2., 3.)):
        l = np.maximum.accumulate(np.where(v > 0, np.arange(n), -10 ** 6))[k - 1]; cv = cs(v)
        c += [np.clip(np.log1p((k - l) * 5.) / np.log(1441), 0, 1), np.log1p(fen(cv, k, 6) / s1),
              np.log1p(fen(cv, k, 24) / s2)]
    c += list((Z / SS).T)
    for v in (r['basal'], r['bolus'], r['carbs']):
        cv = cs(np.isnan(v)); c += [fen(cv, k, w) / np.minimum(k, w) for w in (12, 288)]
    I = r['insulin']; okI = np.isfinite(I); nb = fen(cs(okI), k, 2016)
    tdd = np.where(nb >= 288, fen(cs(np.nan_to_num(I)), k, 2016) / np.maximum(nb, 1) * 288, np.nan)
    pente = y[k[:, None] + np.array([-3, -2, -1, 0])] @ np.array([-.06, -.02, .02, .06])
    gp0 = np.clip(y[k] + core.K.tauC * pente, .1, 30.)
    return dict(c=np.column_stack(c).astype(np.float32), z=Z.astype(np.float32),
                u=(bk[k - 1] / 5).astype(np.float32), gp0=gp0.astype(np.float32),
                g0=y[k].astype(np.float32), tdd=tdd.astype(np.float32),
                y=y[k[:, None] + HK].astype(np.float32))


def un(a):
    s, i, part, commun = a
    r = grille(acces.patient(s, i, P))
    ser, y, ok, bk, B0, C0 = canaux(r)
    k, couv, log = origines(r, ok, part, commun)
    e = None
    if len(k):
        e = variables(r, k, y, ok, bk, B0, C0)
        e['k'] = k.astype(np.int32)
        for c in CONTEXTES:
            e[f'couv{c}'] = couv[c].astype(np.float32)
        assert all(np.isfinite(e[q]).all() for q in ('c', 'z', 'u', 'gp0', 'g0', 'y'))
    log['origines'] = len(k)
    return ser, e, log


if __name__ == '__main__':
    part = sys.argv[1]; t0 = time.time()
    T = [(s, i, part, i in decoupage()['communs'].get(s, [])) for s, i in sujets_de(part)]
    Q = pd.read_pickle(A3 / 'sorties/passe1_train.pkl').set_index(['s', 'i']).loc[[(s, i) for s, i, _, _ in T]]
    pas = ((Q.dmax - Q.dmin).dt.total_seconds() / 300).round().astype(int).to_numpy() + 1
    bornes = np.r_[0, np.cumsum(pas)].astype(np.int64)
    d = D / part; d.mkdir(parents=True, exist_ok=True)
    ser = np.lib.format.open_memmap(d / 'serie.npy', mode='w+', dtype=np.float32,
                                    shape=(int(bornes[-1]), CANAUX))
    E = []; L = []; nk = np.zeros(len(T), int)
    with ProcessPoolExecutor(8) as ex:
        for p, (s, e, lg) in enumerate(ex.map(un, T, chunksize=1)):
            assert len(s) == pas[p], f'taille inattendue pour {T[p][:2]}'
            ser[bornes[p]:bornes[p + 1]] = s
            if e is not None:
                e['k'] = e['k'] + bornes[p]           # position ABSOLUE dans serie.npy
                E.append(e); nk[p] = len(e['k'])
            L.append(lg)
    ser.flush(); del ser
    np.save(d / 'bornes.npy', bornes)
    for q in E[0]:
        np.save(d / f'{q}.npy', np.concatenate([e[q] for e in E]))
    np.save(d / 'pat.npy', np.repeat(np.arange(len(T)), nk).astype(np.int16))
    tab = pd.read_pickle(A3 / 'sorties/f_table.pkl').set_index(['s', 'i'])
    m = pd.DataFrame([dict(etude=s, id=i, commun=c, n=int(z), **lg)
                      for (s, i, _, c), z, lg in zip(T, nk, L)])
    for q in ('age', 'cgm_device', 'insulin_delivery_modality'):
        m[q] = [tab.loc[(s, i), q] for s, i in zip(m.etude, m.id)]
    m.to_pickle(d / 'patients.pkl')
    print(part, 'sujets', len(T), 'sans origine', int((nk == 0).sum()), 'origines', int(nk.sum()),
          'pas', int(bornes[-1]), 'Mo serie', round(bornes[-1] * CANAUX * 4 / 1e6, 1),
          'au plafond de stockage', int((nk >= CAP_STOCK).sum()), 's', round(time.time() - t0))
    print(m.groupby('etude').n.agg(['size', 'sum']))
