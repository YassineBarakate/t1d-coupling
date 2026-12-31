"""Calibration causale par patient. python b_calibration.py TRAIN|DEV|VALIDATION

Objectif I0 de P5 (least_squares, Huber 0,15 sur l'erreur relative, 7 horizons), sur les SEULES
origines de la fenetre des 14 premiers jours valides du patient (dossier <PART>_CAL).
Bornes de P5. Trois departs, dont les valeurs de population de 3B.

Deux jeux par patient :
  - PCAL : kappa_I, kappa_M, Gref, SG libres.
  - M    : kappa_I = kappa_M = 0 (prior de moyenne seule), Gref et SG libres.
Echec ou non-convergence : bascule sur les valeurs de population de 3B, patient marque.
Ecrit sorties\\CALIBRATION_<PART>.json et donnees_privees\\<PART>_CAL\\theta.npy.
"""
from commun import *
import sys, time
import v3_core as core, v5_final as v5
from scipy.optimize import least_squares

NOMS = ('kappa_I', 'kappa_M', 'Gref', 'SG')
B = np.array([[1e-4, 1], [1e-4, .3], [2., 60.], [.002, .04]])
ST_P5 = np.array([[.01, .03, 8., .02], [.001, .06, 9., .01]])
K = core.K
NFEV = 55                       # SEULE chose que ce dossier fait varier : 55 puis 300
HI = HK - 1


def _pop():
    p = verrou_3b('PARAMETRES_POPULATION_LOCK')
    return np.array([p['kappa_I'], p['kappa_M'], p['Gref'], p['SG']])


def departs():
    """Trois departs : population de 3B, puis deux departs de P5."""
    return np.vstack([_pop(), ST_P5])


def _ajuste(comp, x, y, s0, libres):
    """least_squares en espace log sur les parametres libres ; les autres restent a leur valeur."""
    lo, up = np.log(B).T
    th0 = np.array(s0, float)

    def plein(v):
        t = th0.copy()
        t[libres] = np.exp(v)
        return t

    def pred(t):
        q = v5.coefficients(comp, t[:3], t[3])
        return v5.prior_and_sensor(x, q, K.tauC)[1][:, HI]

    res = lambda v: ((pred(plein(v)) - y) / np.maximum(y, 2.2)).ravel()
    q = least_squares(res, np.clip(np.log(th0[libres]), lo[libres] + 1e-12, up[libres] - 1e-12),
                      bounds=(lo[libres], up[libres]), loss='huber', f_scale=.15,
                      max_nfev=NFEV, ftol=1e-9, gtol=1e-8, xtol=1e-9)
    return float(q.cost / len(q.fun)), plein(q.x), int(q.nfev), int(q.status)


def un_patient(x, u, y, jeu):
    """jeu='PCAL' (4 libres) ou 'M' (kappa_I=kappa_M=0, Gref et SG libres)."""
    comp = v5.quadrature_components(x, u, K)
    libres = [0, 1, 2, 3] if jeu == 'PCAL' else [2, 3]
    F = []
    for s0 in departs():
        s = s0.copy()
        if jeu == 'M':
            s[:2] = 0.
            comp0 = (comp[0] * 0., comp[1] * 0., comp[2])     # pas de terme insuline ; repas annule par km=0
        else:
            comp0 = comp
        try:
            F.append(_ajuste(comp0, x, y, s, libres))
        except Exception as e:                                  # noqa: BLE001 - on marque, on n'arrete pas
            F.append((float('inf'), s, 0, -9))
    ok = [f for f in F if np.isfinite(f[0]) and f[3] > 0 and np.isfinite(f[1]).all()]
    if not ok:
        p = _pop()
        if jeu == 'M':
            p = np.array([0., 0., p[2], p[3]])
        return dict(theta=p.tolist(), cout=float('nan'), nfev=0, status=-9, repli=True,
                    essais=[[float(a), [float(v) for v in b], c, d] for a, b, c, d in F])
    a, b, c, d = min(ok, key=lambda f: f[0])
    if jeu == 'M':
        b = np.array([0., 0., b[2], b[3]])
    return dict(theta=[float(v) for v in b], cout=a, nfev=c, status=d, repli=False,
                essais=[[float(q[0]), [float(v) for v in q[1]], q[2], q[3]] for q in F])


