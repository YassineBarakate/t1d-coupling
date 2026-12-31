"""Controle prealable a (g) : la reoptimisation redonne-t-elle les parametres de PLAUSIBILITE_PRIOR.csv ?

A. Protocole exact de 3C (quatre parametres libres, bornes de P5, trois departs), 10 premiers sujets du tirage.
B. Meme chose sur les 30 sujets.
C. Optimisation reellement sans bornes, pour information.
D. Huit departs aleatoires supplementaires : l'optimum de 3C est-il le meilleur connu ?
Tolerance : arrondi du CSV (5e-7) + xtol relatif de 1e-9, soit un ecart absolu <= 5.1e-7.
"""
from calib4a import *

if __name__ == '__main__':
    d, ix = tirage(); rng = np.random.default_rng(GRAINE + 1); L = []
    for rang, i in enumerate(ix):
        r = d.iloc[i]; s = Sujet(r.partition, int(r.indice)); ref = r[list(NOMS)].to_numpy(float)
        c, th, o = s.optimum()
        cl, thl, ol = s.optimum(bornes=False, max_nfev=400)
        dep = np.exp(rng.uniform(np.maximum(LO, np.log([1e-4, 1e-4, 4, .002])),
                                 np.minimum(UP, np.log([.1, .1, 25, .04])), (8, 4)))
        ca, tha, _ = s.optimum(dep, max_nfev=400)
        L.append(dict(rang=rang, partition=r.partition, indice=int(r.indice), origines=len(s.x),
                      ecart_abs_max=float(abs(th - ref).max()), ecart_rel_max=float(abs(th / ref - 1).max()),
                      borne=bool(a_la_borne(th).any()), cout=c, gain_sans_bornes=(c - cl) / c,
                      ecart_log_sans_bornes=float(abs(np.log(thl / ref)).max()),
                      gain_departs=(c - ca) / c, ecart_log_departs=float(abs(np.log(tha / ref)).max()),
                      cout_csv=s.cout(ref)))
    T = pd.DataFrame(L); T.to_csv(S / 'G0_CONTROLE.csv', index=False)
    TOL = 5.1e-7; dix = T.iloc[:10]; libre = T[~T.borne]
    out = dict(tolerance=TOL, ecart_abs_max_10=dix.ecart_abs_max.max(), ecart_rel_max_10=dix.ecart_rel_max.max(),
               ecart_abs_max_30=T.ecart_abs_max.max(), reussi_10=bool(dix.ecart_abs_max.max() <= TOL),
               reussi_30=bool(T.ecart_abs_max.max() <= TOL), touchent_borne_30=int(T.borne.sum()),
               origines_min_max=[int(T.origines.min()), int(T.origines.max())],
               sans_bornes_interieurs=dict(n=len(libre), ecart_log_max=libre.ecart_log_sans_bornes.max(),
                                           gain_rel_max=libre.gain_sans_bornes.max()),
               sans_bornes_a_la_borne=dict(n=int(T.borne.sum()), gain_rel_max=T[T.borne].gain_sans_bornes.max()),
               departs_aleatoires=dict(gain_rel_max=T.gain_departs.max(), ecart_log_max=T.ecart_log_departs.max()))
    ecrire('G0_CONTROLE.json', out)
    print(T.round(8).to_string()); print(json.dumps(out, indent=1, default=float))
