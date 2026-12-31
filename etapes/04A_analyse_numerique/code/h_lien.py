"""(h) Proportions du CSV, puis lien entre identifiabilite (g) et valeurs estimees.

Attention a la circularite : un parametre estime A sa borne a, par construction, un profil ouvert de ce cote.
On distingue donc :
 T1  parametre a la borne ~ profil ouvert du MEME parametre         (tautologique, donne pour memoire)
 T2  sujet a la borne ~ profil ouvert d'un AUTRE parametre, non a la borne   (non tautologique)
 T3  sensibilite a 1 U hors [0,5 ; 6] ~ profil de kappa_I ouvert vers le bas
 T4  kappa_I ou kappa_M a la borne : la limite haute de l'intervalle, en unites naturelles, est-elle plus petite ?
     (si oui, la borne traduit un effet estime petit et non une absence d'information)
 T5  sujets hors [0,5 ; 6] dont la limite haute de kappa_I redonne une sensibilite >= 0,5 : ils sont compatibles.
Fisher exact ou Mann-Whitney ; correction de Holm sur T2, T3, T4 dans chaque echantillon.
Usage : python h_lien.py
"""
from calib4a import *
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import fisher_exact, mannwhitneyu, beta


def sens(a):
    """Protocole de 3C (c_plausibilite.py) : depart 9 mmol/L, cascades vides, 1 U, 300 min."""
    th, bas = a; k = replace(K, SG=th[3]); t = np.arange(0., 305, 5); x0 = np.array([9., 0, 0, 0, 0, 0, 0, 9.])
    f = lambda ev: core.reference_solution(t, ev, [(0., bas * 60)], tuple(th[:3]), k, x0)[:, 0]
    return float((f([]) - f([(0., 1., 0.)])).max())


def refit(a):
    """Autres parametres reoptimises, kappa_I fixe a la limite de son intervalle."""
    part, ind, th, kI = a; dep = np.array(th); dep[0] = kI
    return Sujet(part, int(ind)).ajuste(dep, [1, 2, 3])[1]


def cp(k, n):
    return [float(beta.ppf(.025, k, n - k + 1)) if k else 0., float(beta.ppf(.975, k + 1, n - k)) if k < n else 1.]


def fisher(a, b):
    """Lignes : b vrai / b faux ; colonnes : a vrai / a faux."""
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    t = [[int((a & b).sum()), int((~a & b).sum())], [int((a & ~b).sum()), int((~a & ~b).sum())]]
    r = fisher_exact(t); return dict(table=t, odds=float(r.statistic), p=float(r.pvalue))


def proportions(d):
    th = d[list(NOMS)].to_numpy(float); b = a_la_borne(th); n = len(d)
    s = d.sensibilite_1U.between(.5, 6); f = lambda v: dict(n=int(v.sum()), sur=n, part=float(v.mean()), ic95=cp(int(v.sum()), n))
    return dict(**{q: f(b[:, i]) for i, q in enumerate(NOMS)}, au_moins_une_borne=f(b.any(1)), sensibilite_0p5_6=f(s.to_numpy()))


