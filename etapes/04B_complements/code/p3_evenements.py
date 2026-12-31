"""(3) Bolus et repas places a l'interieur d'un pas : ordre de convergence.

L'instant de l'evenement te est tire uniformement dans ]20 ; 60[ min, independamment de h. Traitements compares :
  precedent, suivant, proche : evenement deplace au noeud precedent, suivant ou le plus proche ;
  saut_exact : l'etat des cascades est exact aux noeuds (saut propage de te au noeud suivant), mais la quadrature
               du pas qui contient te ignore l'evenement ; compatible avec l'argument `jumps` de `factors` ;
  decoupe    : le pas est coupe en deux a te, donc te devient un noeud.
Temoin 'sur_noeud' : te = 40 min, noeud commun a tous les pas.
Erreur : maximum sur les noeuds communs (multiples de 20 min) jusqu'a 120 min, contre DOP853 coupe a te.
"""
from commun4b import *
from concurrent.futures import ProcessPoolExecutor
PAS = [20., 10., 5., 2.5, 1.25]; TC = np.arange(0, 121, 20.)
EV = {'bolus': (4., 0.), 'repas': (0., 50.), 'bolus_repas': (6., 60.)}
METH = ('precedent', 'suivant', 'proche', 'saut_exact', 'decoupe'); NT = 60


def saut(b, m): return np.array([b, 0, 0, 0, core.NU * m, 0.])


def uniforme(s, h, te, d, meth):
    n = round(120 / h); k = s['k']; j = np.zeros((1, n, 6)); x = te / h
    if meth == 'saut_exact':
        i = int(np.ceil(x - 1e-12)); j[0, i - 1] = expm(core.cascade_matrix(k) * (i * h - te)) @ saut(*d)
    else:
        i = {'precedent': np.floor(x + 1e-12), 'suivant': np.ceil(x - 1e-12), 'proche': np.floor(x + .5)}[meth]; j[0, int(i) - 1] = saut(*d)
    q = factors_h(s['z'][None], np.array([s['u']]), k, s['theta'], h, n, 5, np.full((1, n), s['u']), j)
    p = ode_prior64(np.array([s['g0']]), q); A, rho = sensor_matrix_h(k, n, h)
    g = np.r_[s['g0'], (p @ A)[0] + s['g0'] * rho]; c = round(20 / h)
    return p[0, ::c], g[::c]


def decoupe(s, h, te, d):
    k, u = s['k'], np.array([s['u']]); T = np.unique(np.r_[np.arange(0, 120 + h / 2, h), te]); T = T[np.r_[True, np.diff(T) > 1e-9]]
    z = s['z'].copy(); p = g = s['g0']; P, G = [p], [g]; ops = {}
    for a, b in zip(T[:-1], T[1:]):
        if abs(a - te) < 1e-9: z = z + saut(*d)
        dh = b - a; r = round(dh, 12)
        if r not in ops: ops[r] = core.operators(k, dh)
        q = factors_h(z[None], u, k, s['theta'], dh, 1, 5); p1 = ode_prior64(np.array([p]), q)[0, 1]
        A, rho = sensor_matrix_h(k, 1, dh); g = p * A[0, 0] + p1 * A[1, 0] + g * rho[0]; p = p1
        z = ops[r][0] @ z + ops[r][1] * s['u']
        if abs(b / 20 - round(b / 20)) < 1e-9: P.append(p); G.append(g)
    return np.array(P), np.array(G)


def un(a):
    nom, s, ev, te, temoin = a; d = EV[ev]
    R = reference(TC, s['g0'], s['z'], s['u'], s['theta'], s['k'], events=[(te, *d)]); L = []
    for h in PAS:
        for m in (('precedent',) if temoin else METH):
            p, g = decoupe(s, h, te, d) if m == 'decoupe' else uniforme(s, h, te, d, m)
            L.append(dict(cas=nom, evenement=ev, te=te, methode='sur_noeud' if temoin else m, h=h,
                          Gp=abs(p - R[:, 0]).max(), Gs=abs(g - R[:, 7]).max()))
    return L


