"""Recalibrage sous contrainte d'ordre, SG FIXE. python c_calibrer_sg_fixe.py <rapport> [partition]

Repris mot pour mot de l'etape 6 (`c_calibrer_ordre.py`), une seule chose changee : `SG` est fixe a
0,02 min^-1, la valeur par defaut de `Kinetics` employee par tout le code de reference, et retire du
vecteur estime. Seuls kappa_I, kappa_M et Gref sont calibres, avec leurs bornes de P5 inchangees.

Tout le reste est identique et verifiable ligne a ligne contre l'original : les douze charnieres, la
marge, la mise a l'echelle w = sqrt(r * n_donnees / 12), la perte de Huber, f_scale, les tolerances,
max_nfev = 300, le filtre d'acceptation `status > 0`, et les trois departs - dont les trois premieres
composantes seulement sont reprises, la quatrieme etant desormais imposee.

AUCUNE valeur cible n'est fournie a l'optimiseur. La charniere ne dit que << plus doit donner plus,
d'au moins la marge >>. La valeur imposee a SG n'est pas une cible d'amplitude : c'est une cinetique
fixee, du meme genre que ke, p2, tauI, tauG et tauC, qui le sont deja toutes.

Le theta ecrit garde QUATRE composantes, la quatrieme valant 0,02 pour tous les sujets, afin que le
chemin de mesure de l'etape 6 s'applique sans la moindre modification.

Ecrit donnees_privees\\r<rapport>\\<PART>_CAL\\theta_SGFIXE.npy et
sorties\\CALIBRATION_SGFIXE_<PART>_r<r>.json. Les donnees de 3C sont ouvertes en LECTURE SEULE.
"""
from commun6b import *
from b_mesures import defauts_ordre
import sys, time
import v3_core as core, v5_final as v5
from scipy.optimize import least_squares

# Les trois departs de l'etape 6, tronques aux parametres estimes.
ST_P5 = np.array([[.01, .03, 8., .02], [.001, .06, 9., .01]])
NFEV = 300                      # budget corrige de la phase 1, conserve
K = core.K
HI = HK - 1


def _pop():
    p = verrou_3b('PARAMETRES_POPULATION_LOCK')
    return np.array([p[q] for q in NOMS])


def departs():
    """Memes trois departs qu'a l'etape 6 ; seules les composantes estimees servent."""
    return np.vstack([_pop(), ST_P5])


def complet(t3):
    """Reconstruit le vecteur a quatre composantes, SG impose."""
    return np.array([t3[0], t3[1], t3[2], SG_FIXE], float)


def _ajuste(comp, x, y, s0, basal, marge, w):
    """least_squares en espace log sur les TROIS parametres estimes ; SG reste a SG_FIXE."""
    B3p = BORNES[list(ESTIMES)]
    lo, up = np.log(B3p).T
    th0 = np.array(s0, float)[list(ESTIMES)]

    def pred(t4):
        q = v5.coefficients(comp, t4[:3], t4[3])
        return v5.prior_and_sensor(x, q, K.tauC)[1][:, HI]

    def res(v):
        t4 = complet(np.exp(v))
        rd = ((pred(t4) - y) / np.maximum(y, 2.2)).ravel()
        ro = w * defauts_ordre(t4, basal, marge) / marge
        return np.concatenate((rd, ro))

    q = least_squares(res, np.clip(np.log(th0), lo + 1e-12, up - 1e-12), bounds=(lo, up),
                      loss='huber', f_scale=.15, max_nfev=NFEV, ftol=1e-9, gtol=1e-8, xtol=1e-9)
    nd = y.size
    return (float(q.cost / len(q.fun)), complet(np.exp(q.x)), int(q.nfev), int(q.status),
            float(np.sum(q.fun[:nd] ** 2) / nd), float(np.sum(q.fun[nd:] ** 2)))


