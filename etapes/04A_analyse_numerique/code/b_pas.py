"""(b) Pas de discretisation : h = 20, 10, 5, 2.5, 1.25 min, horizon 120 min.

Erreurs relevees aux noeuds communs (multiples de 20 min) pour Gp (prior) et Gs (prior puis capteur).
Un cas a evenement interieur (40 min, noeud commun a tous les pas) exerce la branche u_path/jumps.
Controle : factors_h(h=5) et sensor_matrix_h(h=5) contre les originales.
"""
from commun4a import *
from concurrent.futures import ProcessPoolExecutor
PAS = [20., 10., 5., 2.5, 1.25]
TC = np.arange(0, 121, 20.)
EVT = (40., 2., 30.)                 # minute, U, g


def un(a):
    nom, s, evt = a; k, th, u, g0 = s['k'], s['theta'], s['u'], s['g0']
    ref = reference(TC, g0, s['z'], u, th, k, events=[EVT] if evt else [])
    L = []
    for h in PAS:
        n = int(120 / h); pas = int(20 / h); kw = {}
        if evt:
            j = np.zeros((1, n, 6)); i = int(EVT[0] / h) - 1; j[0, i, 0] = EVT[1]; j[0, i, 4] = core.NU * EVT[2]
            kw = dict(u_path=np.full((1, n), u), jumps=j)
        for o in (5, 8):
            q = factors_h(s['z'][None], np.array([u]), k, th, h, n, o, **kw)
            p = ode_prior64(np.array([g0]), q)
            A, rho = sensor_matrix_h(k, n, h)
            gs = np.r_[g0, (p @ A)[0] + g0 * rho]
            L.append(dict(cas=nom, h=h, ordre_GL=o, Gp=abs(p[0, ::pas] - ref[:, 0]).max(),
                          Gs=abs(gs[::pas] - ref[:, 7]).max()))
    return L


if __name__ == '__main__':
    # reproduction a h = 5
    ec = []
    for s in list(scenarios().values()) + panel(300):
        z, u = s['z'][None], np.array([s['u']])
        ec.append(max(abs(factors(z, u, s['k'], s['theta'], 24, o) - factors_h(z, u, s['k'], s['theta'], 5., 24, o)).max()
                      for o in (2, 5, 8)))
    rng = np.random.default_rng(GRAINE); s = scenarios()['controle_g3']
    up = rng.uniform(0, .05, (3, 24)); jj = rng.uniform(0, 1, (3, 24, 6)); zz = rng.uniform(0, 5, (3, 6))
    ec2 = abs(factors(zz, up[:, 0], s['k'], s['theta'], 24, 5, up, jj)
              - factors_h(zz, up[:, 0], s['k'], s['theta'], 5., 24, 5, up, jj)).max()
    A, r = sensor_matrix(K, 24); A2, r2 = sensor_matrix_h(K, 24, 5.)
    repro = dict(factors_max=float(max(ec)), factors_u_path_jumps_max=float(ec2), sensor_max=float(max(abs(A - A2).max(), abs(r - r2).max())))

    cas = [(n, s, False) for n, s in scenarios().items()] + [('evenement_40min', scenarios()['nominal_1U_18g'], True)] + \
          [(f'panel_{j}', s, False) for j, s in enumerate(panel(300))]
    with ProcessPoolExecutor(16) as ex:
        D = pd.DataFrame([r for L in ex.map(un, cas, chunksize=4) for r in L])
    D.to_csv(S / 'B_PAS.csv', index=False)
    G5 = D[D.ordre_GL == 5]; pan = G5.cas.str.startswith('panel')
    tab = {n: g.set_index('h')[['Gp', 'Gs']] for n, g in G5[~pan].groupby('cas', sort=False)}
    tab['panel_300_mediane'] = G5[pan].groupby('h')[['Gp', 'Gs']].median().loc[PAS]
    tab['panel_300_max'] = G5[pan].groupby('h')[['Gp', 'Gs']].max().loc[PAS]
    res = dict(reproduction_h5=repro, ecart_GL5_GL8=float(abs(
        G5[['Gp', 'Gs']].to_numpy() - D[D.ordre_GL == 8][['Gp', 'Gs']].to_numpy()).max()))
    conv = []
    for n, t in tab.items():
        res[n] = {}
        for v in ('Gp', 'Gs'):
            loc, p = ordre(PAS, t[v].to_numpy())
            res[n][v] = dict(erreurs=dict(zip(PAS, t[v].tolist())), ordres_locaux=loc.tolist(), p=p)
            conv += [dict(point='b', cas=n, sortie=v, h=h, erreur=e, ordre_local=o, p_global=p)
                     for h, e, o in zip(PAS, t[v], np.r_[np.nan, loc])]
    pp = np.array([ordre(PAS, g.Gp.to_numpy())[1] for _, g in G5[pan].groupby('cas')])
    pl = np.array([ordre(PAS, g.Gp.to_numpy())[0][-1] for _, g in G5[pan].groupby('cas')])
    res['panel_p_par_cas'] = dict(q05=np.percentile(pp, 5), q50=np.median(pp), q95=np.percentile(pp, 95),
                                  dernier_pas_q05_q50_q95=np.percentile(pl, [5, 50, 95]))
    pd.DataFrame(conv).to_csv(S / 'B_CONVERGENCE.csv', index=False)
    ecrire('B_PAS.json', res)
    print(json.dumps(repro), res['ecart_GL5_GL8'])
    print(pd.DataFrame(conv).to_string(float_format='%.4g')); print(res['panel_p_par_cas'])
    plt = style(); fig, ax = plt.subplots(1, 2, figsize=(8, 3.4), sharey=True)
    for a, v, t in zip(ax, ('Gp', 'Gs'), ('Glucose plasmatique Gp (prior)', 'Glucose capteur Gs')):
        for n in [q for q in tab if q != 'panel_300_max']:
            a.loglog(PAS, tab[n][v], 'o-', ms=3.5, lw=1.2, label=n)
        e = tab['panel_300_mediane'][v].iloc[2]
        a.loglog(PAS, e * (np.array(PAS) / 5) ** 2, 'k--', lw=.9, label='pente 2')
        a.set_title(t); a.set_xlabel('pas h (min)'); a.set_xticks(PAS, [f'{h:g}' for h in PAS]); a.minorticks_off()
    ax[0].set_ylabel('erreur max contre DOP853 (mmol/L)'); ax[1].legend(fontsize=7, frameon=False)
    fig.savefig(FIG / 'b_convergence_pas.png')
