"""(d) Forme faible (`rolled`) contre collocation, sur trajectoires exactes DOP853.

Residus compares, tous ramenes a un taux moyen en mmol/L/min :
  faible_n   : rolled(...)/(n h), n pas ;
  avant      : (G[j+1]-G[j])/h - F(t_j, G_j)          collocation ponctuelle, difference avant ;
  centre     : (G[j+1]-G[j-1])/(2h) - F(t_j, G_j)     collocation ponctuelle, difference centree ;
  trapeze_n  : moyenne sur n pas de (G[j+1]-G[j])/h - (F_j + F_{j+1})/2.
trapeze_n est un temoin : il moyenne une collocation sur la meme fenetre, sans quadrature integrale.
"""
from commun4a import *
from concurrent.futures import ProcessPoolExecutor
LARG = [1, 3, 6, 12, 24]; SIG = .1; NB = 400


def residus(G, s, th, h, q):
    """G : (m, n+1). Dictionnaire de residus ; q = coefficients pour th."""
    n = G.shape[1] - 1; k, u = s['k'], s['u']; P, g = core.operators(k, h)
    Z = np.empty((n + 1, 6)); Z[0] = s['z']
    for j in range(n):
        Z[j + 1] = P @ Z[j] + g * u
    F = -(k.SG + th[0] * Z[:, 3]) * G + k.SG * th[2] + th[1] * Z[:, 5] / k.tauG
    d = np.diff(G, axis=1) / h; R = {}
    lar = [w for w in LARG if w <= n]
    for w, r in zip(lar, rolled(G, np.repeat(q, len(G), 0), lar)):
        R[f'faible_{w}'] = r / (w * h)
    R['avant'] = d - F[:, :-1]
    R['centre'] = (G[:, 2:] - G[:, :-2]) / (2 * h) - F[:, 1:-1]
    t = d - (F[:, 1:] + F[:, :-1]) / 2; c = np.c_[np.zeros(len(G)), np.cumsum(t, 1)]
    for w in lar:
        R[f'trapeze_{w}'] = (c[:, w:] - c[:, :-w]) / w
    return R


def un(a):
    j, s = a; rng = np.random.default_rng([GRAINE, j]); L = []; rms = lambda v: float(np.sqrt(np.mean(v ** 2)))
    fin = reference(np.arange(0, 120.1, 1.25), s['g0'], s['z'], s['u'], s['theta'], s['k'])[:, 0]
    for h in (20., 10., 5., 2.5, 1.25):
        G = fin[::int(h / 1.25)][None]; n = G.shape[1] - 1
        z, u = s['z'][None], np.array([s['u']])
        q = factors_h(z, u, s['k'], s['theta'], h, n, 8)
        for m, v in residus(G, s, s['theta'], h, q).items():
            L.append(dict(j=j, h=h, methode=m, quoi='exact', rms=rms(v), max=float(abs(v).max())))
        if h == 5.:
            B = G + rng.normal(0, SIG, (NB, n + 1)); base = residus(G, s, s['theta'], h, q)
            for m, v in residus(B, s, s['theta'], h, q).items():
                L.append(dict(j=j, h=h, methode=m, quoi='bruit', rms=rms(v - base[m]), max=np.nan))
            for nom, i in (('kappa_I', 0), ('kappa_M', 1)):
                th = s['theta'].copy(); th[i] *= 1.5; qp = factors_h(z, u, s['k'], th, h, n, 8)
                for m, v in residus(G, s, th, h, qp).items():
                    L.append(dict(j=j, h=h, methode=m, quoi='modele_' + nom, rms=rms(v), max=np.nan))
    return L


