"""Les quatre contrastes de l'etape 8, sur DEV. python g_contrastes8.py

Ils sont dans verrous\\CONTRASTES_PREVUS_8.json, ecrit avant le balayage. Rien n'est choisi ici.

  1. UKF contre Phi, les 7 horizons et la fenetre longue — bootstrap apparie PAR SUJET, 5 000 tirages,
     convention de 3B. C'est le contraste qui isole l'estimation d'etat.
  2. UKF contre D, fenetre longue — l'UKF est une seule valeur, D en a douze : on le compare a CHACUNE
     des douze, ce qui donne douze differences appariees par sujet, et on applique le test t dessus.
     Le bootstrap contre la moyenne des douze est rapporte a cote.
  3. UKF contre la persistance, les 7 horizons — controle de sante.
  4. Sensibilite de tau : tau de Pcal, Pcal0 et Pin recalcule en remplacant le denominateur
     (Phi - D) par (UKF - D), aux 7 horizons, LES DEUX DENOMINATEURS IMPRIMES.

Et la part comblee f = (Phi - UKF) / (Phi - D) sur 60-90-120, dont depend la lecture A / B / C / D.

L'UKF est DETERMINISTE : pas de graines, donc pas de test t par graine sur lui, et le plancher de
placebo entre graines ne s'applique pas a lui. C'est dit, pas contourne.

Sorties : CONTRASTES_8.csv, TAU_SENSIBILITE_8.csv, sorties\\JUGEMENT_DEV_8.json
"""
from commun8 import *
from stat6c import contraste, lecture, verifier_identite, NB
from scipy import stats

FEN = [('60-90-120', LONG), *[(str(h), slice(j, j + 1)) for j, h in enumerate(H)]]
BRAS_TAU = ('Pcal', 'Pcal0', 'Pin')


def test_t(ga):
    n = len(ga); m = float(np.mean(ga)); sd = float(np.std(ga, ddof=1))
    se = sd / np.sqrt(n); tc = float(stats.t.ppf(.975, n - 1))
    t = m / se if se > 0 else np.inf * np.sign(m)
    return dict(n=n, moyenne=m, ecart_type=sd, IC_bas=m - tc * se, IC_haut=m + tc * se,
                t=float(t), p=float(2 * stats.t.sf(abs(t), n - 1)) if se > 0 else 0.,
                positifs=int((np.asarray(ga) > 0).sum()), negatifs=int((np.asarray(ga) < 0).sum()))


def charge_npz(f, prefixe=None):
    Z = np.load(f)
    return {c: Z[c] for c in Z.files} if prefixe is None else \
        {int(c.split('|')[3]): Z[c] for c in Z.files}


