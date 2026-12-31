"""Contrastes de l'etape 6C, aux deux criteres preenregistres. python u_contrastes6c.py [DEV|VALIDATION]

Ne tourne qu'apres t_placebo6c.py : le plancher de placebo est lu AVANT tout contraste entre bras, et le
script s'arrete si sorties\\PLANCHER_6C.json n'existe pas.

Les deux criteres sont calcules et rapportes tous les deux, dans l'ordre declare :

  1. PLANCHER DE PLACEBO APPARIE, 6 contre 6 — verdict officiel. Deux seuils sont rapportes, parce que
     le mandat et l'etape 5 ne formulent pas la comparaison de la meme facon :
       * seuil preenregistre dans CONTRASTES_PREVUS_6C.json, formulation litterale du mandat 6C :
         mesurable si |effet| > plancher / 2 ;
       * seuil de l'etape 5, celui que le mandat qualifie de conservateur :
         NON MESURABLE si plancher > |effet| / 2, c'est-a-dire mesurable si |effet| >= 2 * plancher.
     Le second est quatre fois plus exigeant que le premier. Les deux colonnes figurent dans le CSV ;
     la colonne `lecture` suit le seuil PREENREGISTRE, et `lecture_etape5` le seuil conservateur.

  2. TEST T APPARIE PAR GRAINE — rapporte a cote, jamais substitue. Pour chaque graine, le gain relatif
     est calcule sur la moyenne des sujets, puis un test t sur les douze gains, avec IC 95 %, p brut,
     p corrige par Holm sur les sept horizons, et les comptes de signes.

Sorties : RESULTATS_6C.csv, CONTRASTES_6C.csv, PROFIL_HORIZON_6C.csv, sorties\\JUGEMENT_{part}_6C.json
"""
from commun6c import *
from stat6c import contraste, lecture, verifier_identite, NB
from t_placebo6c import mard
from scipy import stats
import sys

PAIRES = [('Pord', 'Pcal', 'principal', 'la contrainte d ordre ameliore-t-elle l utilite du prior ?'),
          ('Pord', 'D', 'secondaire', 'la physique cesse-t-elle de nuire ?'),
          ('Pcal', 'D', 'reprise', 'le prior non contraint, aux douze graines de 6C'),
          ('Pord', 'persistance', 'reference', 'prior contraint contre persistance'),
          ('Pcal', 'persistance', 'reference', 'prior de 3C contre persistance'),
          ('D', 'persistance', 'reference', 'sans prior contre persistance')]


def holm(p):
    """p corriges par Holm, dans l'ordre d'entree."""
    p = np.asarray(p, float); o = np.argsort(p); m = len(p)
    c = np.empty(m); courant = 0.
    for r, i in enumerate(o):
        courant = max(courant, (m - r) * p[i])
        c[i] = min(1., courant)
    return c