if __name__ == '__main__':
    base = {n: scenarios()[n] for n in ('controle_g3', 'population_6U_60g', 'reactif_6U_60g')}
    for s in base.values(): s['z'] = historique(s['k'], s['u'], [(120., 3., 30.)]); s['g0'] = 9.
    base.update({f'panel_{j}': s for j, s in enumerate(panel(12, GRAINE + 20))})
    rng = np.random.default_rng(GRAINE + 21); te = rng.uniform(20, 60, NT)
    T = [(n, s, e, float(t), False) for i, (n, s) in enumerate(base.items()) for e in EV for t in (te if i < 3 else te[5 * (i - 3):5 * (i - 2)])]
    T += [(n, s, e, 40., True) for n, s in base.items() for e in EV]
    with ProcessPoolExecutor(18) as ex:
        D = pd.DataFrame([r for L in ex.map(un, T, chunksize=6) for r in L])
    D.to_csv(S / 'P3_EVENEMENTS.csv', index=False)
    rms = lambda v: float(np.sqrt(np.mean(np.square(v)))); C_ = []
    for grp, Q in (('nommes', D[~D.cas.str.startswith('panel')]), ('panel', D[D.cas.str.startswith('panel')])):
        for (e, m), q in Q.groupby(['evenement', 'methode'], sort=False):
            for v in ('Gp', 'Gs'):
                t = q.groupby('h')[v].agg([rms, 'max']).loc[PAS]; t.columns = ['rms', 'max']; lo, p = ordre(PAS, t.rms.to_numpy())
                C_ += [dict(groupe=grp, evenement=e, methode=m, sortie=v, h=h, erreur_rms=a, erreur_max=b, ordre_local=o, p_global=p)
                       for h, a, b, o in zip(PAS, t.rms, t['max'], np.r_[np.nan, lo])]
    C_ = pd.DataFrame(C_); C_.to_csv(S / 'P3_ORDRES.csv', index=False)
    for v in ('Gp', 'Gs'):
        q = C_[(C_.groupe == 'nommes') & (C_.sortie == v)]
        t = q.pivot(index=['evenement', 'methode'], columns='h', values='erreur_rms')[PAS]; t['p'] = q.groupby(['evenement', 'methode']).p_global.first()
        t['p_dernier'] = q[q.h == 1.25].set_index(['evenement', 'methode']).ordre_local; t['max_h5'] = q[q.h == 5].set_index(['evenement', 'methode']).erreur_max
        print(v); print(t.to_string(float_format='%.3g'))
    print(C_[(C_.groupe == 'panel') & (C_.h == 5) & (C_.sortie == 'Gs')].to_string(float_format='%.3g'))
    plt = style(); fig, ax = plt.subplots(1, 3, figsize=(10, 3.3), sharey=True)
    for a, e in zip(ax, EV):
        for m, l in (('precedent', 'nœud précédent'), ('suivant', 'nœud suivant'), ('proche', 'nœud le plus proche'), ('saut_exact', 'saut exact au nœud'), ('decoupe', 'pas découpé'), ('sur_noeud', 'événement sur un nœud')):
            q = C_[(C_.groupe == 'nommes') & (C_.sortie == 'Gp') & (C_.evenement == e) & (C_.methode == m)]
            a.loglog(q.h, q.erreur_rms, 'o-' if m != 'sur_noeud' else 'k:', ms=3.5, lw=1.2, label=l)
        a.set_title({'bolus': 'Bolus 4 U', 'repas': 'Repas 50 g', 'bolus_repas': 'Bolus 6 U et repas 60 g'}[e]); a.set_xticks(PAS, [f'{h:g}' for h in PAS]); a.minorticks_off(); a.set_xlabel('pas h (min)')
    ax[0].set_ylabel('erreur RMS sur Gp (mmol/L)'); ax[2].legend(fontsize=6.5, frameon=False); fig.tight_layout(); fig.savefig(FIG / 'p3_evenements.png')