def un_sujet(x, u, y, basal, marge, rapport):
    comp = v5.quadrature_components(x, u, K)
    w = float(np.sqrt(rapport * y.size / 12.))
    F = []
    for s0 in departs():
        try:
            F.append(_ajuste(comp, x, y, s0, basal, marge, w))
        except Exception:                                   # noqa: BLE001 - on marque, on n arrete pas
            F.append((float('inf'), complet(np.array(s0, float)), 0, -9, float('nan'), float('nan')))
    ok = [f for f in F if np.isfinite(f[0]) and f[3] > 0 and np.isfinite(f[1]).all()]
    if not ok:
        return dict(theta=complet(_pop()).tolist(), cout=float('nan'), nfev=0, status=-9, repli=True,
                    cout_donnees=float('nan'), cout_ordre=float('nan'))
    a, b, c, d, cd, co = min(ok, key=lambda f: f[0])
    return dict(theta=[float(q) for q in b], cout=a, nfev=c, status=d, repli=False,
                cout_donnees=cd, cout_ordre=co)


if __name__ == '__main__':
    rapport = float(sys.argv[1])
    p = verifier_6b('PROTOCOLE_6B')
    marge = float(p['contrainte']['marge_mmol_par_L'])
    assert rapport in p['poids']['rapports'], f'rapport {rapport} non declare dans le verrou'
    assert abs(float(p['contrainte']['SG_fixe']) - SG_FIXE) < 1e-15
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
        t0 = time.perf_counter(); R = []
        for q in range(kp):
            i = pat == q
            R.append(un_sujet(X[i], u[i], y[i], bas[q], marge, rapport))
            if q == 19:
                t20 = time.perf_counter() - t0
                print(f'{part} : 20 sujets en {t20:.1f} s -> {kp} estimes a {t20 / 20 * kp / 60:.1f} min',
                      flush=True)
        th = np.array([r['theta'] for r in R], float)
        assert np.allclose(th[:, 3], SG_FIXE), 'SG n est pas reste fixe'
        dd = D / tag / (part + '_CAL'); dd.mkdir(parents=True, exist_ok=True)
        np.save(dd / 'theta_SGFIXE.npy', th)
        sec = time.perf_counter() - t0
        out = dict(date=maintenant(), partition=part, rapport_poids=rapport, marge=marge,
                   SG_fixe=SG_FIXE, parametres_estimes=[NOMS[q] for q in ESTIMES], sujets=kp,
                   origines=int(len(pat)), secondes=round(sec, 1),
                   replis=int(sum(r['repli'] for r in R)),
                   part_a_la_borne={NOMS[j]: round(float(a_la_borne(th, j).mean()), 4)
                                    for j in ESTIMES},
                   quantiles={NOMS[j]: [round(float(v), 6) for v in
                                        np.percentile(th[:, j], [0, 25, 50, 75, 100])]
                              for j in ESTIMES},
                   cout_median=round(float(np.nanmedian([r['cout'] for r in R])), 8),
                   cout_donnees_median=round(float(np.nanmedian([r['cout_donnees'] for r in R])), 8),
                   cout_ordre_median=round(float(np.nanmedian([r['cout_ordre'] for r in R])), 8),
                   nfev_median=int(np.median([r['nfev'] for r in R])),
                   nfev_q90=int(np.percentile([r['nfev'] for r in R], 90)),
                   nfev_au_budget=int(sum(r['nfev'] >= NFEV for r in R)), budget_nfev=NFEV)
        ecrire(S / f'CALIBRATION_SGFIXE_{part}_{tag}.json', out)
        pd.DataFrame([dict(partition=part, indice=q, rapport=rapport,
                           **{NOMS[j]: R[q]['theta'][j] for j in range(4)},
                           cout=R[q]['cout'], cout_donnees=R[q]['cout_donnees'],
                           cout_ordre=R[q]['cout_ordre'], nfev=R[q]['nfev'], status=R[q]['status'],
                           repli=R[q]['repli']) for q in range(kp)]).to_csv(
            D / f'CALIBRATION_SGFIXE_{part}_{tag}.csv', index=False, encoding='utf-8-sig')
        print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