if __name__ == '__main__':
    part = sys.argv[1]
    d = D / (part + '_CAL')
    ch = lambda q: np.load(d / f'{q}.npy', mmap_mode='r')
    pat = np.array(ch('pat')); gp0 = np.array(ch('gp0'), float); z = np.array(ch('z'), float)
    u = np.array(ch('u'), float); g0 = np.array(ch('g0'), float); y = np.array(ch('y'), float)
    mt = pd.read_pickle(d / 'patients.pkl')
    kp = int(pat.max()) + 1
    X = np.column_stack((gp0, z, g0))
    t0 = time.perf_counter(); R = {'PCAL': [], 'M': []}; t20 = None
    for p in range(kp):
        i = pat == p
        for jeu in ('PCAL', 'M'):
            R[jeu].append(un_patient(X[i], u[i], y[i], jeu))
        if p == 19:
            t20 = time.perf_counter() - t0
            print(f'20 patients en {t20:.1f} s -> {kp} patients estimes a {t20 / 20 * kp / 60:.1f} min',
                  flush=True)
    th = {jeu: np.array([r['theta'] for r in R[jeu]], float) for jeu in R}
    for jeu in th:
        np.save(d / f'theta_{jeu}.npy', th[jeu])
    sec = time.perf_counter() - t0
    libres = {'PCAL': [0, 1, 2, 3], 'M': [2, 3]}          # kappa_I et kappa_M sont FIXES a 0 pour M
    bornes = {jeu: [NOMS[q] for q in libres[jeu]
                    if np.mean((th[jeu][:, q] <= B[q, 0] * 1.01) | (th[jeu][:, q] >= B[q, 1] * .99)) > 0]
              for jeu in th}
    out = dict(date=maintenant(), partition=part, patients=kp, origines=int(len(pat)),
               fenetre_jours_valides=JOURS_CAL, bornes=dict(zip(NOMS, B.tolist())),
               departs=departs().tolist(), secondes=round(sec, 1), secondes_20_patients=round(t20 or 0, 1),
               replis={jeu: int(sum(r['repli'] for r in R[jeu])) for jeu in R},
               part_a_la_borne={jeu: {NOMS[q]: round(float(np.mean((th[jeu][:, q] <= B[q, 0] * 1.01) |
                                                                   (th[jeu][:, q] >= B[q, 1] * .99))), 4)
                                      for q in ([0, 1, 2, 3] if jeu == 'PCAL' else [2, 3])} for jeu in th},
               parametres_a_la_borne=bornes,
               quantiles={jeu: {NOMS[q]: [round(float(v), 6) for v in
                                          np.percentile(th[jeu][:, q], [0, 25, 50, 75, 100])]
                                for q in ([0, 1, 2, 3] if jeu == 'PCAL' else [2, 3])} for jeu in th},
               population_3B=_pop().tolist(),
               cout_median={jeu: round(float(np.nanmedian([r['cout'] for r in R[jeu]])), 8) for jeu in R},
               jours_valides_median=int(mt.jours_valides.median()),
               jfin_median=int(mt.jfin.median()))
    (S / f'CALIBRATION_{part}.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    pd.DataFrame([dict(partition=part, indice=p, jeu=jeu, **{NOMS[q]: R[jeu][p]['theta'][q] for q in range(4)},
                       cout=R[jeu][p]['cout'], nfev=R[jeu][p]['nfev'], status=R[jeu][p]['status'],
                       repli=R[jeu][p]['repli'])
                  for jeu in R for p in range(kp)]).to_csv(S / f'CALIBRATION_{part}.csv', index=False,
                                                           encoding='utf-8-sig')
    print(json.dumps({k: v for k, v in out.items() if k != 'departs'}, ensure_ascii=False, indent=1))
