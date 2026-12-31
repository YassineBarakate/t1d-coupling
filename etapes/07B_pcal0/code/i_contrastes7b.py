"""Contrastes de l'etape 7B, aux deux criteres preenregistres. python i_contrastes7b.py [DEV|VALIDATION]

Ne tourne qu'apres h_placebo7b.py : le plancher de placebo est lu AVANT tout contraste entre bras, et
le script s'arrete si sorties\\PLANCHER_7B.json n'existe pas.

Les deux criteres sont calcules et rapportes tous les deux, dans l'ordre declare :

  1. PLANCHER DE PLACEBO APPARIE, 6 contre 6, 462 coupes. Deux seuils, comme en 6C et a l'etape 7 :
       * preenregistre (formulation litterale du mandat) : mesurable si |effet| > plancher / 2 ;
       * etape 5, le conservateur : NON MESURABLE si plancher > |effet| / 2.
     Et deux planchers : celui de la fenetre consideree (employe) et celui de 60-90-120 (celui de 6C).

  2. TEST T APPARIE PAR GRAINE. C'est lui qui porte les verdicts, puisqu'un plancher ne sait pas
     etablir une absence de difference :
       * contraste 1, NON-INFERIORITE de Pcal0 contre D sur 60-90-120 : ETABLIE si la borne basse de
         l'IC 95 % des douze gains est strictement superieure a -1.1375 %. RAPPORTE SEPAREMENT : le
         mandant a retire le 2026-12-27 la double condition qui le liait aux lectures. Il n'est la
         condition d'AUCUNE lecture ; les lectures dependent de la part de lambda seule, calculee par
         k_partage7b.py.
       * contraste 2, Pcal0 contre Pcal sur 60-90-120 : pas de seuil, l'effet et son IC 95 %.
       * contraste 3, le profil aux sept horizons, pour voir si retirer lambda DEPLACE la bascule.
       * contraste 4, Pcal contre D : reprise de continuite, qui doit redonner les quatre valeurs
         inscrites au verrou.
     Holm sur les sept horizons ; la fenetre longue reste hors correction.

Sorties : RESULTATS_7B.csv, CONTRASTES_7B.csv, PROFIL_HORIZON_7B.csv, sorties\\JUGEMENT_{part}_7B.json
"""
from commun7b import *
from stat6c import contraste, lecture, verifier_identite, NB
from h_placebo7b import mard, FEN
from scipy import stats
import sys

PAIRES = [('Pcal0', 'D', 'declare', 'non-inferiorite du couplage contraint sans terme de physique'),
          ('Pcal0', 'Pcal', 'principal', 'ce que vaut lambda, toutes choses egales par ailleurs'),
          ('Pcal', 'D', 'reprise', 'le couplage contraint complet : reprise de 6C et de l etape 7'),
          ('Pcal0', 'persistance', 'reference', 'Pcal0 contre persistance'),
          ('Pcal', 'persistance', 'reference', 'Pcal contre persistance'),
          ('D', 'persistance', 'reference', 'sans prior contre persistance')]

