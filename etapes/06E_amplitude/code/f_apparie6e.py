"""TEST A, appariement par sujet : Â« Pord reste en dessous Â» est-il separable du bruit entre sujets ?
python f_apparie6e.py [DEV|VALIDATION]

Le mandat demande de comparer `Pord` a son alpha* contre `Pcal` a son alpha*. La table
ALPHA_ETOILE_6E.csv n'en donne que deux moyennes ; deux moyennes ne disent pas si l'ecart tient.
Ce script recalcule la MARD PAR SUJET aux deux alpha* et apparie sujet par sujet :
  * la part de sujets ou `Pord` fait moins bien que `Pcal` ;
  * la moyenne de l'ecart apparie et son intervalle a 95 % par bootstrap sur les sujets, graine fixe ;
  * le meme appariement contre la persistance, pour situer les deux priors.

Il n'y a aucune graine d'entrainement ici : le prior nu est deterministe. La seule variabilite est
celle entre sujets, et c'est elle que le bootstrap echantillonne.

alpha* est celui choisi sur DEV, repris tel quel sur VALIDATION, comme dans c_alpha6e.py.

EXPLORATOIRE. Aucun seuil n'est preenregistre.

Sorties : APPARIE_ALPHA_6E.csv, sorties\\APPARIE_ALPHA_6E_<partition>.json
"""
from commun6e import *
from modeles6c import physique
import v5_final as v5, v3_core as core, sys

B = 10000          # tirages de bootstrap
GRAINE = 20261226


def mard_par_sujet_a(pred, y, pat, ns):
    M = np.full((ns, 7), np.nan)
    for j in range(7):
        ard = np.abs(pred[:, j] - y[:, j]) / y[:, j]
        M[:, j] = mard_sujets(ard, pat, ns)[0]
    return M


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    A = pd.read_csv(O6 / 'ALPHA_ETOILE_6E.csv', encoding='utf-8-sig')
    V = variables(part)
    pat = V['pat'].astype(int); ns = int(len(patients(part)))
    y = V['y'].astype(float); g0 = V['g0'].astype(float)
    Am, rho = v5.sensor_matrix(core.K.tauC)
    M = {}
    for src in ('Pcal', 'Pord'):
        th = np.load(theta(src, part))[pat]
        p = prior_nu(V['z'], V['u'], V['gp0'], g0, th, Am, rho, physique)
        # un alpha* par horizon : la prediction n'est pas la meme colonne a colonne
        pred = np.empty_like(p)
        for j, h in enumerate(H):
            al = float(A[(A.bras == src) & (A.horizon == int(h))].alpha_etoile_DEV.iloc[0])
            pred[:, j] = g0 + al * (p[:, j] - g0)
        M[src] = mard_par_sujet_a(pred, y, pat, ns)
        print(f'  {src} : MARD par sujet calculee a alpha*', flush=True)
    M['persistance'] = mard_par_sujet_a(np.repeat(g0[:, None], 7, 1), y, pat, ns)

    rng = np.random.default_rng(GRAINE)
    ok = np.isfinite(M['Pcal'][:, 0])
    idx = np.flatnonzero(ok); n = len(idx)
    tir = rng.integers(0, n, (B, n))
    L = []
    for a, b in (('Pord', 'Pcal'), ('Pord', 'persistance'), ('Pcal', 'persistance')):
        for j, h in enumerate([int(x) for x in H] + [-1]):
            if h == -1:
                da = M[a][idx][:, LONG].mean(1); db = M[b][idx][:, LONG].mean(1)
            else:
                da = M[a][idx][:, j]; db = M[b][idx][:, j]
            d = da - db                                   # > 0 : a fait MOINS BIEN que b
            ech = d[tir].mean(1)
            lo, hi = np.percentile(ech, [2.5, 97.5])
            rel = 100 * (da.mean() / db.mean() - 1)
            L.append(dict(partition=part, comparaison=f'{a} contre {b}', horizon=h, sujets=n,
                          ecart_moyen_points=round(float(d.mean()), 4),
                          IC95_bas=round(float(lo), 4), IC95_haut=round(float(hi), 4),
                          ecart_relatif_pct=round(float(rel), 3),
                          sujets_ou_a_fait_moins_bien_pct=round(100 * float((d > 0).mean()), 2),
                          separable_de_zero=bool(lo > 0 or hi < 0)))
    T = pd.DataFrame(L)
    f = O6 / 'APPARIE_ALPHA_6E.csv'
    if f.exists():
        anc = pd.read_csv(f, encoding='utf-8-sig')
        T = pd.concat([anc[anc.partition != part], T], ignore_index=True)
    T.to_csv(f, index=False, encoding='utf-8-sig')

    print()
    print(f'--- {part} : appariement par sujet a alpha* ({n} sujets, bootstrap {B}, graine {GRAINE})')
    for c in T[T.partition == part].comparaison.unique():
        print(f'  {c}')
        for _, r in T[(T.partition == part) & (T.comparaison == c)].iterrows():
            nom = '60-90-120' if r.horizon == -1 else str(int(r.horizon))
            print(f'    h={nom:>9s} ecart {r.ecart_moyen_points:+7.4f} pt  '
                  f'IC95 [{r.IC95_bas:+7.4f} ; {r.IC95_haut:+7.4f}]  '
                  f'{r.sujets_ou_a_fait_moins_bien_pct:6.2f} % de sujets defavorables  '
                  f'{"separable" if r.separable_de_zero else "NON separable"}')
    ecrire(S6 / f'APPARIE_ALPHA_6E_{part}.json', dict(
        quand=maintenant(), partition=part, statut='EXPLORATOIRE, aucun seuil preenregistre',
        bootstrap=B, graine=GRAINE, sujets=n,
        convention='ecart > 0 signifie que le premier bras fait MOINS BIEN que le second',
        alpha_etoile='celui choisi sur DEV, par horizon et par bras',
        lignes=T[T.partition == part].to_dict('records')))

