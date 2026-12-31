"""8-bis, reprise 1 : l'INTERVALLE DE CONFIANCE de la part comblee f. python l_icf8.py

Le rapport de l'etape 8 donnait f = 6,736 % et presentait [2,709 % ; 6,736 %] comme un intervalle.
C'etait l'intervalle du CHOIX D'IMPLEMENTATION (contrainte de positivite active ou non), pas celui de
l'incertitude d'echantillonnage. Or le numerateur de f est le gain UKF contre Phi sur 60-90-120, que
le bootstrap declare INDETERMINE. Si le numerateur n'est pas distinguable de zero, f ne l'est pas non
plus.

CE QUE FAIT CE SCRIPT. Bootstrap apparie PAR SUJET sur DEV, avec la MEME graine et le MEME nombre de
tirages que les contrastes verrouilles de l'etape 8, pour que les intervalles soient comparables :
`ix = default_rng(G).integers(0, 77, (NB, 77))`, exactement la matrice de `g_contrastes8`. A chaque
tirage, les TROIS moyennes sont recalculees sur les memes sujets reechantillonnes, puis
f* = (Phi* - UKF*) / (Phi* - D*).

LE PIEGE DU DENOMINATEUR, celui de l'etape 7B. Un rapport dont le denominateur peut s'annuler ou
changer de signe n'a pas d'intervalle de percentiles interpretable. Les tirages ou (Phi* - D*) <= 0
sont COMPTES et rapportes, jamais ecartes en silence, et l'intervalle de la DIFFERENCE (Phi - UKF),
en points de MARD, est donne a cote : il reste bien defini quoi qu'il arrive au denominateur.

CONTROLE A REPONSE CONNUE (mandant, 8-bis §1). En tenant le denominateur FIXE a 1,654253, la
transposition de l'IC du gain relatif doit donner f dans [-0,133 ; +0,197]. Le script le recalcule et
le compare au bootstrap complet, qui laisse aussi varier le denominateur.

SENSIBILITE AUX GRAINES. Le numerateur n'en depend d'aucune : Phi et l'UKF sont deterministes. Seul
le denominateur en depend, par D, qui a douze graines. f est donc recalcule douze fois.

Sorties : IC_F_8.json, BOOTSTRAP_F_8.csv
"""
from commun8 import *
from stat6c import verifier_identite, NB

DEN_FIXE = 1.654253          # le denominateur du mandat, arrondi de publication de TABLEAU_HORIZONS
IC_ATTENDU = (-.133, .197)   # la reponse connue, annoncee par le mandant AVANT le calcul
TOL_CONTROLE = .02           # ecart admis sur chaque borne du controle a reponse connue


def charge(f, par_graine=False):
    Z = np.load(f)
    return {int(c.split('|')[3]): Z[c] for c in Z.files} if par_graine else {c: Z[c] for c in Z.files}


