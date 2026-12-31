"""Recalcul INDEPENDANT des chiffres du rapport, depuis les previsions brutes. Ecart tolere 1e-6.

Ce script ne partage aucune fonction de calcul avec i_evaluer.py : les moyennes par sujet y sont
faites par np.bincount, ici par un groupby de pandas, et les previsions sont relues sur disque
(z_predictions.py) au lieu d etre recalculees. Il compare ensuite ligne a ligne a DEV_COMPLET.csv.

python z_recalcul.py [D|Pcal] [DEV|VALIDATION]  ->  sorties\\RECALCUL_<bras>_<partition>.csv et verdict
"""
from commun5 import *
import sys

TOL = 1e-6


def moyennes_par_sujet(val, s, k, masque=None):
    """Moyenne de val par sujet (groupby pandas), NaN pour un sujet sans origine retenue."""
    d = pd.DataFrame({'s': s, 'v': val})
    if masque is not None:
        d = d[masque]
    g = d.groupby('s').v.mean() if len(d) else pd.Series(dtype=float)
    return g.reindex(range(k)).to_numpy(dtype=float)


def tableau(pr, y, s, k):
    """Chaque mesure comme matrice (sujets, horizons), construite horizon par horizon."""
    noms = ('MARD', 'MAE', 'RMSE', 'biais', 'MARD_hypo', 'MARD_hyper')
    T = {n: np.full((k, 7), np.nan) for n in noms}
    for j in range(7):
        e = (pr[:, j].astype(np.float64) - y[:, j].astype(np.float64))
        yy = y[:, j].astype(np.float64)
        ard = np.abs(e) / yy
        T['MARD'][:, j] = 100 * moyennes_par_sujet(ard, s, k)
        T['MAE'][:, j] = moyennes_par_sujet(np.abs(e), s, k)
        T['RMSE'][:, j] = np.sqrt(moyennes_par_sujet(e * e, s, k))
        T['biais'][:, j] = moyennes_par_sujet(e, s, k)
        T['MARD_hypo'][:, j] = 100 * moyennes_par_sujet(ard, s, k, yy < 3.9)
        T['MARD_hyper'][:, j] = 100 * moyennes_par_sujet(ard, s, k, yy > 10)
    return T


if __name__ == '__main__':
    bras = sys.argv[1] if len(sys.argv) > 1 else 'D'
    part = sys.argv[2] if len(sys.argv) > 2 else 'DEV'
    rep = D / ('previsions' if part == 'DEV' else f'previsions_{part}')
    y = np.load(rep / 'cibles.npy'); s = np.load(rep / 'sujets.npy')
    k = len(pd.read_pickle(D / part / 'patients.pkl'))
    T = pd.read_csv(S / 'DEV_COMPLET.csv' if part == 'DEV' else O / f'{part}_5.csv',
                    encoding='utf-8-sig')
    T = T[(T.bras == bras) & (T.graine.astype(str) != 'moyenne')]
    fich = sorted(rep.glob(f'{bras}_*.npy'))
    assert fich, 'aucune prevision : lance d abord z_predictions.py'
    L = []
    for f in fich:
        _, nt, w, seed = f.stem.split('_')
        tab = tableau(np.load(f), y, s, k)
        for h, cols in [*zip(H, [[j] for j in range(7)]), ('60-90-120', [4, 5, 6])]:
            ref = T[(T.nt == int(nt)) & (T.w == int(w)) & (T.graine.astype(str) == str(int(seed)))
                    & (T.horizon.astype(str) == str(h))]
            assert len(ref) == 1, f'ligne absente ou doublee : {f.stem} {h}'
            r = ref.iloc[0]
            for n, v in tab.items():
                x = float(np.nanmean(v[:, cols]))
                L.append(dict(partition=part, bras=bras, nt=int(nt), w=int(w), graine=int(seed),
                              horizon=str(h), mesure=n, recalcul=x, rapport=float(r[n]),
                              ecart=abs(x - float(r[n]))))
        print(f.stem, 'ecart max', f"{max(d['ecart'] for d in L[-6 * 8:]):.2e}", flush=True)
    R = pd.DataFrame(L)
    R.to_csv(S / f'RECALCUL_{bras}_{part}.csv', index=False, encoding='utf-8-sig')
    print()
    print(R.groupby('mesure').ecart.max().to_string())
    pire = R.loc[R.ecart.idxmax()]
    print(f"\necart maximal {pire.ecart:.3e} sur {pire.mesure} "
          f"(nt={pire.nt} w={pire.w} graine={pire.graine} horizon={pire.horizon})")
    print('lignes comparees', len(R))
    print('VERDICT', 'ACCORD' if R.ecart.max() <= TOL else f'DESACCORD > {TOL}')
