"""(a) Ordre de quadrature, pas fixe de 5 minutes, horizon 120 minutes.

- erreur de quadrature : ecart a l'ordre 20 (coefficients a, b, c, puis prior) ;
- erreur totale : ecart du prior a DOP853 ;
- ode_prior d'origine (sortie float32) et copie float64.
"""
from commun4a import *
from concurrent.futures import ProcessPoolExecutor
import time
T = np.arange(0, 125, 5.)
ORDRES = list(range(1, 9))          # GL1 ajoute pour montrer ou la quadrature commence a compter


def un(a):
    nom, s = a; k, th, z, u, g0 = s['k'], s['theta'], s['z'][None], np.array([s['u']]), s['g0']
    ref = reference(T, g0, s['z'], s['u'], th, k)
    q20 = factors(z, u, k, th, 24, 20); p20 = ode_prior64(np.array([g0]), q20)[0]
    L = []
    for o in ORDRES:
        q = factors(z, u, k, th, 24, o); p = ode_prior64(np.array([g0]), q)[0]
        p32 = ode_prior(np.array([g0]), q)[0].astype(float)
        L.append(dict(cas=nom, ordre=o, coef=abs(q - q20).max(), coef_vs_GL8=abs(q - factors(z, u, k, th, 24, 8)).max(),
                      quad_prior=abs(p - p20).max(), total=abs(p - ref[:, 0]).max(),
                      total_float32=abs(p32 - ref[:, 0]).max(), arrondi32=abs(p32 - p).max(),
                      total_120=abs(p - ref[:, 0])[-1]))
    return L


if __name__ == '__main__':
    cas = list(scenarios().items()) + [(f'panel_{j}', s) for j, s in enumerate(panel(300))]
    with ProcessPoolExecutor(16) as ex:
        D = pd.DataFrame([r for L in ex.map(un, cas, chunksize=4) for r in L])
    D.to_csv(S / 'A_QUADRATURE.csv', index=False)
    P = D[D.cas.str.startswith('panel')]
    res = {}
    for nom, g in list(D[~D.cas.str.startswith('panel')].groupby('cas', sort=False)):
        res[nom] = g.drop(columns='cas').set_index('ordre').to_dict('index')
    q = P.groupby('ordre')[['coef', 'coef_vs_GL8', 'quad_prior', 'total', 'total_float32', 'arrondi32']]
    res['panel_300_mediane'] = q.median().to_dict('index'); res['panel_300_max'] = q.max().to_dict('index')
    # cout : factors seul, 1000 origines, minimum de 30 repetitions
    s = scenarios()['controle_g3']; z = np.repeat(s['z'][None], 1000, 0); u = np.full(1000, s['u']); tps = {}
    for o in ORDRES:
        v = []
        for _ in range(30):
            t = time.perf_counter(); factors(z, u, s['k'], s['theta'], 24, o); v.append(time.perf_counter() - t)
        tps[o] = 1e3 * min(v)
    res['temps_ms_factors_1000_origines'] = tps
    res['lecture'] = dict(ratio_total_sur_quad_GL2_max=res['panel_300_max'][2]['total'] / res['panel_300_max'][2]['quad_prior'],
                          part_panel_total_sous_1p24e_4=float((P[P.ordre == 5].total <= 1.24e-4).mean()),
                          quantiles_total_GL5=dict(zip(['q05', 'q25', 'q50', 'q75', 'q95', 'max'],
                                                       np.percentile(P[P.ordre == 5].total, [5, 25, 50, 75, 95, 100]))))
    ecrire('A_QUADRATURE.json', res)
    pd.set_option('display.width', 200)
    print(D[~D.cas.str.startswith('panel')].to_string(float_format='%.3g'))
    print(q.median().to_string(float_format='%.3g')); print(q.max().to_string(float_format='%.3g'))
    print(tps, res['lecture'])
