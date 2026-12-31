"""Persistance sur DEV complet : la derniere mesure de glucose tenue a tous les horizons.

Reference obligatoire du mandat ("la seule comparaison rigoureuse est avec la persistance et avec nos
propres bras"). Ecrit une ligne bras=persistance dans sorties\\DEV_COMPLET.csv et le MARD par sujet
dans donnees_privees\\DEV\\mard_sujets_persistance.npz, au meme format que i_evaluer.py.
python h_persistance.py
"""
from commun5 import *
from modeles5 import *
from i_evaluer import metriques

if __name__ == '__main__':
    E = Jeu('DEV', 2016, avec_q=False)
    mt = pd.read_pickle(D / 'DEV' / 'patients.pkl'); k = len(mt)
    y = E.y.cpu().numpy(); pat = E.pat
    g0 = E.g0.cpu().numpy()
    pr = np.repeat(g0[:, None], 7, 1)
    rep = D / 'previsions'; rep.mkdir(exist_ok=True)
    np.save(rep / 'persistance_0_0_0.npy', pr.astype(np.float32))
    m = metriques(pr, y, pat, k)
    L = []
    for j, h in [*enumerate(H), ('long', '60-90-120')]:
        L.append(dict(bras='persistance', nt=0, w=0, graine=0, horizon=str(h), sujets=k,
                      origines=int(mt.n.sum()), epoque=0, DEV_selection=0.0,
                      **{c: round(float(np.nanmean(v[:, 4:7] if j == 'long' else v[:, j])), 9)
                         for c, v in m.items()}))
    T = pd.DataFrame(L)
    f = S / 'DEV_COMPLET.csv'
    if f.exists():
        T = pd.concat([pd.read_csv(f, encoding='utf-8-sig'), T]).drop_duplicates(
            ['bras', 'nt', 'w', 'graine', 'horizon'], keep='last')
    T.to_csv(f, index=False, encoding='utf-8-sig')
    np.savez_compressed(D / 'DEV' / 'mard_sujets_persistance.npz',
                        **{'persistance|0|0|0': m['MARD']})
    print(T[(T.bras == 'persistance')].to_string(index=False))
