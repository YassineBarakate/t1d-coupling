"""Recalibrage des 910 sujets SOUS CONTRAINTE D'ORDRE. python c_calibrer_ordre.py <rapport> [partition]

Repris de 3C\\code\\b_calibration.py sans modification, sauf un terme ajoute au vecteur de residus :
les 12 defauts a charnieres de b_mesures.defauts_ordre, mis a l'echelle par

    w = sqrt(r * n_donnees / 12)       et        residu = w * defaut / marge

de sorte que le rapport r soit le poids TOTAL de l'ordre rapporte a celui des donnees, quel que soit le
nombre d'origines du sujet. La perte de Huber de 3C est conservee telle quelle et s'applique aussi a ces
residus, ce qui les adoucit sans en changer le sens.

AUCUNE valeur cible n'est fournie a l'optimiseur : la charniere ne dit que << plus doit donner plus,
d'au moins la marge >>.

Ecrit donnees_privees\\r<rapport>\\<PART>_CAL\\theta_ORDRE.npy et sorties\\CALIBRATION_ORDRE_<PART>_r<r>.json
Les donnees de 3C sont ouvertes en LECTURE SEULE.
"""
from commun6 import *
from b_mesures import defauts_ordre
import sys, time
import v3_core as core, v5_final as v5
from scipy.optimize import least_squares

ST_P5 = np.array([[.01, .03, 8., .02], [.001, .06, 9., .01]])
# Budget d'evaluations. 3C en fixait 55, non contraignant pour son probleme (mediane 9, soit 16 % du
# budget). Avec le terme d'ordre le probleme est plus dur : mediane 43 sur DEV et 15 sujets sur 77
# atteignaient la limite, donc etaient rejetes par le filtre status > 0 de 3C et bascules sur les valeurs
# de population - qui sont inertes, ce qui aurait biaise le verdict vers le NO-GO. Le budget est porte a
# 300 pour qu'il redevienne aussi peu contraignant qu'en 3C. Le filtre d'acceptation de 3C est inchange.
NFEV = 300
K = core.K
HI = HK - 1
PARTS = ('TRAIN', 'DEV', 'VALIDATION')


def _pop():
    p = verrou_3b('PARAMETRES_POPULATION_LOCK')
    return np.array([p[q] for q in NOMS])


def departs():
    """Trois departs : population de 3B, puis deux departs de P5. Identique a 3C."""
    return np.vstack([_pop(), ST_P5])


def _ajuste(comp, x, y, s0, basal, marge, w):
    """least_squares en espace log sur les quatre parametres, residus de donnees puis d'ordre."""
    lo, up = np.log(BORNES).T
    th0 = np.array(s0, float)

    def pred(t):
        q = v5.coefficients(comp, t[:3], t[3])
        return v5.prior_and_sensor(x, q, K.tauC)[1][:, HI]

    def res(v):
        t = np.exp(v)
        rd = ((pred(t) - y) / np.maximum(y, 2.2)).ravel()
        ro = w * defauts_ordre(t, basal, marge) / marge
        return np.concatenate((rd, ro))

    q = least_squares(res, np.clip(np.log(th0), lo + 1e-12, up - 1e-12), bounds=(lo, up),
                      loss='huber', f_scale=.15, max_nfev=NFEV, ftol=1e-9, gtol=1e-8, xtol=1e-9)
    nd = y.size
    return (float(q.cost / len(q.fun)), np.exp(q.x), int(q.nfev), int(q.status),
            float(np.sum(q.fun[:nd] ** 2) / nd), float(np.sum(q.fun[nd:] ** 2)))


