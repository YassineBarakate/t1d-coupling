"""Contrastes de l'etape 7, aux deux criteres preenregistres. python i_contrastes7.py [DEV|VALIDATION]

Ne tourne qu'apres h_placebo7.py : le plancher de placebo est lu AVANT tout contraste entre bras, et le
script s'arrete si sorties\\PLANCHER_7.json n'existe pas.

Les deux criteres sont calcules et rapportes tous les deux, dans l'ordre declare :

  1. PLANCHER DE PLACEBO APPARIE, 6 contre 6, 462 coupes. Deux seuils, comme en 6C :
       * preenregistre (formulation litterale du mandat) : mesurable si |effet| > plancher / 2 ;
       * etape 5, le conservateur : NON MESURABLE si plancher > |effet| / 2.
     Et deux planchers : celui de la fenetre consideree (employe) et celui de 60-90-120 (celui de 6C).

  2. TEST T APPARIE PAR GRAINE. C'EST LUI QUI PORTE LES DEUX VERDICTS PREENREGISTRES, puisqu'un
     plancher ne sait pas etablir une absence de difference :
       * contraste 1, NON-INFERIORITE de Pin contre D sur 60-90-120 : ETABLIE si la borne basse de
         l'IC 95 % des douze gains est strictement superieure a -1.1375 % ;
       * contraste 2, SUPERIORITE de Pin contre D a 5 min : succes si le gain moyen est positif,
         separable de zero par le test t, et vaut au moins 5.6 %.
     Holm sur les sept horizons ; la fenetre longue reste hors correction.

Sorties : RESULTATS_7.csv, CONTRASTES_7.csv, PROFIL_HORIZON_7.csv, sorties\\JUGEMENT_{part}_7.json
"""
from commun7 import *
from stat6c import contraste, lecture, verifier_identite, NB
from h_placebo7 import mard, FEN
from scipy import stats
import sys