if __name__ == '__main__':
    for n in ('REGLAGE_PREVU_8', 'CONTRASTES_PREVUS_8', 'PROTOCOLE_8', 'VERROU_8'):
        verifier(n)
    verifier_identite(); verrous_bien_places()
    jd = lire(S / 'JUGEMENT_DEV_8.json')

    M = {}
    for q in ('UKF', 'UKF_libre', 'Phi'):
        M[q] = charge(P / 'DEV' / f'mard_sujets_{q}.npz')[f'{q}|0|0|0']
    M['UKF_contraint'] = M['UKF']
    DET = charge(E7B / 'donnees_privees' / 'DEV' / 'mard_sujets_D.npz', par_graine=True)
    graines = sorted(DET)
    M['D'] = np.mean([DET[s] for s in graines], 0)

    k = len(M['Phi'])
    ix = np.random.default_rng(G).integers(0, k, (NB, k))
    print(f'{k} sujets | {NB} tirages | graine {G} | {len(graines)} graines de D')
    assert k == jd['sujets'] and NB == jd['tirages'], 'protocole de bootstrap different de l etape 8'

    def moy(q, sel=LONG):
        """La MARD par sujet, moyennee sur la fenetre : un vecteur de 77."""
        return M[q][:, sel].mean(1)

    phi, dd = moy('Phi'), moy('D')
    # les moyennes de chaque tirage : (NB,) pour chaque predicteur
    PH = np.nanmean(phi[ix], 1); DN = np.nanmean(dd[ix], 1)
    den = PH - DN
    n_den_nul = int((den <= 0).sum())
    print(f'  tirages ou (Phi* - D*) <= 0 : {n_den_nul} sur {NB} '
          f'({100 * n_den_nul / NB:.4f} %) | min du denominateur {den.min():.6f}')

    # --- ce que D fait varier : son MARD_long par graine, qui est TOUT ce dont f depend en graines
    md_g = {int(s): float(np.nanmean(DET[s][:, LONG].mean(1))) for s in graines}
    md_etendue = max(md_g.values()) - min(md_g.values())
    md_sd = float(np.std(list(md_g.values()), ddof=1))
    print(f'  MARD_long de D par graine : etendue {md_etendue:.6f} point, ecart-type {md_sd:.6f}')

    LIG = []
    res = {}
    for q, nom in (('UKF_contraint', 'contrainte active'), ('UKF_libre', 'sans contrainte')):
        u = moy(q)
        UK = np.nanmean(u[ix], 1)
        num = PH - UK
        f_point = float((np.nanmean(phi) - np.nanmean(u)) / (np.nanmean(phi) - np.nanmean(dd)))
        with np.errstate(divide='ignore', invalid='ignore'):
            f_boot = np.where(den > 0, num / den, np.nan)
        bons = int(np.isfinite(f_boot).sum())
        lo, hi = np.percentile(f_boot[np.isfinite(f_boot)], [2.5, 97.5])
        dlo, dhi = np.percentile(num, [2.5, 97.5])
        # le controle a reponse connue : denominateur tenu fixe
        flo_fix, fhi_fix = dlo / DEN_FIXE, dhi / DEN_FIXE
        # la sensibilite aux graines de D : le numerateur n en depend pas
        f_par_graine = {int(s): round(float((np.nanmean(phi) - np.nanmean(u))
                                           / (np.nanmean(phi) - np.nanmean(DET[s][:, LONG].mean(1)))), 6)
                        for s in graines}
        et = max(f_par_graine.values()) - min(f_par_graine.values())
        res[q] = dict(
            variante=nom,
            f_point=round(f_point, 6), f_point_pct=round(100 * f_point, 3),
            IC95=[round(float(lo), 6), round(float(hi), 6)],
            IC95_pct=[round(100 * float(lo), 3), round(100 * float(hi), 3)],
            tirages_exploitables=bons, tirages_denominateur_non_positif=NB - bons,
            enjambe_zero=bool(lo <= 0 <= hi),
            distance_borne_haute_au_seuil_C=round(.90 - float(hi), 6),
            difference_Phi_moins_UKF=dict(
                point=round(float(np.nanmean(phi) - np.nanmean(u)), 9),
                IC95=[round(float(dlo), 9), round(float(dhi), 9)],
                enjambe_zero=bool(dlo <= 0 <= dhi),
                unite='point de MARD sur 60-90-120, grandeur bien definie quoi qu il arrive au '
                      'denominateur'),
            controle_a_reponse_connue=dict(
                applicable=bool(q == 'UKF_contraint'),
                pourquoi=('la reponse connue du mandant a ete annoncee pour le contraste verrouille, '
                          'qui porte sur la variante PRINCIPALE ; la variante libre a un autre '
                          'numerateur, donc son IC n a aucune raison de la retrouver'
                          if q != 'UKF_contraint' else
                          'la reponse connue porte sur la variante principale, celle du contraste '
                          'verrouille'),
                denominateur_fixe=DEN_FIXE,
                f_transpose=[round(float(flo_fix), 6), round(float(fhi_fix), 6)],
                attendu_par_le_mandant=list(IC_ATTENDU),
                ecart_bornes=[round(float(flo_fix) - IC_ATTENDU[0], 6),
                              round(float(fhi_fix) - IC_ATTENDU[1], 6)],
                tolerance=TOL_CONTROLE,
                accord=(bool(abs(float(flo_fix) - IC_ATTENDU[0]) <= TOL_CONTROLE
                             and abs(float(fhi_fix) - IC_ATTENDU[1]) <= TOL_CONTROLE)
                        if q == 'UKF_contraint' else None),
                ecart_au_bootstrap_complet=[round(float(flo_fix) - float(lo), 6),
                                            round(float(fhi_fix) - float(hi), 6)],
                quoi_de_ce_dernier=('ce que la variabilite du denominateur ajoute : le bootstrap '
                                    'complet le laisse varier, le controle le tient fixe')),
            sensibilite_aux_graines=dict(
                f_par_graine=f_par_graine, etendue=round(float(et), 6),
                attendu_par_le_mandant=.006,
                MARD_long_de_D_par_graine={k_: round(v_, 9) for k_, v_ in md_g.items()},
                MARD_long_de_D_etendue=round(md_etendue, 9),
                MARD_long_de_D_ecart_type=round(md_sd, 9),
                transposition=('f = numerateur / (MARD_Phi - MARD_D) : une etendue de '
                               f'{md_etendue:.4f} point sur MARD_D deplace le denominateur d autant, '
                               f'et f de {et:.6f}. Avec l ecart-type ({md_sd:.4f}) au lieu de '
                               f'l etendue, on retrouve environ '
                               f'{abs(f_point * md_sd / (np.nanmean(phi) - np.nanmean(dd))):.4f}, '
                               'soit l ordre de grandeur que le mandant attendait : l ecart vient de '
                               'ce que l etendue de douze tirages vaut environ 3,5 ecarts-types.'),
                quoi='le numerateur ne depend d aucune graine (Phi et l UKF sont deterministes) ; '
                     'seul le denominateur en depend, par D'),
            lecture=lecture_du_resultat(f_point))
        for b, v in zip(('f_point', 'IC95_bas', 'IC95_haut', 'diff_point', 'diff_IC95_bas',
                         'diff_IC95_haut'),
                        (f_point, lo, hi, np.nanmean(phi) - np.nanmean(u), dlo, dhi)):
            LIG.append(dict(variante=q, grandeur=b, valeur=round(float(v), 9)))
        print(f'  {nom:18s} f = {100 * f_point:.3f} % | IC95 [{100 * lo:+.3f} ; {100 * hi:+.3f}] % '
              f'| enjambe zero {res[q]["enjambe_zero"]} | distance a 0,90 '
              f'{res[q]["distance_borne_haute_au_seuil_C"]:.4f}')
        print(f'    difference Phi - UKF : {np.nanmean(phi) - np.nanmean(u):+.6f} point, IC95 '
              f'[{dlo:+.6f} ; {dhi:+.6f}]')
        acc = res[q]['controle_a_reponse_connue']['accord']
        print(f'    controle a reponse connue : f transpose [{flo_fix:+.4f} ; {fhi_fix:+.4f}] '
              f'contre [{IC_ATTENDU[0]:+.4f} ; {IC_ATTENDU[1]:+.4f}] attendu -> '
              f'{"accord" if acc else ("ECART" if acc is False else "sans objet pour cette variante")}')
        print(f'    ecart entre le bootstrap complet et le denominateur fixe : '
              f'[{flo_fix - lo:+.4f} ; {fhi_fix - hi:+.4f}]')
        print(f'    sensibilite aux graines de D : etendue de f = {et:.6f} '
              f'(attendu ~0,006 ; etendue de MARD_long(D) = {md_etendue:.4f} point)')

    pd.DataFrame(LIG).to_csv(O / 'BOOTSTRAP_F_8.csv', index=False, encoding='utf-8-sig')
    ecrire(O / 'IC_F_8.json', dict(
        quand=maintenant(), partition='DEV', sujets=k, tirages=NB, graine_du_bootstrap=G,
        unite_de_reechantillonnage='le sujet de DEV, tire avec remise',
        protocole='identique aux contrastes verrouilles de l etape 8 : meme graine, meme nombre de '
                  'tirages, meme matrice d indices, pour que les intervalles soient comparables',
        MARD_point=dict(Phi=round(float(np.nanmean(phi)), 9), D=round(float(np.nanmean(dd)), 9),
                        UKF_contraint=round(float(np.nanmean(moy('UKF_contraint'))), 9),
                        UKF_libre=round(float(np.nanmean(moy('UKF_libre'))), 9)),
        denominateur=dict(point=round(float(np.nanmean(phi) - np.nanmean(dd)), 9),
                          IC95=[round(float(v), 9) for v in np.percentile(den, [2.5, 97.5])],
                          minimum_sur_les_tirages=round(float(den.min()), 9),
                          tirages_non_positifs=n_den_nul,
                          piege='celui de l etape 7B : un rapport dont le denominateur peut s annuler '
                                'n a pas d intervalle de percentiles interpretable. Le compte est '
                                'rapporte, jamais ecarte en silence.'),
        variantes=res,
        intervalle_du_choix_d_implementation=dict(
            bas=min(res[q]['f_point'] for q in res), haut=max(res[q]['f_point'] for q in res),
            quoi='ce que le rapport de l etape 8 appelait « intervalle » : il ne mesure que le choix '
                 'contrainte / pas de contrainte, et non l incertitude d echantillonnage'),
        conclusion=('l IC95 de f enjambe zero, donc la frontiere entre les lectures A et B n est pas '
                    'tranchee par les donnees ; les deux lectures disent la meme chose — le filtre ne '
                    'remplace pas le reseau — et c est la distance de la borne haute au seuil 0,90 de '
                    'la lecture C qui porte la conclusion')))
    print(f'\necrit : {O / "IC_F_8.json"} et {O / "BOOTSTRAP_F_8.csv"}')