BRAS_CONTRASTES = ('D', 'Pcal', 'Pcal0')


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
    p = verifier('PROTOCOLE_7B'); verifier_identite(); verrous_bien_places()
    prev = lire(V / 'CONTRASTES_PREVUS_7B.json')
    f = S / 'PLANCHER_7B.json'
    assert f.exists(), ('le plancher de placebo doit etre calcule AVANT les contrastes : '
                        'lancer h_placebo7b.py')
    pl = lire(f)

    def plancher(tem, bras, fen):
        d = pl['planchers'].get(f'{part}|{tem}|{bras}|{fen}')
        return float(d['plancher']) if d else 0.

    assert any(c.startswith(f'{part}|apparie_6c6|') for c in pl['planchers']), \
        f'aucun plancher apparie pour {part}'
    print(f'--- plancher apparie 6c6 lu AVANT les contrastes ({part}), fenetre 60-90-120 :',
          {b: round(plancher('apparie_6c6', b, '60-90-120'), 4) for b in BRAS_CONTRASTES})

    det = mard(part)
    pf = P / part / 'mard_sujets_persistance.npz'
    if pf.exists():
        Z = np.load(pf); det['persistance'] = {0: Z[Z.files[0]]}
    graines = sorted(GRAINES)
    for b in BRAS_CONTRASTES:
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
                             mesurable=mes,
                             lecture=lecture(g, lo, hi) if mes == 'mesurable' else 'NON MESURABLE',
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
    cf = O / 'CONTRASTES_7B.csv'
    if cf.exists():
        anc = pd.read_csv(cf, encoding='utf-8-sig')
        pd.concat([anc[anc.partition != part], CT], ignore_index=True).to_csv(
            cf, index=False, encoding='utf-8-sig')
    else:
        CT.to_csv(cf, index=False, encoding='utf-8-sig')

    # ---- profil par horizon : le contraste 3 du verrou
    PR = CT[(CT.horizon != '60-90-120') & (CT.role.isin(['declare', 'principal', 'reprise']))].copy()
    PR['horizon_min'] = PR.horizon.astype(int)
    pf2 = O / 'PROFIL_HORIZON_7B.csv'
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
        T = pd.read_csv(S / 'DEV_COMPLET_7B.csv', encoding='utf-8-sig')
        mes_c = [c for c in ('MARD', 'MAE', 'RMSE', 'biais', 'MARD_hypo', 'MARD_hyper') if c in T.columns]
        moy = T[T.bras != 'persistance'].groupby(['bras', 'nt', 'w', 'horizon'])[mes_c].mean().reset_index()
        moy['graine'] = 'moyenne'
        R = pd.concat([T, moy], ignore_index=True).sort_values(['bras', 'nt', 'w', 'horizon', 'graine'])
        R.to_csv(O / 'RESULTATS_7B.csv', index=False, encoding='utf-8-sig')

    # ================================================================ les verdicts preenregistres
    c1 = CT[(CT.contraste == 'Pcal0 contre D') & (CT.horizon == '60-90-120')].iloc[0]
    c2 = CT[(CT.contraste == 'Pcal0 contre Pcal') & (CT.horizon == '60-90-120')].iloc[0]
    c4 = CT[(CT.contraste == 'Pcal contre D') & (CT.horizon == '60-90-120')].iloc[0]

    ni = bool(float(c1.t_IC_bas) > -MARGE_NI)
    sup_long = bool(float(c1.t_IC_bas) > 0)

    # --- contraste 4 : les quatre valeurs du verrou doivent se retrouver
    att = prev['contrastes'][3]['attendu']
    cle_b = f'{part}_bootstrap'; cle_t = f'{part}_test_t'
    rep = dict(attendu_bootstrap=att[cle_b], obtenu_bootstrap=float(c4.gain_relatif_pct),
               attendu_test_t=att[cle_t], obtenu_test_t=float(c4.t_gain_moyen_pct))
    rep['ecart_bootstrap'] = round(rep['obtenu_bootstrap'] - rep['attendu_bootstrap'], 9)
    rep['ecart_test_t'] = round(rep['obtenu_test_t'] - rep['attendu_test_t'], 9)
    rep['concorde'] = bool(abs(rep['ecart_bootstrap']) <= 5e-6 and abs(rep['ecart_test_t']) <= 5e-6)

    # --- bascule : ou le gain change-t-il de signe, pour Pcal et pour Pcal0 ?
    bascules = {}
    for nom_c in ('Pcal contre D', 'Pcal0 contre D'):
        s = CT[(CT.contraste == nom_c) & (CT.horizon != '60-90-120')].copy()
        s['h'] = s.horizon.astype(int); s = s.sort_values('h')
        sg = np.sign(s.t_gain_moyen_pct.values)
        ch = [f'{int(s.h.values[i])}->{int(s.h.values[i + 1])}' for i in range(len(sg) - 1)
              if sg[i] != sg[i + 1]]
        bascules[nom_c] = dict(signes={str(int(h)): float(v) for h, v in zip(s.h, s.t_gain_moyen_pct)},
                               changements_de_signe=ch, nombre=len(ch))

    def resume(r):
        return {c: (r[c] if isinstance(r[c], str) else float(r[c]))
                for c in ('contraste', 'horizon', 'MARD_a', 'MARD_b', 'gain_relatif_pct', 'IC95_bas',
                          'IC95_haut', 'p_bootstrap', 'sujets_ameliores_pct', 'plancher_fenetre_pct',
                          'plancher_long_pct', 'mesurable', 'lecture', 'mesurable_etape5',
                          'lecture_etape5', 't_gain_moyen_pct', 't_ecart_type', 't_IC_bas', 't_IC_haut',
                          't_p_brut', 't_p_holm', 't_graines_positives', 't_graines_negatives')}

    ecrire(S / f'JUGEMENT_{part}_7B.json', dict(
        quand=maintenant(), partition=part, sujets=k, graines=graines, tirages=NB,
        placebo_avant_tout='le plancher apparie 6c6 a ete calcule et ecrit par h_placebo7b.py avant '
                           'que le moindre contraste entre bras ne soit lu',
        plancher_apparie_par_bras_pct={f'{b}|{fn}': round(plancher('apparie_6c6', b, fn), 5)
                                       for b in BRAS_CONTRASTES for fn, _ in FEN},
        contraste_1_non_inferiorite=dict(
            marge_pct=MARGE_NI, regle=prev['contrastes'][0]['regle'],
            statut=prev['contrastes'][0]['statut'],
            borne_basse_IC95=float(c1.t_IC_bas), etablie=ni,
            strictement_superieur=sup_long, **resume(c1)),
        contraste_2_Pcal0_contre_Pcal=dict(regle=prev['contrastes'][1]['regle'], **resume(c2)),
        contraste_3_bascule=dict(question=prev['contrastes'][2]['question'], **bascules),
        contraste_4_reprise=dict(regle=prev['contrastes'][3]['regle'], **rep, **resume(c4)),
        lecture_du_partage='calculee par k_partage7b.py, a partir de la part de lambda SEULE. Ce '
                           'jugement-ci ne la prejuge pas.',
        deux_seuils=dict(preenregistre='mesurable si |effet| > plancher / 2',
                         etape5='mesurable si |effet| >= 2 * plancher, le plus exigeant des deux',
                         concordent=bool(c1.mesurable == c1.mesurable_etape5
                                         and c2.mesurable == c2.mesurable_etape5)),
        VALIDATION=('fermee : ce jugement ne porte que sur DEV' if part == 'DEV'
                    else 'ouverte une seule fois, apres le gel consigne dans VERROU_7B.json')))

    print()
    print(CT[CT.horizon == '60-90-120'][
        ['contraste', 'role', 'MARD_a', 'MARD_b', 'gain_relatif_pct', 'IC95_bas', 'IC95_haut',
         'sujets_ameliores_pct', 'mesurable', 'lecture']].to_string(index=False))
    print()
    print('--- critere 2, test t apparie par graine')
    print(CT[CT.horizon == '60-90-120'][
        ['contraste', 't_gain_moyen_pct', 't_ecart_type', 't_IC_bas', 't_IC_haut',
         't_p_brut', 't_graines_positives', 't_graines_negatives']].to_string(index=False))
    print()
    print(f'contraste 1, NON-INFERIORITE (marge -{MARGE_NI} %) : borne basse {float(c1.t_IC_bas):.5f} '
          f'-> {"ETABLIE" if ni else "NON ETABLIE"}'
          f'{" (strictement superieur)" if sup_long else ""}   [rapporte SEPAREMENT]')
    print(f'contraste 2, Pcal0 contre Pcal : gain {float(c2.t_gain_moyen_pct):.5f} %, IC '
          f'[{float(c2.t_IC_bas):.5f} ; {float(c2.t_IC_haut):.5f}], '
          f'{int(c2.t_graines_positives)}/{len(graines)} graines favorables')
    print(f'contraste 4, reprise Pcal contre D : bootstrap {rep["obtenu_bootstrap"]:.5f} contre '
          f'{rep["attendu_bootstrap"]} attendu (ecart {rep["ecart_bootstrap"]:+.9f}), test t '
          f'{rep["obtenu_test_t"]:.5f} contre {rep["attendu_test_t"]} (ecart {rep["ecart_test_t"]:+.9f})'
          f' -> {"CONCORDE" if rep["concorde"] else "ECART A SIGNALER"}')
    print('contraste 3, bascules :', {c: v['changements_de_signe'] for c, v in bascules.items()})