def test_t(ga):
    """Test t apparie sur les gains par graine. ga : (n_graines,) en points de %."""
    n = len(ga)
    if n < 2:
        return dict(n=n, moyenne=float('nan'), ecart_type=float('nan'), IC_bas=float('nan'),
                    IC_haut=float('nan'), t=float('nan'), p=float('nan'), positifs=0, negatifs=0)
    m = float(np.mean(ga)); sd = float(np.std(ga, ddof=1))
    se = sd / np.sqrt(n); tc = float(stats.t.ppf(.975, n - 1))
    t = m / se if se > 0 else np.inf * np.sign(m)
    p = float(2 * stats.t.sf(abs(t), n - 1)) if se > 0 else 0.
    return dict(n=n, moyenne=m, ecart_type=sd, IC_bas=m - tc * se, IC_haut=m + tc * se,
                t=float(t), p=p, positifs=int((ga > 0).sum()), negatifs=int((ga < 0).sum()))


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    p = verifier('PROTOCOLE_6C'); verifier_identite()
    prev = lire(O / 'CONTRASTES_PREVUS_6C.json')
    f = S / 'PLANCHER_6C.json'
    assert f.exists(), 'le plancher de placebo doit etre calcule AVANT les contrastes : lancer t_placebo6c.py'
    pl = lire(f)
    planchers = {c.split('|')[2]: v['plancher'] for c, v in pl['planchers'].items()
                 if c.startswith(f'{part}|apparie_6c6|')}
    pl5 = {c.split('|')[2]: v['plancher'] for c, v in pl['planchers'].items()
           if c.startswith(f'{part}|paires|')}
    assert planchers, f'aucun plancher apparie pour {part}'
    print(f'--- plancher apparie 6c6 lu AVANT les contrastes ({part}) :',
          {b: round(v, 4) for b, v in sorted(planchers.items())})

    det = mard(part)
    pf = P / part / 'mard_sujets_persistance.npz'
    if pf.exists():
        Z = np.load(pf); det['persistance'] = {0: Z[Z.files[0]]}
    graines = [int(s) for s in prev['graines']]
    Mo = {b: np.mean([g[s] for s in sorted(g)], 0) for b, g in det.items()}
    for b in BRAS:
        assert sorted(det[b]) == sorted(graines), f'{b} : graines manquantes'
    k = len(Mo['D'])
    ix = np.random.default_rng(G).integers(0, k, (NB, k))        # memes tirages que le placebo
    print(f'    {k} sujets, {NB} tirages, {len(graines)} graines par bras')

    FEN = [('60-90-120', LONG), *[(str(h), slice(j, j + 1)) for j, h in enumerate(H)]]
    C = []
    for a, b, role, quoi in PAIRES:
        if b not in Mo:
            print('absent, ignore :', b); continue
        bloc = []
        for nom, sel in FEN:
            u, v = Mo[a][:, sel].mean(1), Mo[b][:, sel].mean(1)
            g, lo, hi, pv, _ = contraste(u, v, ix)
            sol = max(planchers.get(a, 0.), planchers.get(b, 0.))
            sol5 = max(pl5.get(a, 0.), pl5.get(b, 0.))
            mes = 'mesurable' if abs(g) > sol / 2 else 'NON MESURABLE'
            mes5 = 'NON MESURABLE' if sol > abs(g) / 2 else 'mesurable'
            # ---- critere 2 : gain par graine, seulement quand les deux bras ont des graines
            if b == 'persistance':
                tt = test_t([])
            else:
                ga = np.array([100 * (1 - det[a][s][:, sel].mean(1).mean() / det[b][s][:, sel].mean(1).mean())
                               for s in graines])
                tt = test_t(ga)
            bloc.append(dict(contraste=f'{a} contre {b}', role=role, quoi=quoi, horizon=nom,
                             sujets=k, tirages=NB, graines=len(graines),
                             MARD_a=round(float(u.mean()), 9), MARD_b=round(float(v.mean()), 9),
                             gain_relatif_pct=round(float(g), 5), IC95_bas=round(float(lo), 5),
                             IC95_haut=round(float(hi), 5), p_bootstrap=round(float(pv), 5),
                             sujets_ameliores_pct=round(100 * float((u < v).mean()), 2),
                             plancher_apparie_pct=round(float(sol), 5),
                             plancher_paires_pct=round(float(sol5), 5),
                             mesurable=mes, lecture=lecture(g, lo, hi) if mes == 'mesurable' else 'NON MESURABLE',
                             mesurable_etape5=mes5,
                             lecture_etape5=lecture(g, lo, hi) if mes5 == 'mesurable' else 'NON MESURABLE',
                             t_gain_moyen_pct=round(tt['moyenne'], 5), t_ecart_type=round(tt['ecart_type'], 5),
                             t_IC_bas=round(tt['IC_bas'], 5), t_IC_haut=round(tt['IC_haut'], 5),
                             t_statistique=round(tt['t'], 4), t_p_brut=tt['p'],
                             t_graines_positives=tt['positifs'], t_graines_negatives=tt['negatifs']))
        # ---- Holm sur les SEPT horizons, la fenetre longue restant hors correction
        idx = [i for i, r in enumerate(bloc) if r['horizon'] != '60-90-120']
        ps = [bloc[i]['t_p_brut'] for i in idx]
        if np.all(np.isfinite(ps)):
            for i, c7 in zip(idx, holm(ps)):
                bloc[i]['t_p_holm'] = float(c7)
        for i, r in enumerate(bloc):
            r.setdefault('t_p_holm', float('nan'))
            r['t_p_brut'] = round(r['t_p_brut'], 8) if np.isfinite(r['t_p_brut']) else float('nan')
            r['t_p_holm'] = round(r['t_p_holm'], 8) if np.isfinite(r['t_p_holm']) else float('nan')
        C += bloc

    CT = pd.DataFrame(C)
    CT.insert(0, 'partition', part)
    cf = O / 'CONTRASTES_6C.csv'
    if cf.exists():
        anc = pd.read_csv(cf, encoding='utf-8-sig')
        pd.concat([anc[anc.partition != part], CT], ignore_index=True).to_csv(
            cf, index=False, encoding='utf-8-sig')
    else:
        CT.to_csv(cf, index=False, encoding='utf-8-sig')

    # ---- profil par horizon, les deux contrastes du prior
    PR = CT[(CT.horizon != '60-90-120') & (CT.role.isin(['principal', 'secondaire', 'reprise']))].copy()
    PR['partition'] = part
    PR['horizon_min'] = PR.horizon.astype(int)
    pf2 = O / 'PROFIL_HORIZON_6C.csv'
    cols = ['partition', 'contraste', 'role', 'horizon_min', 'MARD_a', 'MARD_b', 'gain_relatif_pct',
            'IC95_bas', 'IC95_haut', 'sujets_ameliores_pct', 'plancher_apparie_pct', 'mesurable',
            'lecture', 'mesurable_etape5', 'lecture_etape5', 't_gain_moyen_pct', 't_IC_bas', 't_IC_haut',
            't_p_brut', 't_p_holm', 't_graines_positives', 't_graines_negatives']
    PR = PR[cols].sort_values(['contraste', 'horizon_min'])
    if pf2.exists():
        anc = pd.read_csv(pf2, encoding='utf-8-sig')
        PR = pd.concat([anc[anc.partition != part], PR], ignore_index=True)
    PR.to_csv(pf2, index=False, encoding='utf-8-sig')

    # ---- RESULTATS : toutes les mesures par reseau, plus la moyenne des graines. VALIDATION_6C.csv est
    # ecrit par w_validation6c.py, qui y ajoute les seuils descriptifs : il n est pas touche ici.
    if part == 'DEV':
        T = pd.read_csv(S / 'DEV_COMPLET_6C.csv', encoding='utf-8-sig')
        mes_c = [c for c in ('MARD', 'MAE', 'RMSE', 'biais', 'MARD_hypo', 'MARD_hyper') if c in T.columns]
        moy = T[T.bras != 'persistance'].groupby(['bras', 'nt', 'w', 'horizon'])[mes_c].mean().reset_index()
        moy['graine'] = 'moyenne'
        R = pd.concat([T, moy], ignore_index=True).sort_values(['bras', 'nt', 'w', 'horizon', 'graine'])
        R.to_csv(O / 'RESULTATS_6C.csv', index=False, encoding='utf-8-sig')

    pr_ = CT[(CT.role == 'principal') & (CT.horizon == '60-90-120')].iloc[0]
    se_ = CT[(CT.role == 'secondaire') & (CT.horizon == '60-90-120')].iloc[0]

    def resume(r):
        return {c: (r[c] if isinstance(r[c], str) else float(r[c]))
                for c in ('contraste', 'horizon', 'MARD_a', 'MARD_b', 'gain_relatif_pct', 'IC95_bas',
                          'IC95_haut', 'p_bootstrap', 'sujets_ameliores_pct', 'plancher_apparie_pct',
                          'mesurable', 'lecture', 'mesurable_etape5', 'lecture_etape5',
                          't_gain_moyen_pct', 't_IC_bas', 't_IC_haut', 't_p_brut',
                          't_graines_positives', 't_graines_negatives')}

    # ---- laquelle des quatre lectures du mandat s applique, selon les regles de 3B appliquees aux
    # deux contrastes : le principal dit Pord contre Pcal, le secondaire dit Pord contre D.
    lp, ls = str(pr_.lecture), str(se_.lecture)
    if lp == 'NON MESURABLE':
        quelle = dict(condition='contraste principal NON MESURABLE',
                      conclusion='aucune des quatre lectures ne s applique : rien n est conclu')
    elif lp == 'BENEFICE' and ls in ('BENEFICE', 'EQUIVALENCE'):
        quelle = prev['lectures'][0]
    elif lp == 'BENEFICE' and ls in ('PERTE', 'INDETERMINE'):
        quelle = prev['lectures'][1]
    elif lp == 'EQUIVALENCE':
        quelle = prev['lectures'][2]
    elif lp == 'PERTE':
        quelle = prev['lectures'][3]
    else:
        quelle = dict(condition=f'principal {lp}, secondaire {ls}',
                      conclusion='aucune des quatre lectures ne s applique telle quelle')
    quelle = dict(quelle, lecture_principal=lp, lecture_secondaire=ls)
    ecrire(S / f'JUGEMENT_{part}_6C.json', dict(
        quand=maintenant(), partition=part, sujets=k, graines=graines, tirages=NB,
        placebo_avant_tout='le plancher apparie 6c6 a ete calcule et ecrit par t_placebo6c.py avant que '
                           'le moindre contraste entre bras ne soit lu',
        plancher_apparie_par_bras_pct=planchers, plancher_paires_par_bras_pct=pl5,
        contraste_principal=resume(pr_), contraste_secondaire=resume(se_),
        lecture_du_mandat=quelle,
        deux_seuils=dict(preenregistre='mesurable si |effet| > plancher / 2',
                         etape5='mesurable si |effet| >= 2 * plancher, le plus exigeant des deux',
                         concordent=bool(pr_.mesurable == pr_.mesurable_etape5
                                         and se_.mesurable == se_.mesurable_etape5)),
        VALIDATION=('fermee : ce jugement ne porte que sur DEV' if part == 'DEV'
                    else 'ouverte une seule fois, apres le gel consigne dans VERROU_6C.json')))

    print()
    print(CT[CT.horizon == '60-90-120'][
        ['contraste', 'role', 'MARD_a', 'MARD_b', 'gain_relatif_pct', 'IC95_bas', 'IC95_haut',
         'sujets_ameliores_pct', 'mesurable', 'lecture']].to_string(index=False))
    print()
    print('--- critere 2, test t apparie par graine, fenetre 60-90-120')
    print(CT[CT.horizon == '60-90-120'][
        ['contraste', 't_gain_moyen_pct', 't_ecart_type', 't_IC_bas', 't_IC_haut', 't_statistique',
         't_p_brut', 't_graines_positives', 't_graines_negatives']].to_string(index=False))
    print()
    print('lecture du mandat qui s applique :', quelle['condition'], '->', quelle['conclusion'])