if __name__ == '__main__':
    d = sujets(); res = dict(proportions={'910_sujets': proportions(d), **{p: proportions(g) for p, g in d.groupby('partition')}})
    for mode in ('30', 'annexe'):
        G = pd.read_csv(S / f'G_IC_{mode}.csv').merge(d[['partition', 'indice', 'sensibilite_1U', 'basal_median_U_par_min']], on=['partition', 'indice'])
        G['ouvert'] = G.ouvert_bas | G.ouvert_haut; cle = ['partition', 'indice']
        W = {c: G.pivot(index=cle, columns='parametre', values=c)[list(NOMS)] for c in ('optimum', 'ouvert', 'ouvert_bas', 'a_la_borne', 'ic_haut', 'ic_bas')}
        U = G.drop_duplicates(cle).set_index(cle).loc[W['optimum'].index]
        O_, Bo = W['ouvert'].to_numpy(bool), W['a_la_borne'].to_numpy(bool); suj = Bo.any(1); hors = ~U.sensibilite_1U.between(.5, 6).to_numpy()
        th = W['optimum'].to_numpy(float)
        bas = U.basal_median_U_par_min.to_numpy()
        with ProcessPoolExecutor(16) as ex:
            hi, lo = (np.array(list(ex.map(refit, [(*c, t, v) for c, t, v in zip(U.index, th, W[q]['kappa_I'])],
                                           chunksize=4))) for q in ('ic_haut', 'ic_bas'))
            s0, sh, sl = (np.array(list(ex.map(sens, zip(q, bas), chunksize=4))) for q in (th, hi, lo))
        autres = O_ & ~Bo; dispo = (~Bo).sum(1)
        r = dict(sujets=len(U), touchent_une_borne=int(suj.sum()), hors_intervalle=int(hors.sum()),
                 ecart_protocole_sensibilite=float(abs(s0 - U.sensibilite_1U).max()),
                 profils_ouverts_par_sujet=np.bincount(O_.sum(1), minlength=5).tolist(),
                 T1={n: fisher(O_[:, i], Bo[:, i]) for i, n in enumerate(NOMS)})
        T2 = {n: fisher(O_[~Bo[:, i], i], suj[~Bo[:, i]]) for i, n in enumerate(NOMS) if n != 'Gref'}
        T3 = fisher(W['ouvert_bas']['kappa_I'], hors); T3c = fisher(W['ouvert_bas']['kappa_I'].to_numpy(bool)[~Bo[:, 0]], hors[~Bo[:, 0]])
        T4 = {}
        for i, n in ((0, 'kappa_I'), (1, 'kappa_M')):
            h = W['ic_haut'][n].to_numpy(); a, b = h[Bo[:, i]], h[~Bo[:, i]]
            T4[n] = dict(n_borne=len(a), n_interieur=len(b), mediane_borne=float(np.median(a)) if len(a) else None,
                         mediane_interieur=float(np.median(b)), p=float(mannwhitneyu(a, b).pvalue) if len(a) else None)
        P = {**{'T2_' + n: q['p'] for n, q in T2.items()}, 'T3': T3['p'], 'T3_kappa_I_interieur': T3c['p'], **{'T4_' + n: q['p'] for n, q in T4.items()}}
        P = {q: v for q, v in P.items() if v is not None}
        o = sorted(P, key=P.get); m = 0.; holm = {}
        for i, q in enumerate(o): m = max(m, min(1., (len(o) - i) * P[q])); holm[q] = m
        sousb = hors & (s0 < .5)
        r.update(T2=T2, T3=T3, T3_kappa_I_interieur=T3c, T4=T4, p_brut=P, p_holm=holm,
                 T5=dict(hors_par_le_bas=int(sousb.sum()), compatibles_0p5=int((sousb & (sh >= .5)).sum()),
                         dont_kappa_I_a_la_borne=int((sousb & Bo[:, 0]).sum()), compatibles_parmi_borne=int((sousb & Bo[:, 0] & (sh >= .5)).sum()),
                         dans_intervalle=int((~hors).sum()), dans_mais_ic_sous_0p5=int((~hors & (sl < .5)).sum()),
                         sens_haute_mediane_hors=float(np.median(sh[sousb]))),
                 mal_identifie_sujet=dict(definition='au moins un profil ouvert parmi les parametres non a la borne',
                                          borne=fisher(autres.any(1), suj), hors=fisher(autres.any(1), hors)))
        res[mode] = r
        pd.DataFrame(dict(partition=[i[0] for i in U.index], indice=[i[1] for i in U.index], borne=suj, hors_intervalle=hors,
                          sensibilite=s0, sensibilite_kI_bas=sl, sensibilite_kI_haut=sh, profils_ouverts=O_.sum(1),
                          profils_ouverts_non_borne=autres.sum(1), non_borne=dispo)).to_csv(S / f'H_SUJETS_{mode}.csv', index=False)
    ecrire('H_LIEN.json', res); print(json.dumps(res, indent=1, default=float))
