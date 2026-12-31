"""(4) Lecture de P4_COUVERTURE.csv : couverture par parametre et par position (interieur ou borne), erreur type par sujet."""
from calib4b import *


def cov(q, col='couvre'):
    """Moyenne sur les jeux ; erreur type par grappes de sujets."""
    if not len(q): return dict(n=0, sujets=0, couverture=None, et=None)
    m = float(q[col].mean()); g = q.groupby('rang')[col].agg(['sum', 'count']); k = len(g)
    et = float(np.sqrt(((g['sum'] - m * g['count']) ** 2).sum() * k / max(k - 1, 1)) / g['count'].sum())
    return dict(n=len(q), sujets=k, couverture=m, et=et)


if __name__ == '__main__':
    D = pd.read_csv(S / 'P4_COUVERTURE.csv'); out = {}
    for nom, Q in (('A_200', D[(D.bruit == 'A') & (D.rep == 0)]), ('A_2000', D[D.bruit == 'A']), ('B_1000', D[D.bruit == 'B'])):
        r = {}
        for strat, sel in (('tous', slice(None)), ('verite_interieure', ~Q.verite_borne), ('verite_a_la_borne', Q.verite_borne),
                           ('estime_interieur', ~Q.estime_borne), ('estime_a_la_borne', Q.estime_borne),
                           ('verite_interieure_autre_borne', ~Q.verite_borne & Q.autre_verite_borne), ('verite_tous_interieurs', ~Q.verite_borne & ~Q.autre_verite_borne)):
            W = Q if isinstance(sel, slice) else Q[sel]; r[strat] = {}
            for p in ('ensemble', *NOMS):
                w = W if p == 'ensemble' else W[W.parametre == p]
                x = cov(w); x.update(iid=cov(w, 'couvre_iid')['couverture'], chi2_blocs=cov(w, 'couvre_chi2_blocs')['couverture'])
                if len(w):
                    x.update(q95_ratio=float(np.quantile(w.ratio, .95)), rate_estime_trop_bas=float(((~w.couvre) & (w.signe < 0)).mean()),
                             rate_estime_trop_haut=float(((~w.couvre) & (w.signe > 0)).mean()), biais_log_median=float(w.ecart_log.median()))
                r[strat][p] = x
        S_ = Q.groupby(['rang', 'rep']).couvre.agg('all'); r['quatre_a_la_fois'] = float(S_.mean()); out[nom] = r
    # biais de l'objectif contre largeur : couverture de theta* (bruit A, 5 repetitions)
    Q = D[(D.bruit == 'A') & (D.rep < 5)].copy(); Q['couvre_cible'] = Q.ratio_cible <= 1; dec = {}
    for p in ('ensemble', *NOMS):
        w = Q if p == 'ensemble' else Q[Q.parametre == p]; un_ = w[w.rep == 0]
        dec[p] = dict(verite=cov(w), cible=cov(w, 'couvre_cible'), q95_ratio_cible=float(w.ratio_cible.quantile(.95)),
                      biais_cible_log_q25_50_75=un_.biais_cible.quantile([.25, .5, .75]).tolist(), part_cible_negative=float((un_.biais_cible < -1e-3).mean()),
                      part_cible_positive=float((un_.biais_cible > 1e-3).mean()))
    out['decomposition'] = dec
    # seuil recale : facteur = quantile a 95 % du rapport, estime sur une moitie des sujets, juge sur l'autre
    rng = np.random.default_rng(GRAINE + 41); per = rng.permutation(200); M = [set(per[:100]), set(per[100:])]; rec = {}
    for b_ in ('A', 'B'):
        Q = D[D.bruit == b_]; rec[b_] = {}
        for p in NOMS:
            w = Q[Q.parametre == p]; c = []
            for i in (0, 1):
                fac = w[w.rang.isin(M[i])].ratio.quantile(.95); c.append((w[w.rang.isin(M[1 - i])].ratio <= fac).mean())
            rec[b_][p] = dict(facteur=float(w.ratio.quantile(.95)), couverture_validation_croisee=[float(x) for x in c])
    out['recalage'] = rec
    ecrire('P4_ANALYSE.json', out); print(json.dumps(dict(dec=dec, rec=rec), indent=1))
    for n in ('A_200', 'A_2000', 'B_1000'):
        print(n, 'quatre a la fois', round(out[n]['quatre_a_la_fois'], 3))
        print(pd.DataFrame([dict(strate=s, p=p, **{k: v for k, v in x.items()}) for s, t in out[n].items() if isinstance(t, dict) for p, x in t.items() if isinstance(x, dict) and 'iid' in x]).round(3).to_string())
