"""(c) Operateur capteur (A, rho) contre DOP853, tauC de 5 a 20 min, horizons de 5 a 120 min.

i)  Gp affine par morceaux (noeuds aleatoires, 4 a 16 mmol/L) : l'exactitude annoncee.
ii) Gp exact du systeme aux noeuds, non affine entre les noeuds : erreur d'interpolation seule.
Le cas i) est integre intervalle par intervalle (la derivee de Gp saute aux noeuds).
"""
from commun4a import *
from concurrent.futures import ProcessPoolExecutor
from scipy.integrate import solve_ivp
TAUS = [5., 6.5, 8.2237, 10., 13., 16., 20.]
T = np.arange(0, 125, 5.)


def affine(a):
    tau, graine, rtol, atol = a; rng = np.random.default_rng(graine)
    g = rng.uniform(4, 16, 25); y0 = rng.uniform(4, 16); k = replace(K, tauC=tau)
    A, rho = sensor_matrix(k, 24); op = g @ A + y0 * rho; y = y0; v = []
    for j in range(24):
        r = solve_ivp(lambda t, x: (g[j] + (g[j + 1] - g[j]) * t / 5 - x) / tau, (0, 5), [y], method='DOP853',
                      rtol=rtol, atol=atol)
        y = r.y[0, -1]; v.append(y)
    return tau, rtol, np.abs(op - np.array(v))


def reel(a):
    tau, s = a; k = replace(s['k'], tauC=tau)
    ref = reference(T, s['g0'], s['z'], s['u'], s['theta'], k)
    A, rho = sensor_matrix(k, 24)
    return tau, np.abs(ref[:, 0] @ A + s['g0'] * rho - ref[1:, 7])


if __name__ == '__main__':
    HK = H // 5 - 1; L = []
    pan = panel(60, GRAINE + 3)
    with ProcessPoolExecutor(16) as ex:
        AF = list(ex.map(affine, [(t, GRAINE + i, r, a) for t in TAUS for i in range(100)
                                  for r, a in ((1e-11, 1e-12), (1e-13, 1e-14))], chunksize=20))
        RE = list(ex.map(reel, [(t, s) for t in TAUS for s in pan], chunksize=8))
    for t in TAUS:
        for r in (1e-11, 1e-13):
            e = np.array([x[2] for x in AF if x[0] == t and x[1] == r])
            L += [dict(test='affine', tauC=t, rtol=r, horizon=int(H[i]), max=e[:, j].max(), mediane=np.median(e[:, j]))
                  for i, j in enumerate(HK)]
        e = np.array([x[1] for x in RE if x[0] == t])
        L += [dict(test='Gp_reel', tauC=t, rtol=1e-11, horizon=int(H[i]), max=e[:, j].max(), mediane=np.median(e[:, j]))
              for i, j in enumerate(HK)]
    D = pd.DataFrame(L); D.to_csv(S / 'C_CAPTEUR.csv', index=False)
    som = max(float(abs(A.sum(0) + r - 1).max()) for A, r in (sensor_matrix(replace(K, tauC=t), 24) for t in TAUS))
    mini = min(float(A[A != 0].min()) for A, _ in (sensor_matrix(replace(K, tauC=t), 24) for t in TAUS))
    res = dict(affine_max_rtol1e11=D[(D.test == 'affine') & (D.rtol == 1e-11)]['max'].max(),
               affine_max_rtol1e13=D[(D.test == 'affine') & (D.rtol == 1e-13)]['max'].max(),
               affine_max_tauC_nominal=D[(D.test == 'affine') & (D.rtol == 1e-11) & (D.tauC == 8.2237)]['max'].max(),
               reel_max=D[D.test == 'Gp_reel']['max'].max(), reel_mediane=float(D[D.test == 'Gp_reel'].mediane.median()),
               ecart_somme_poids_1=som, plus_petit_poids_non_nul=mini)
    ecrire('C_CAPTEUR.json', res); print(json.dumps(res, indent=1))
    for test, r in (('affine', 1e-11), ('affine', 1e-13), ('Gp_reel', 1e-11)):
        print(test, r); print(D[(D.test == test) & (D.rtol == r)].pivot(index='tauC', columns='horizon', values='max').to_string(float_format='%.2e'))
    plt = style(); fig, ax = plt.subplots(figsize=(5, 3.4))
    for t in (5., 8.2237, 20.):
        for test, ls in (('affine', '-'), ('Gp_reel', '--')):
            q = D[(D.test == test) & (D.rtol == 1e-11) & (D.tauC == t)]
            ax.semilogy(q.horizon, q['max'], ls, marker='o', ms=3, lw=1.1, label=f'{"affine" if test == "affine" else "Gp exact"}, tauC={t:g}')
    ax.set_xlabel('horizon (min)'); ax.set_ylabel('erreur max (mmol/L)'); ax.legend(fontsize=7, frameon=False, ncol=2)
    ax.set_title('Opérateur capteur contre DOP853'); fig.savefig(FIG / 'c_capteur.png')
