"""Evaluation sur DEV COMPLET des reseaux termines. python i_evaluer.py [D|Pcal]

La selection d'epoque s'est faite sur le sous-echantillon de DEV ; ici chaque reseau retenu est evalue une
seule fois sur les 853 279 origines de DEV. Ecrit sorties\\DEV_COMPLET.csv et les metriques par sujet.
"""
from commun5 import *
from modeles5 import *
import sys


def metriques(pr, y, pat, k):
    e = (pr - y).astype(float); r = {}

    def moy(v, m=None):
        a = np.stack([np.bincount(pat, (v[:, j] if m is None else np.where(m[:, j], v[:, j], 0)), k)
                      for j in range(7)], 1)
        n = np.stack([np.bincount(pat, None if m is None else m[:, j].astype(float), k) for j in range(7)], 1)
        with np.errstate(all='ignore'):
            return np.where(n > 0, a / n, np.nan)

    r['MARD'] = 100 * moy(abs(e) / y); r['MAE'] = moy(abs(e)); r['RMSE'] = np.sqrt(moy(e * e))
    r['biais'] = moy(e)
    for nom, m in (('hypo', y < 3.9), ('hyper', y > 10)):
        r['MARD_' + nom] = 100 * moy(abs(e) / y, m)
    return r


if __name__ == '__main__':
    bras = sys.argv[1] if len(sys.argv) > 1 else 'D'
    E = Jeu('DEV', 2016, avec_q=False)
    mt = pd.read_pickle(D / 'DEV' / 'patients.pkl'); k = len(mt)
    y = E.y.cpu().numpy(); pat = E.pat
    L = []; store = {}
    for rd in sorted((M / bras).glob('*/*/fini.json')):
        f = lire(rd); nt, w, seed = f['nt'], f['w'], f['seed']
        E.set_nt(nt)
        net = creer(bras, nt, w, seed, E.c.shape[1])
        net.load_state_dict(torch.load(rd.parent / 'meilleur.pt', map_location=DEV, weights_only=True))
        assert sha(rd.parent / 'meilleur.pt') == f['sha_meilleur'], f'empreinte changee : {rd}'
        m = metriques(prevoir(E, net).cpu().numpy(), y, pat, k)
        store[f'{bras}|{nt}|{w}|{seed}'] = m['MARD']
        for j, h in [*enumerate(H), ('long', '60-90-120')]:
            L.append(dict(bras=bras, nt=nt, w=w, graine=seed, horizon=str(h), sujets=k,
                          origines=int(mt.n.sum()), epoque=f['meilleure_epoque'],
                          DEV_selection=round(f['DEV_long'], 4),
                          **{c: round(float(np.nanmean(v[:, 4:7] if j == 'long' else v[:, j])), 9)
                             for c, v in m.items()}))
        print(L[-1]['bras'], nt, w, seed, 'MARD 60-90-120', L[-1]['MARD'], flush=True)
        del net
    T = pd.DataFrame(L)
    f = S / 'DEV_COMPLET.csv'
    if f.exists():
        T = pd.concat([pd.read_csv(f, encoding='utf-8-sig'), T]).drop_duplicates(
            ['bras', 'nt', 'w', 'graine', 'horizon'], keep='last')
    T.to_csv(f, index=False, encoding='utf-8-sig')
    np.savez_compressed(D / 'DEV' / f'mard_sujets_{bras}.npz', **store)
    print(T[T.horizon == '60-90-120'].sort_values('MARD').to_string(index=False))