if __name__ == '__main__':
    cas = list(enumerate(list(scenarios().values()) + panel(100, GRAINE + 4)))
    with ProcessPoolExecutor(16) as ex:
        D = pd.DataFrame([r for L in ex.map(un, cas, chunksize=2) for r in L])
    D.to_csv(S / 'D_FAIBLE.csv', index=False)
    E = D[(D.quoi == 'exact') & (D.h == 5)]; nomin = E[E.j < 4]; pan = E[E.j >= 4]
    PH = lambda m: 5. * int(m.split('_')[1]) if m.startswith('faible') else np.nan
    amp = pd.DataFrame([dict(methode=m, taux_rms_med=g.rms.median(), taux_max=g['max'].max(),
                             brut_max_med=g['max'].median() * PH(m), brut_max_max=g['max'].max() * PH(m),
                             nommes_brut_max=nomin[nomin.methode == m]['max'].max() * PH(m))
                        for m, g in pan.groupby('methode', sort=False)])
    noms = list(scenarios()); par_cas = nomin[nomin.methode.str.startswith('faible')].copy()
    par_cas['cas'] = [noms[j] for j in par_cas.j]; par_cas['brut_max'] = [a * PH(m) for a, m in zip(par_cas['max'], par_cas.methode)]
    conv = {}
    X = D[(D.quoi == 'exact') & (D.j >= 4)]
    for m in ('faible_1', 'avant', 'centre', 'trapeze_1'):
        e = X[X.methode == m].groupby('h').rms.median().loc[[20., 10., 5., 2.5, 1.25]]
        lo, p = ordre(e.index, e.to_numpy()); conv[m] = dict(erreurs=e.to_dict(), ordres_locaux=lo.tolist(), p=p)
    # rapport signal/bruit : mediane des rapports par cas (panel)
    piv = D[(D.h == 5) & (D.j >= 4)].pivot(index=['j', 'methode'], columns='quoi', values='rms').reset_index()
    for p in ('kappa_I', 'kappa_M'):
        piv['SB_' + p] = piv['modele_' + p] / piv.bruit
    piv['disc_sur_bruit'] = piv.exact / piv.bruit
    sb = piv.groupby('methode', sort=False)[['bruit', 'exact', 'disc_sur_bruit', 'SB_kappa_I', 'SB_kappa_M']].median()
    sb = sb.loc[[m for m in amp.methode]]
    sb['bruit_theorique_telescopage'] = [np.sqrt(2) * SIG / PH(m) if m.startswith('faible') else np.nan for m in sb.index]
    ecrire('D_FAIBLE.json', dict(sigma=SIG, amplitude=amp.set_index('methode').to_dict('index'), convergence=conv,
                                 bruit_modele=sb.to_dict('index'),
                                 cas_nommes_brut_max={c: g.set_index('methode').brut_max.to_dict() for c, g in par_cas.groupby('cas')}))
    print(amp.to_string(float_format='%.3g')); print(json.dumps(conv, indent=0)); print(sb.to_string(float_format='%.3g'))
    print(par_cas.pivot(index='cas', columns='methode', values='brut_max').to_string(float_format='%.3g'))
    plt = style(); fig, ax = plt.subplots(1, 2, figsize=(8.4, 3.4))
    for m, l in (('faible_1', 'forme faible, 1 pas'), ('avant', 'collocation, différence avant'),
                 ('centre', 'collocation, différence centrée'), ('trapeze_1', 'collocation trapèze, 1 pas')):
        ax[0].loglog(list(conv[m]['erreurs']), list(conv[m]['erreurs'].values()), 'o-', ms=3.5, lw=1.2, label=l)
    ax[0].set_xticks([20, 10, 5, 2.5, 1.25], ['20', '10', '5', '2.5', '1.25']); ax[0].minorticks_off()
    ax[0].set_xlabel('pas h (min)'); ax[0].set_ylabel('résidu RMS (mmol/L/min)'); ax[0].legend(fontsize=7, frameon=False)
    ax[0].set_title('Trajectoires exactes')
    for pre, l, st in (('faible', 'forme faible', 'o-'), ('trapeze', 'trapèze moyenné', 'x:')):
        ax[1].loglog(LARG, [sb.loc[f'{pre}_{w}', 'bruit'] for w in LARG], st, ms=6 if st == 'x:' else 3.5, lw=1.2, label=f'bruit, {l}')
        ax[1].loglog(LARG, [sb.loc[f'{pre}_{w}', 'exact'] for w in LARG], 's--', ms=3, lw=1, label=f'discrétisation, {l}')
    ax[1].axhline(sb.loc['avant', 'bruit'], color='#5b6470', lw=.9, ls=':', label='bruit, différence avant')
    ax[1].set_xticks(LARG, LARG); ax[1].minorticks_off(); ax[1].set_xlabel('largeur de fenêtre (pas de 5 min)')
    ax[1].legend(fontsize=6.5, frameon=False); ax[1].set_title('Effet de la largeur, bruit 0,1 mmol/L')
    fig.savefig(FIG / 'd_forme_faible.png')
