"""(4, suite) Conclusions de 4A(g) et (h) reprises avec le seuil recale. Memes 30 sujets que 4A ; annexe de 150 separee.

Trois seuils : 4A (facteur 1), recale sur le bruit A, recale sur le bruit B (facteurs par parametre, P4_ANALYSE.json).
Lecture : intervalles fermes ; sujets a sensibilite < 0,5 dont l'intervalle de kappa_I exclut encore 0,5.
"""
from calib4b import *
from g_profils4a import kappa, marche, limite
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import t as student


def sens(th, bas):
    k = replace(K, SG=th[3]); t = np.arange(0., 305, 5); x0 = np.array([9., 0, 0, 0, 0, 0, 0, 9.])
    f = lambda ev: core.reference_solution(t, ev, [(0., bas * 60)], tuple(th[:3]), k, x0)[:, 0]
    return float((f([]) - f([(0., 1., 0.)])).max())


def un(a):
    ech, part, ind, bas, fac = a; s = Sujet(part, ind); c0, th, _ = s.optimum(); s0 = sens(th, bas); L = []
    for j, nom in enumerate(NOMS):
        kb, _, G = kappa(s, th, j); sb = kb * student.ppf(.975, G - 1) ** 2 / 2; mx = max(f[j] for f in fac.values())
        W = {c: [] if (sg < 0 and th[j] <= B[j, 0] * (1 + 1e-9)) or (sg > 0 and th[j] >= B[j, 1] * (1 - 1e-9)) else marche(s, th, c0, j, sg, 1.05 * mx * sb)
             for c, sg in (('bas', -1), ('haut', 1))}
        for n, f in fac.items():
            lo, hi = (limite(s, th, c0, j, W[c], sb * f[j]) for c in ('bas', 'haut'))
            r = dict(echantillon=ech, partition=part, indice=ind, seuil=n, parametre=nom, optimum=th[j], ic_bas=lo or B[j, 0], ic_haut=hi or B[j, 1], ouvert_bas=lo is None, ouvert_haut=hi is None, a_la_borne=bool(a_la_borne(th)[0, j]))
            if j == 0:
                d = th.copy(); d[0] = r['ic_haut']; r.update(sens=s0, sens_haute=sens(s.ajuste(d, [1, 2, 3])[1], bas) if s0 < .5 else np.nan)
            L.append(r)
    return L


if __name__ == '__main__':
    rec = json.loads((S / 'P4_ANALYSE.json').read_text(encoding='utf-8'))['recalage']
    fac = {'4A': [1.] * 4, **{'recale_' + b: [rec[b][p]['facteur'] for p in NOMS] for b in ('A', 'B')}}
    d, ix = tirage(); an = np.random.default_rng(GRAINE + 7).choice(np.setdiff1d(np.arange(len(d)), ix), 150, replace=False)
    T = [(e, d.partition[i], int(d.indice[i]), float(d.basal_median_U_par_min[i]), fac) for e, I in (('30', ix), ('annexe', an)) for i in I]
    with ProcessPoolExecutor(18) as ex: D = pd.DataFrame([r for L in ex.map(un, T, chunksize=3) for r in L])
    D.to_csv(S / 'P4_IC_RECALES.csv', index=False); D['ferme'] = ~(D.ouvert_bas | D.ouvert_haut); out = dict(facteurs=fac)
    for (e, n), q in D.groupby(['echantillon', 'seuil'], sort=False):
        k = q[q.parametre == 'kappa_I']; b = k[k.sens < .5]
        out[f'{e}|{n}'] = dict(sujets=len(k), fermes={p: int(q[q.parametre == p].ferme.sum()) for p in NOMS}, ouverts_haut={p: int(q[q.parametre == p].ouvert_haut.sum()) for p in NOMS},
                               tous_fermes=int(q.groupby(['partition', 'indice']).ferme.all().sum()), sens_basse=len(b), excluent_0p5=int((b.sens_haute < .5).sum()),
                               borne_excluent=[int(((b.sens_haute < .5) & b.a_la_borne).sum()), int(b.a_la_borne.sum())],
                               limite_haute_med_borne_interieur=[float(k[k.a_la_borne].ic_haut.median()), float(k[~k.a_la_borne].ic_haut.median())])
    ecrire('P4_CONSEQUENCES.json', out); print(json.dumps(out, indent=1))
