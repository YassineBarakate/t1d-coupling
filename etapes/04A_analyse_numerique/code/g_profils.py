"""(g) Profils de vraisemblance. python g_profils.py 30 | annexe

Objectif, bornes et fenetre de 3C (calib4a.py). Pour chaque parametre : marche depuis l'optimum dans les deux
sens, en log, reoptimisation des trois autres (depart chaud + depart a l'optimum), jusqu'a la borne de P5
ou au-dela du seuil.

Seuil. Les 7 horizons d'une origine et les origines d'un meme jour sont correles ; un seuil chi2 iid serait trop
etroit. Pour un parametre scalaire et une vraisemblance composite, 2(Cprof - Cmin) ~ kappa * chi2_1 avec
kappa = [H^-1 V H^-1]_jj / [H^-1]_jj, H hessienne de Gauss-Newton du cout, V variance du score par blocs de 24 h.
On remplace chi2 par t2 a (blocs - 1) degres de liberte. Le seuil iid est donne pour comparaison.
"""
from calib4a import *
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import t as student
from scipy.optimize import brentq


def kappa(s, th, j):
    """Facteurs d'echelle (blocs de 24 h, iid) ; les parametres actifs a une borne sont figes, sauf j."""
    act = a_la_borne(th)[0]; lib = [i for i in range(4) if i == j or not act[i]]
    r = s.residus(th); J = np.empty((r.size, len(lib)))
    for c, i in enumerate(lib):
        a, b = th.copy(), th.copy(); a[i] *= np.exp(1e-4); b[i] *= np.exp(-1e-4)
        J[:, c] = ((s.residus(a) - s.residus(b)) / 2e-4).ravel()
    r = r.ravel(); psi = np.clip(r, -.15, .15); w = (abs(r) <= .15).astype(float)
    # GN avec poids psi/r (forme IRLS), definie positive
    w = np.where(w > 0, 1., .15 / np.maximum(abs(r), 1e-300))
    Hh = J.T @ (J * w[:, None]); Hi = np.linalg.pinv(Hh, rcond=1e-14)
    bl = np.repeat(s.k // 288, 7); u, inv = np.unique(bl, return_inverse=True); G = len(u)
    Sc = np.zeros((G, len(lib))); np.add.at(Sc, inv, J * psi[:, None]); Sc -= Sc.mean(0)
    V = Sc.T @ Sc * G / (G - 1); V0 = (J * psi[:, None] ** 2).T @ J
    c = lib.index(j); f = lambda M: float((Hi @ M @ Hi)[c, c] / Hi[c, c])
    return f(V), f(V0), G


def marche(s, th, c0, j, sens, arret):
    lib = [i for i in range(4) if i != j]; borne = (LO if sens < 0 else UP)[j]
    v = np.log(th[j]); pas = .04; prec = th; out = []
    for _ in range(60):
        v = v + sens * pas; pas = min(pas * 1.25, .5); fin = (borne - v) * sens <= 0
        if fin: v = borne
        F = []
        for dep in (prec, th):
            d = dep.copy(); d[j] = np.exp(v); F.append(s.ajuste(d, lib)[:2])
        c, t = min(F, key=lambda f: f[0]); t = t.copy(); t[j] = np.exp(v); out.append((np.exp(v), c - c0, t)); prec = t
        if fin or c - c0 > arret: break
    return out


def limite(s, th, c0, j, P, seuil):
    """Premiere traversee du seuil le long d'une marche, affinee par reoptimisation. None si aucune."""
    lib = [i for i in range(4) if i != j]; va, ta = np.log(th[j]), th
    for v, dc, t in P:
        if dc > seuil:
            def f(x):
                d = ta.copy(); d[j] = np.exp(x); return s.ajuste(d, lib)[0] - c0 - seuil
            return float(np.exp(brentq(f, va, np.log(v), xtol=2e-3))) if f(va) < 0 else float(np.exp(va))
        va, ta = np.log(v), t
    return None


def un(a):
    part, ind, garder = a; s = Sujet(part, ind); c0, th, _ = s.optimum(); act = a_la_borne(th)[0]
    L, prof = [], []
    for j, nom in enumerate(NOMS):
        kb, ki, G = kappa(s, th, j); q = student.ppf(.975, G - 1) ** 2
        sb, si = kb * q / 2, ki * 3.8415 / 2                        # seuils sur Cprof - Cmin
        W = {}
        for cote, sens in (('bas', -1), ('haut', 1)):
            P = [] if (sens < 0 and th[j] <= B[j, 0] * (1 + 1e-9)) or (sens > 0 and th[j] >= B[j, 1] * (1 - 1e-9)) \
                else marche(s, th, c0, j, sens, 1.5 * max(sb, si))
            W[cote] = P
            if garder: prof += [dict(partition=part, indice=ind, parametre=nom, valeur=v, delta_cout=dc, delta_sur_seuil=dc / sb)
                                for v, dc, _ in P]
        if garder: prof.append(dict(partition=part, indice=ind, parametre=nom, valeur=th[j], delta_cout=0., delta_sur_seuil=0.))
        lb, hb = (limite(s, th, c0, j, W[c], sb) for c in ('bas', 'haut'))
        li, hi = (limite(s, th, c0, j, W[c], si) for c in ('bas', 'haut'))
        L.append(dict(partition=part, indice=ind, parametre=nom, optimum=th[j], a_la_borne=bool(act[j]), sujet_borne=bool(act.any()),
                      ic_bas=lb if lb else B[j, 0], ic_haut=hb if hb else B[j, 1], ouvert_bas=lb is None, ouvert_haut=hb is None,
                      iid_bas=li if li else B[j, 0], iid_haut=hi if hi else B[j, 1], iid_ouvert=li is None or hi is None,
                      kappa_blocs=kb, kappa_iid=ki, blocs=G, seuil=sb, cout_min=c0,
                      delta_min_profil=min([dc for P in W.values() for _, dc, _ in P] or [0.]),
                      delta_borne_basse=(W['bas'][-1][1] if W['bas'] else 0.), delta_borne_haute=(W['haut'][-1][1] if W['haut'] else 0.)))
    return L, prof


if __name__ == '__main__':
    mode = sys.argv[1]; d, ix = tirage()
    assert mode in ('30', 'annexe')
    # annexe : 150 autres sujets, tirage simple parmi les 743 restants, jamais melanges aux 30
    reste = np.setdiff1d(np.arange(len(d)), ix)
    sel = ix if mode == '30' else np.random.default_rng(GRAINE + 7).choice(reste, 150, replace=False)
    T = [(d.partition[i], int(d.indice[i]), mode == '30') for i in sel]
    import time; t0 = time.time()
    with ProcessPoolExecutor(18) as ex:
        R = list(ex.map(un, T, chunksize=1 if mode == '30' else 4))
    D = pd.DataFrame([r for L, _ in R for r in L]); D.to_csv(S / f'G_IC_{mode}.csv', index=False)
    D['ferme'] = ~(D.ouvert_bas | D.ouvert_haut); D['largeur_log'] = np.log(D.ic_haut / D.ic_bas)
    if mode == '30':
        P = pd.DataFrame([r for _, L in R for r in L]).sort_values(['partition', 'indice', 'parametre', 'valeur'])
        P.to_csv(O / 'PROFILS.csv', index=False)
        plt = style(); fig, ax = plt.subplots(2, 2, figsize=(8.6, 6))
        for a, (nom, g) in zip(ax.ravel(), ((n, P[P.parametre == n]) for n in NOMS)):
            for _, q in g.groupby(['partition', 'indice']):
                o = q.valeur[q.delta_cout.abs().idxmin()]; bor = a_la_borne([o if n == nom else np.sqrt(np.prod(B[i])) for i, n in enumerate(NOMS)]).any()
                a.plot(q.valeur, q.delta_sur_seuil, lw=.9, alpha=.75, color='#d1602b' if bor else '#2a6fbb')
            a.axhline(1, color='k', lw=.9, ls='--'); a.set_xscale('log'); a.set_ylim(-.05, 2); a.set_title(nom)
            a.set_ylabel('Δ coût / seuil 95 %')
        fig.suptitle('Profils des 30 sujets (orange : optimum à une borne)'); fig.tight_layout(); fig.savefig(FIG / 'g_profils.png')
    G = D.groupby('parametre', sort=False)
    res = dict(mode=mode, sujets=len(T), secondes=round(time.time() - t0, 1), sujets_a_la_borne=int(D.groupby(['partition', 'indice']).a_la_borne.any().sum()),
               par_parametre={n: dict(fermes=int(g.ferme.sum()), ouverts_bas=int(g.ouvert_bas.sum()), ouverts_haut=int(g.ouvert_haut.sum()),
                                      a_la_borne=int(g.a_la_borne.sum()), ouverts_bas_hors_borne=int((g.ouvert_bas & ~g.a_la_borne).sum()),
                                      iid_ouverts=int(g.iid_ouvert.sum()), ratio_haut_bas_median_fermes=float(np.exp(g[g.ferme].largeur_log.median())),
                                      ic_bas_med=g.ic_bas.median(), ic_haut_med=g.ic_haut.median(),
                                      inflation_kappa_med=float((g.kappa_blocs / g.kappa_iid).median())) for n, g in G},
               tous_fermes=int(D.groupby(['partition', 'indice']).ferme.all().sum()), blocs_min_max=[int(D.blocs.min()), int(D.blocs.max())],
               delta_min_profil=float(D.delta_min_profil.min()), delta_min_relatif=float((D.delta_min_profil / D.cout_min).min()))
    ecrire(f'G_PROFILS_{mode}.json', res); print(json.dumps(res, indent=1, default=float))
