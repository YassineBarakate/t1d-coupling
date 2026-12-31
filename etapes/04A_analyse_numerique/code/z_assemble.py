"""Assemble CONVERGENCE.csv a partir des sorties de (a), (b), (c), (d). Aucun calcul nouveau."""
from commun4a import *

if __name__ == '__main__':
    L = []
    a = pd.read_csv(S / 'A_QUADRATURE.csv'); a['groupe'] = np.where(a.cas.str.startswith('panel'), 'panel_300', a.cas)
    for (g, o), q in a.groupby(['groupe', 'ordre'], sort=False):
        for m in ('coef', 'coef_vs_GL8', 'quad_prior', 'total', 'total_float32'):
            L.append(dict(point='a', cas=g, grandeur=m, variable='ordre_GL', x=o, erreur_mediane=q[m].median(), erreur_max=q[m].max()))
    b = pd.read_csv(S / 'B_CONVERGENCE.csv')
    for r in b.itertuples():
        e = dict(erreur_mediane=r.erreur) if r.cas == 'panel_300_mediane' else dict(erreur_max=r.erreur)
        L.append(dict(point='b', cas=r.cas, grandeur='erreur_' + r.sortie, variable='h_min', x=r.h, **e, ordre_local=r.ordre_local, p_global=r.p_global))
    c = pd.read_csv(S / 'C_CAPTEUR.csv')
    for r in c.itertuples():
        L.append(dict(point='c', cas=f'tauC={r.tauC:g}', grandeur=f'{r.test}_rtol{r.rtol:g}', variable='horizon_min', x=r.horizon, erreur_mediane=r.mediane, erreur_max=r.max))
    d = pd.read_csv(S / 'D_FAIBLE.csv'); d = d[(d.j >= 4) & (d.quoi == 'exact')]; cv = json.loads((S / 'D_FAIBLE.json').read_text('utf-8'))['convergence']
    for m, g in d.groupby('methode', sort=False):
        t = g.groupby('h').agg(med=('rms', 'median'), mx=('max', 'max')).sort_index(ascending=False)
        lo = np.r_[np.nan, ordre(t.index, t.med.to_numpy())[0]] if m in cv else [np.nan] * len(t)
        for (h, r), o in zip(t.iterrows(), lo):
            L.append(dict(point='d', cas='panel_100', grandeur='residu_' + m, variable='h_min', x=h, erreur_mediane=r.med, erreur_max=r.mx,
                          ordre_local=o, p_global=cv.get(m, {}).get('p')))
    D = pd.DataFrame(L); D.to_csv(O / 'CONVERGENCE.csv', index=False); print(D.groupby('point').size())
    plt = style(); fig, ax = plt.subplots(figsize=(5, 3.4)); q = a[a.groupe == 'panel_300'].groupby('ordre')[['quad_prior', 'total']].agg(['median', 'max'])
    for v, l, k in (('quad_prior', 'quadrature seule', '#2a6fbb'), ('total', 'erreur totale', '#d1602b')):
        ax.semilogy(q.index, q[v, 'median'], 'o-', color=k, ms=4, lw=1.3, label=l + ', médiane')
        ax.semilogy(q.index, q[v, 'max'], 's--', color=k, ms=3, lw=1, label=l + ', max')
    ax.set_xlabel('ordre de Gauss-Legendre'); ax.set_ylabel('erreur sur Gp (mmol/L)'); ax.legend(fontsize=7, frameon=False)
    ax.set_title('Quadrature et erreur totale, h = 5 min (300 cas)'); fig.savefig(FIG / 'a_quadrature.png')