if __name__ == '__main__':
    verifier('REGLAGE_PREVU_8'); verifier('CONTRASTES_PREVUS_8'); verifier('PROTOCOLE_8')
    verifier_identite(); verrous_bien_places()
    prev = lire(V / 'CONTRASTES_PREVUS_8.json')
    diag = lire(O / 'DIAGNOSTIC_FILTRE_8.json')
    assert diag['controle_de_validite']['passe'], \
        'le controle de validite du §5 a echoue : ARRET, rien ne doit etre rapporte aux horizons longs'
    print('controle de validite du §5 : PASSE '
          f'({diag["controle_de_validite"]["MARD_5"]:.4f} < {diag["controle_de_validite"]["seuil_5"]}, '
          f'{diag["controle_de_validite"]["MARD_10"]:.4f} < {diag["controle_de_validite"]["seuil_10"]})')

    # --- les MARD par sujet : l UKF et Phi d ici, les bras et la persistance de 7B et de l etape 7
    M = {}
    for q in ('UKF', 'UKF_g0', 'UKF_libre', 'UKF_libre_g0', 'Phi'):
        M[q] = charge_npz(P / 'DEV' / f'mard_sujets_{q}.npz')[f'{q}|0|0|0']

    # --- LA VARIANTE PRINCIPALE est celle qui a le MARD_long le plus bas sur DEV, designee par
    # f_ukf_dev8 et non par ce script. Arbitrage du mandant du 2026-12-28 : « la revendication est une
    # borne superieure sur ce qu'un filtre peut faire : elle se calcule avec le meilleur concurrent,
    # pas avec celui qui nous arrange. » On la met sous la clef 'UKF' pour que les contrastes
    # verrouilles portent dessus, et on garde les deux variantes nommees pour l'intervalle de f.
    PRINC, AUTRE = diag['variantes']['principal'], diag['variantes']['autre']
    M['UKF_contraint'] = M['UKF']
    M['UKF'] = M[PRINC]
    print(f'variante principale : {PRINC} (MARD_long '
          f'{diag["variantes"]["MARD_long"][PRINC]:.6f} contre '
          f'{diag["variantes"]["MARD_long"][AUTRE]:.6f} pour {AUTRE})')
    DET = {}
    for b, rac in (('D', E7B), ('Pcal', E7B), ('Pcal0', E7B), ('Pin', E7)):
        f = (rac / 'donnees_privees' / 'DEV' / f'mard_sujets_{b}.npz')
        DET[b] = charge_npz(f, 'graine')
        M[b] = np.mean([DET[b][s] for s in sorted(DET[b])], 0)
    fp = E7B / 'donnees_privees' / 'DEV' / 'mard_sujets_persistance.npz'
    M['persistance'] = charge_npz(fp)[np.load(fp).files[0]]
    k = len(M['UKF'])
    ix = np.random.default_rng(G).integers(0, k, (NB, k))
    print(f'{k} sujets | {NB} tirages | bras repris : ' + ', '.join(sorted(DET)))

    # --- Phi recalcule ici contre la valeur publiee
    pub = prev['reference_Phi_DEV']
    ecart_phi = {}
    for nom, sel in FEN:
        v = float(np.nanmean(M['Phi'][:, sel].mean(1)))
        ecart_phi[nom] = dict(recalcule=round(v, 9), publie=pub[nom], ecart=round(v - pub[nom], 9))
    print('  Phi recalcule contre TABLEAU_HORIZONS : ecart max '
          f'{max(abs(d["ecart"]) for d in ecart_phi.values()):.2e} '
          '(les valeurs publiees ne portent que 4 decimales)')

    PAIRES = [('UKF', 'Phi', 'principal', 'isole l estimation d etat : tout le reste est identique'),
              ('UKF', 'D', 'situe', 'l UKF contre le reseau seul'),
              ('UKF', 'persistance', 'sante', 'controle de sante'),
              ('Phi', 'D', 'reference', 'l ecart que tau prend pour denominateur'),
              ('Phi', 'persistance', 'reference', 'Phi contre persistance')]
    C = []
    for a, b, role, quoi in PAIRES:
        for nom, sel in FEN:
            u, v = M[a][:, sel].mean(1), M[b][:, sel].mean(1)
            vu = np.isfinite(u) & np.isfinite(v)
            g, lo, hi, pv, _ = contraste(u, v, ix)
            r = dict(partition='DEV', contraste=f'{a} contre {b}', role=role, quoi=quoi,
                     horizon=nom, sujets=int(vu.sum()), tirages=NB,
                     MARD_a=round(float(np.nanmean(u)), 9), MARD_b=round(float(np.nanmean(v)), 9),
                     gain_relatif_pct=round(float(g), 5), IC95_bas=round(float(lo), 5),
                     IC95_haut=round(float(hi), 5), p_bootstrap=round(float(pv), 5),
                     sujets_ameliores_pct=round(100 * float((u[vu] < v[vu]).mean()), 2),
                     lecture_bootstrap=lecture(g, lo, hi))
            # --- contraste 2 : les douze differences appariees contre chaque graine de D
            if b in DET:
                ga = np.array([100 * (1 - np.nanmean(M[a][:, sel].mean(1))
                                      / np.nanmean(DET[b][s][:, sel].mean(1)))
                               for s in sorted(DET[b])])
                tt = test_t(ga)
                r.update(t_graines=tt['n'], t_gain_moyen_pct=round(tt['moyenne'], 5),
                         t_ecart_type=round(tt['ecart_type'], 5), t_IC_bas=round(tt['IC_bas'], 5),
                         t_IC_haut=round(tt['IC_haut'], 5), t_p=round(tt['p'], 8),
                         t_favorables=tt['positifs'], t_defavorables=tt['negatifs'])
            C.append(r)
    CT = pd.DataFrame(C)
    CT.to_csv(O / 'CONTRASTES_8.csv', index=False, encoding='utf-8-sig')

    # --- contraste 4 : la sensibilite de tau
    TA = []
    for nom, sel in FEN:
        md = float(np.nanmean(M['D'][:, sel].mean(1)))
        for ref in ('Phi', 'UKF'):
            den = float(np.nanmean(M[ref][:, sel].mean(1))) - md
            for b in BRAS_TAU:
                num = float(np.nanmean(M[b][:, sel].mean(1))) - md
                TA.append(dict(partition='DEV', horizon=nom, reference=ref, bras=b,
                               MARD_bras=round(float(np.nanmean(M[b][:, sel].mean(1))), 9),
                               MARD_D=round(md, 9),
                               MARD_reference=round(float(np.nanmean(M[ref][:, sel].mean(1))), 9),
                               numerateur=round(num, 9), denominateur=round(den, 9),
                               tau=round(num / den, 6) if den != 0 else np.nan))
    TT = pd.DataFrame(TA)
    TT.to_csv(O / 'TAU_SENSIBILITE_8.csv', index=False, encoding='utf-8-sig')

    # --- la part comblee et la lecture
    mp = float(np.nanmean(M['Phi'][:, LONG].mean(1)))
    mu = float(np.nanmean(M['UKF'][:, LONG].mean(1)))
    md = float(np.nanmean(M['D'][:, LONG].mean(1)))
    f = part_comblee(mp, mu, md)
    lect = lecture_du_resultat(f)
    print(f'\npart comblee f = ({mp:.6f} - {mu:.6f}) / ({mp:.6f} - {md:.6f}) = {f:.6f} '
          f'-> {100 * f:.2f} %')
    print(f'LECTURE : {lect} — {prev["lectures"][lect]}')
    dem = bool(f > .5)
    print(f'dementi du mandant (f > 0,5) : {dem}')

    # --- f comme INTERVALLE delimite par les deux variantes (point 1 de l arbitrage du mandant) :
    # la contrainte de positivite vaut, sur TRAIN, 4,6 fois l effet que l etape mesure, donc un
    # chiffre unique serait un artefact de ce choix d implementation.
    f_var = {}
    for q in ('UKF_contraint', 'UKF_libre'):
        mq = float(np.nanmean(M[q][:, LONG].mean(1)))
        f_var[q] = dict(MARD_long=round(mq, 9), f=round(part_comblee(mp, mq, md), 6),
                        lecture=lecture_du_resultat(part_comblee(mp, mq, md)))
    f_bas = min(v['f'] for v in f_var.values()); f_haut = max(v['f'] for v in f_var.values())
    lect_bornes = sorted({v['lecture'] for v in f_var.values()})
    meme = bool(len(lect_bornes) == 1)
    # le rapport que le mandant estimait a 4,6 sur TRAIN, recalcule sur DEV : ce que vaut la
    # contrainte de positivite, rapporte a l effet que l etape mesure. Mesure, jamais ecrit en dur.
    vaut = abs(f_var['UKF_libre']['MARD_long'] - f_var['UKF_contraint']['MARD_long'])
    rapport = dict(
        contrainte_vaut_points=round(vaut, 9), effet_mesure_points=round(mp - mu, 9),
        rapport=round(vaut / (mp - mu), 4) if mp != mu else None,
        f_deplace_de=round(f_haut - f_bas, 6),
        estimation_du_mandant_sur_TRAIN=dict(contrainte=.088, effet=.019355, rapport=4.6))
    print(f'  la contrainte vaut {vaut:.6f} point sur DEV contre {mp - mu:.6f} point d effet '
          f'mesure, soit un rapport de '
          f'{rapport["rapport"] if rapport["rapport"] is not None else float("nan"):.2f} '
          f'(le mandant estimait 4,6 sur TRAIN)')
    print(f'intervalle de f sur les deux variantes : [{f_bas:.6f} ; {f_haut:.6f}] '
          f'-> lecture(s) {", ".join(lect_bornes)} ; '
          f'{"la conclusion ne depend pas du choix" if meme else "ATTENTION : les bornes ne donnent PAS la meme lecture"}')
    print(f'  distance des deux bornes au seuil 0,90 de la lecture B : '
          f'{.90 - f_haut:.6f} point au plus proche')

    # --- l anomalie a 30 min (ajout 3)
    g30 = CT[(CT.contraste == 'UKF contre Phi') & (CT.horizon == '30')].iloc[0]
    print(f'anomalie a 30 min : gain UKF contre Phi = {float(g30.gain_relatif_pct):+.5f} % '
          f'(provisoire sur TRAIN, au point retenu de la grille INITIALE : -0,35 %)')

    ecrire(S / 'JUGEMENT_DEV_8.json', dict(
        quand=maintenant(), partition='DEV', sujets=k, tirages=NB,
        couple=diag['couple'], fenetre=W_DEV,
        determinisme=prev['determinisme'],
        controle_de_validite=diag['controle_de_validite'],
        Phi_recalcule_contre_publie=ecart_phi,
        MARD_60_90_120=dict(Phi=round(mp, 9), UKF=round(mu, 9), D=round(md, 9),
                            **{q: round(float(np.nanmean(M[q][:, LONG].mean(1))), 9)
                               for q in ('UKF_contraint', 'UKF_g0', 'UKF_libre', 'UKF_libre_g0')},
                            persistance=round(float(np.nanmean(M['persistance'][:, LONG].mean(1))), 9)),
        variante_principale=dict(
            laquelle=PRINC, autre=AUTRE,
            MARD_long=diag['variantes']['MARD_long'],
            ecart=diag['variantes']['ecart_principal_moins_autre'],
            pourquoi=('celle des deux qui a le MARD_long le plus bas sur DEV, contrainte ou non : '
                      'la revendication est une borne superieure sur ce qu un filtre peut faire, '
                      'donc elle se calcule avec le meilleur concurrent')),
        part_comblee=dict(f=round(f, 6), pct=round(100 * f, 3),
                          formule=prev['part_comblee']['formule'],
                          points_gagnes=round(mp - mu, 9), ecart_Phi_D=round(mp - md, 9),
                          intervalle=dict(
                              bas=f_bas, haut=f_haut, par_variante=f_var,
                              lectures=lect_bornes, meme_lecture=meme,
                              distance_au_seuil_B=round(.90 - f_haut, 6),
                              rapport_contrainte_sur_effet=rapport,
                              pourquoi=('la contrainte de positivite vaut, sur DEV, '
                                        f'{rapport["rapport"]} fois l effet que l etape mesure : un '
                                        'f unique serait un artefact de ce choix d implementation, '
                                        'donc f est rapporte comme l intervalle que les deux '
                                        'variantes delimitent'))),
        lecture=dict(laquelle=lect, texte=prev['lectures'][lect],
                     attendue_par_le_mandant=prev['attendu_par_le_mandant']['lecture'],
                     concorde=bool(lect == prev['attendu_par_le_mandant']['lecture']),
                     dementi_f_superieur_a_un_demi=dem),
        anomalie_30_min=dict(gain_pct=float(g30.gain_relatif_pct),
                             IC95=[float(g30.IC95_bas), float(g30.IC95_haut)],
                             persiste=bool(float(g30.gain_relatif_pct) < 0),
                             provisoire_TRAIN=dict(
                                 valeur=-.35,
                                 mesure_au_point=('point retenu de la grille INITIALE '
                                                  '(0.15, 0.08, 1.129e-03), que les etages 2 et 3 '
                                                  'ont depuis deplace : a comparer avec prudence'))),
        contrastes={f'{r.contraste}|{r.horizon}':
                    {c: (r[c] if isinstance(r[c], str) else
                         (None if pd.isna(r[c]) else float(r[c])))
                     for c in ('gain_relatif_pct', 'IC95_bas', 'IC95_haut', 'p_bootstrap',
                               'sujets_ameliores_pct', 'lecture_bootstrap', 't_gain_moyen_pct',
                               't_IC_bas', 't_IC_haut', 't_p', 't_favorables', 't_defavorables')
                     if c in CT.columns}
                    for _, r in CT.iterrows() if r.horizon == '60-90-120'},
        ecretage=diag['ecretage'], divergence=diag['divergence']))

    print()
    print(CT[CT.horizon == '60-90-120'][['contraste', 'MARD_a', 'MARD_b', 'gain_relatif_pct',
                                         'IC95_bas', 'IC95_haut', 'sujets_ameliores_pct',
                                         'lecture_bootstrap']].to_string(index=False))
    print()
    print(TT[TT.horizon == '60-90-120'][['bras', 'reference', 'MARD_reference', 'denominateur',
                                         'numerateur', 'tau']].to_string(index=False))