def un_sujet(x, u, y, basal, marge, rapport):
    comp = v5.quadrature_components(x, u, K)
    w = float(np.sqrt(rapport * y.size / 12.))
    F = []
    for s0 in departs():
        try:
            F.append(_ajuste(comp, x, y, s0, basal, marge, w))
        except Exception:                                   # noqa: BLE001 - on marque, on n arrete pas
            F.append((float('inf'), np.array(s0, float), 0, -9, float('nan'), float('nan')))
    ok = [f for f in F if np.isfinite(f[0]) and f[3] > 0 and np.isfinite(f[1]).all()]
    if not ok:
        return dict(theta=_pop().tolist(), cout=float('nan'), nfev=0, status=-9, repli=True,
                    cout_donnees=float('nan'), cout_ordre=float('nan'))
    a, b, c, d, cd, co = min(ok, key=lambda f: f[0])
    return dict(theta=[float(q) for q in b], cout=a, nfev=c, status=d, repli=False,
                cout_donnees=cd, cout_ordre=co)


if __name__ == '__main__':
    rapport = float(sys.argv[1])
    p = verifier('PROTOCOLE_6_PHASE1')
    marge = float(p['contrainte']['marge_mmol_par_L'])
    assert rapport in p['poids']['rapports'], f'rapport {rapport} non declare dans le verrou'
    parts = (sys.argv[2],) if len(sys.argv) > 2 else PARTS
    tag = f'r{rapport:g}'
    for part in parts:
        d3 = cal_3c(part)
        ch = lambda q: np.array(np.load(d3 / f'{q}.npy', mmap_mode='r'))
        pat = ch('pat'); X = np.column_stack((ch('gp0').astype(float), ch('z').astype(float),
                                              ch('g0').astype(float)))
        u = ch('u').astype(float); y = ch('y').astype(float)
        mt = pd.read_pickle(d3 / 'patients.pkl')
        bas = mt.basal_median_U_par_min.to_numpy(float)
        kp = int(pat.max()) + 1
        assert kp == len(mt), 'nombre de sujets incoherent'
        t0 = time.perf_counter(); R = []; t20 = None
        for q in range(kp):
            i = pat == q
            R.append(un_sujet(X[i], u[i], y[i], bas[q], marge, rapport))
            if q == 19:
                t20 = time.perf_counter() - t0
                print(f'{part} : 20 sujets en {t20:.1f} s -> {kp} estimes a {t20 / 20 * kp / 60:.1f} min',
                      flush=True)
        th = np.array([r['theta'] for r in R], float)
        dd = D / tag / (part + '_CAL'); dd.mkdir(parents=True, exist_ok=True)
        np.save(dd / 'theta_ORDRE.npy', th)
        sec = time.perf_counter() - t0
        out = dict(date=maintenant(), partition=part, rapport_poids=rapport, marge=marge, sujets=kp,
                   origines=int(len(pat)), secondes=round(sec, 1),
                   replis=int(sum(r['repli'] for r in R)),
                   part_a_la_borne={NOMS[j]: round(float(a_la_borne(th, j).mean()), 4) for j in range(4)},
                   quantiles={NOMS[j]: [round(float(v), 6) for v in
                                        np.percentile(th[:, j], [0, 25, 50, 75, 100])] for j in range(4)},
                   cout_median=round(float(np.nanmedian([r['cout'] for r in R])), 8),
                   cout_donnees_median=round(float(np.nanmedian([r['cout_donnees'] for r in R])), 8),
                   cout_ordre_median=round(float(np.nanmedian([r['cout_ordre'] for r in R])), 8),
                   nfev_median=int(np.median([r['nfev'] for r in R])))
        ecrire(S / f'CALIBRATION_ORDRE_{part}_{tag}.json', out)
        pd.DataFrame([dict(partition=part, indice=q, rapport=rapport,
                           **{NOMS[j]: R[q]['theta'][j] for j in range(4)},
                           cout=R[q]['cout'], cout_donnees=R[q]['cout_donnees'],
                           cout_ordre=R[q]['cout_ordre'], nfev=R[q]['nfev'], status=R[q]['status'],
                           repli=R[q]['repli']) for q in range(kp)]).to_csv(
            D / f'CALIBRATION_ORDRE_{part}_{tag}.csv', index=False, encoding='utf-8-sig')
        print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