PAIRES = [('Pin', 'D', 'principal', 'le couplage informatif supprime-t-il la perte longue ?'),
          ('Pin', 'Pcal', 'secondaire', 'le couplage informatif bat-il le contraint ?'),
          ('Pcal', 'D', 'reprise', 'le couplage contraint, aux douze graines : reprise de 6C'),
          ('Pin', 'persistance', 'reference', 'couplage informatif contre persistance'),
          ('Pcal', 'persistance', 'reference', 'couplage contraint contre persistance'),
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
    p = verifier('PROTOCOLE_7'); verifier_identite()
    prev = lire(V / 'CONTRASTES_PREVUS_7.json')
    f = S / 'PLANCHER_7.json'
    assert f.exists(), 'le plancher de placebo doit etre calcule AVANT les contrastes : lancer h_placebo7.py'
    pl = lire(f)

    def plancher(tem, bras, fen):
        d = pl['planchers'].get(f'{part}|{tem}|{bras}|{fen}')
        return float(d['plancher']) if d else 0.

    assert any(c.startswith(f'{part}|apparie_6c6|') for c in pl['planchers']), \
        f'aucun plancher apparie pour {part}'
    print(f'--- plancher apparie 6c6 lu AVANT les contrastes ({part}), fenetre 60-90-120 :',
          {b: round(plancher('apparie_6c6', b, '60-90-120'), 4) for b in BRAS})

    det = mard(part)
    pf = P / part / 'mard_sujets_persistance.npz'
    if pf.exists():
        Z = np.load(pf); det['persistance'] = {0: Z[Z.files[0]]}
    graines = sorted(GRAINES)
    for b in BRAS:
        assert sorted(det[b]) == graines, f'{b} : graines manquantes'
    Mo = {b: np.mean([g[s] for s in sorted(g)], 0) for b, g in det.items()}
    k = len(Mo['D'])
    ix = np.random.default_rng(G).integers(0, k, (NB, k))        # memes tirages que le placebo
    print(f'    {k} sujets, {NB} tirages, {len(graines)} graines par bras')

    C = []
    for a, b, role, quoi in PAIRES:
        if b not in Mo:
            print('absent, ignore :', b); continue
        bloc = []
        for nom, sel in FEN:
            u, v = Mo[a][:, sel].mean(1), Mo[b][:, sel].mean(1)
            g, lo, hi, pv, _ = contraste(u, v, ix)
            sol = max(plancher('apparie_6c6', a, nom), plancher('apparie_6c6', b, nom))
            sol_l = max(plancher('apparie_6c6', a, '60-90-120'), plancher('apparie_6c6', b, '60-90-120'))
            sol5 = max(plancher('paires', a, nom), plancher('paires', b, nom))
            mes = 'mesurable' if abs(g) > sol / 2 else 'NON MESURABLE'
            mes5 = 'NON MESURABLE' if sol > abs(g) / 2 else 'mesurable'
            mes_l = 'mesurable' if abs(g) > sol_l / 2 else 'NON MESURABLE'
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
                             plancher_fenetre_pct=round(float(sol), 5),
                             plancher_long_pct=round(float(sol_l), 5),
                             plancher_paires_pct=round(float(sol5), 5),
                             mesurable=mes, lecture=lecture(g, lo, hi) if mes == 'mesurable' else 'NON MESURABLE',
                             mesurable_plancher_long=mes_l,
                             mesurable_etape5=mes5,
                             lecture_etape5=lecture(g, lo, hi) if mes5 == 'mesurable' else 'NON MESURABLE',
                             t_gain_moyen_pct=round(tt['moyenne'], 5), t_ecart_type=round(tt['ecart_type'], 5),
                             t_IC_bas=round(tt['IC_bas'], 5), t_IC_haut=round(tt['IC_haut'], 5),
                             t_statistique=round(tt['t'], 4), t_p_brut=tt['p'],
                             t_graines_positives=tt['positifs'], t_graines_negatives=tt['negatifs']))
        idx = [i for i, r in enumerate(bloc) if r['horizon'] != '60-90-120']
        ps = [bloc[i]['t_p_brut'] for i in idx]
        if np.all(np.isfinite(ps)):
            for i, c7 in zip(idx, holm(ps)):
                bloc[i]['t_p_holm'] = float(c7)
        for r in bloc:
            r.setdefault('t_p_holm', float('nan'))
            r['t_p_brut'] = round(r['t_p_brut'], 8) if np.isfinite(r['t_p_brut']) else float('nan')
            r['t_p_holm'] = round(r['t_p_holm'], 8) if np.isfinite(r['t_p_holm']) else float('nan')
        C += bloc

    CT = pd.DataFrame(C); CT.insert(0, 'partition', part)
    cf = O / 'CONTRASTES_7.csv'
    if cf.exists():
        anc = pd.read_csv(cf, encoding='utf-8-sig')
        pd.concat([anc[anc.partition != part], CT], ignore_index=True).to_csv(
            cf, index=False, encoding='utf-8-sig')
    else:
        CT.to_csv(cf, index=False, encoding='utf-8-sig')

    # ---- profil par horizon : les contrastes du couplage
    PR = CT[(CT.horizon != '60-90-120') & (CT.role.isin(['principal', 'secondaire', 'reprise']))].copy()
    PR['horizon_min'] = PR.horizon.astype(int)
    pf2 = O / 'PROFIL_HORIZON_7.csv'
    cols = ['partition', 'contraste', 'role', 'horizon_min', 'MARD_a', 'MARD_b', 'gain_relatif_pct',
            'IC95_bas', 'IC95_haut', 'sujets_ameliores_pct', 'plancher_fenetre_pct', 'mesurable',
            'lecture', 'mesurable_etape5', 'lecture_etape5', 't_gain_moyen_pct', 't_IC_bas', 't_IC_haut',
            't_p_brut', 't_p_holm', 't_graines_positives', 't_graines_negatives']
    PR = PR[cols].sort_values(['contraste', 'horizon_min'])
    if pf2.exists():
        anc = pd.read_csv(pf2, encoding='utf-8-sig')
        PR = pd.concat([anc[anc.partition != part], PR], ignore_index=True)
    PR.to_csv(pf2, index=False, encoding='utf-8-sig')

    if part == 'DEV':
        T = pd.read_csv(S / 'DEV_COMPLET_7.csv', encoding='utf-8-sig')
        mes_c = [c for c in ('MARD', 'MAE', 'RMSE', 'biais', 'MARD_hypo', 'MARD_hyper') if c in T.columns]
        moy = T[T.bras != 'persistance'].groupby(['bras', 'nt', 'w', 'horizon'])[mes_c].mean().reset_index()
        moy['graine'] = 'moyenne'
        R = pd.concat([T, moy], ignore_index=True).sort_values(['bras', 'nt', 'w', 'horizon', 'graine'])
        R.to_csv(O / 'RESULTATS_7.csv', index=False, encoding='utf-8-sig')

    # ================================================================ les deux verdicts preenregistres
    c1 = CT[(CT.contraste == 'Pin contre D') & (CT.horizon == '60-90-120')].iloc[0]
    c2 = CT[(CT.contraste == 'Pin contre D') & (CT.horizon == '5')].iloc[0]

    ni = bool(float(c1.t_IC_bas) > -MARGE_NI)
    sup_long = bool(float(c1.t_IC_bas) > 0)
    court = dict(positif=bool(float(c2.t_gain_moyen_pct) > 0),
                 separable_brut=bool(float(c2.t_p_brut) < .05),
                 separable_holm=bool(float(c2.t_p_holm) < .05),
                 atteint_seuil=bool(float(c2.t_gain_moyen_pct) >= SEUIL_COURT))
    court['succes'] = bool(court['positif'] and court['separable_holm'] and court['atteint_seuil'])

    if sup_long:
        quelle = 'D'
        detail = ('Pin est strictement superieur a D sur 60-90-120 : la borne basse de l IC 95 % des '
                  'douze gains est positive. La lecture D du mandat, non prevue, s applique'
                  + (', et le gain court est conserve, donc la lecture A tient aussi'
                     if court['succes'] else ', mais le gain court n est pas conserve'))
    elif ni and court['succes']:
        quelle = 'A'; detail = 'non-inferiorite etablie a long terme ET gain court conserve'
    elif ni:
        quelle = 'B'; detail = ('non-inferiorite etablie a long terme, gain court NON conserve : '
                                + ', '.join(c for c, v in court.items() if c != 'succes' and not v)
                                + ' en defaut')
    else:
        quelle = 'C'; detail = ('non-inferiorite NON ETABLIE : la borne basse de l IC 95 % des douze '
                                f'gains vaut {float(c1.t_IC_bas):.5f} %, au-dela de la marge de '
                                f'-{MARGE_NI} %')

    def resume(r):
        return {c: (r[c] if isinstance(r[c], str) else float(r[c]))
                for c in ('contraste', 'horizon', 'MARD_a', 'MARD_b', 'gain_relatif_pct', 'IC95_bas',
                          'IC95_haut', 'p_bootstrap', 'sujets_ameliores_pct', 'plancher_fenetre_pct',
                          'plancher_long_pct', 'mesurable', 'lecture', 'mesurable_etape5',
                          'lecture_etape5', 't_gain_moyen_pct', 't_ecart_type', 't_IC_bas', 't_IC_haut',
                          't_p_brut', 't_p_holm', 't_graines_positives', 't_graines_negatives')}

    ecrire(S / f'JUGEMENT_{part}_7.json', dict(
        quand=maintenant(), partition=part, sujets=k, graines=graines, tirages=NB,
        placebo_avant_tout='le plancher apparie 6c6 a ete calcule et ecrit par h_placebo7.py avant que '
                           'le moindre contraste entre bras ne soit lu',
        plancher_apparie_par_bras_pct={f'{b}|{fn}': round(plancher('apparie_6c6', b, fn), 5)
                                       for b in BRAS for fn, _ in FEN},
        contraste_1_non_inferiorite=dict(
            marge_pct=MARGE_NI, regle=prev['contrastes'][0]['regle'],
            borne_basse_IC95=float(c1.t_IC_bas), etablie=ni,
            strictement_superieur=sup_long, **resume(c1)),
        contraste_2_superiorite_courte=dict(
            seuil_pct=SEUIL_COURT, regle=prev['contrastes'][1]['regle'], **court, **resume(c2)),
        contraste_3_Pin_contre_Pcal=resume(
            CT[(CT.contraste == 'Pin contre Pcal') & (CT.horizon == '60-90-120')].iloc[0]),
        reprise_Pcal_contre_D=resume(
            CT[(CT.contraste == 'Pcal contre D') & (CT.horizon == '60-90-120')].iloc[0]),
        lecture_du_mandat=dict(laquelle=quelle, texte=prev['lectures_declarees'][quelle],
                               detail=detail),
        deux_seuils=dict(preenregistre='mesurable si |effet| > plancher / 2',
                         etape5='mesurable si |effet| >= 2 * plancher, le plus exigeant des deux',
                         concordent=bool(c1.mesurable == c1.mesurable_etape5
                                         and c2.mesurable == c2.mesurable_etape5)),
        VALIDATION=('fermee : ce jugement ne porte que sur DEV' if part == 'DEV'
                    else 'ouverte une seule fois, apres le gel consigne dans VERROU_7.json')))

    print()
    print(CT[CT.horizon == '60-90-120'][
        ['contraste', 'role', 'MARD_a', 'MARD_b', 'gain_relatif_pct', 'IC95_bas', 'IC95_haut',
         'sujets_ameliores_pct', 'mesurable', 'lecture']].to_string(index=False))
    print()
    print('--- critere 2, test t apparie par graine')
    print(CT[CT.horizon.isin(['60-90-120', '5'])][
        ['contraste', 'horizon', 't_gain_moyen_pct', 't_ecart_type', 't_IC_bas', 't_IC_haut',
         't_p_brut', 't_p_holm', 't_graines_positives', 't_graines_negatives']].to_string(index=False))
    print()
    print(f'contraste 1, NON-INFERIORITE (marge -{MARGE_NI} %) : borne basse {float(c1.t_IC_bas):.5f} '
          f'-> {"ETABLIE" if ni else "NON ETABLIE"}'
          f'{" (strictement superieur)" if sup_long else ""}')
    print(f'contraste 2, SUPERIORITE a 5 min (seuil {SEUIL_COURT} %) : gain '
          f'{float(c2.t_gain_moyen_pct):.5f} -> {"SUCCES" if court["succes"] else "ECHEC"} '
          f'{ {c: v for c, v in court.items() if c != "succes"} }')
    print(f'lecture du mandat qui s applique : {quelle} — {detail}')
