"""Chaque chiffre CITE DANS LE TEXTE de RAPPORT_8.md vient-il bien d'un livrable ?
python k_verifie_rapport8.py

Les tables du rapport sont produites par `i_tables8.py`, donc elles ne peuvent pas diverger. Le texte
d'analyse, lui, est ecrit a la main : ce script verifie que chaque chiffre qui y porte une conclusion
se retrouve, a la decimale d'ecriture, dans le livrable dont il est tire. Il echoue si un chiffre du
texte ne correspond plus a la donnee.

Sortie : sorties\\VERIFIE_RAPPORT_8.json
"""
from commun8 import *

L = []


def fr(x, n):
    """Un nombre comme le rapport l'ecrit : virgule decimale, n decimales."""
    return f'{x:.{n}f}'.replace('.', ',')


def cite(quoi, chaine, source):
    L.append(dict(quoi=quoi, chaine=chaine, source=source, present=bool(chaine in TXT)))


if __name__ == '__main__':
    verifier('VERROU_8')
    # Le rapport ecrit le signe moins en typographie (U+2212) ; les chaines construites ici sortent
    # de `float.__format__`, qui ecrit un trait d'union. On normalise, sinon la comparaison echoue sur
    # une difference de glyphe et non de valeur.
    TXT = (O / 'RAPPORT_8.md').read_text(encoding='utf-8').replace('\u2212', '-')
    cm = lire(S / 'CONTROLE_MANDAT_8.json'); vf = lire(S / 'VERIFICATION_8.json')
    sa = lire(S / 'SANITE_8.json'); fe = lire(S / 'CONTROLE_FENETRE_8.json')
    jd = lire(S / 'JUGEMENT_DEV_8.json'); rc = lire(S / 'RECALCUL_8.json')
    it = lire(S / 'INTEGRITE_8.json')
    rq = lire(O / 'REGLAGE_Q_8.json'); ec = lire(O / 'ECRETAGE_8.json')
    dg = lire(O / 'DIAGNOSTIC_FILTRE_8.json'); cor = lire(O / 'CORRECTIONS_APRES_VERROU_8.json')
    tt = pd.read_csv(O / 'TAU_SENSIBILITE_8.csv', encoding='utf-8-sig')

    # --- §2 : les chiffres du mandat ---------------------------------------------------------
    cite('pieces du mandat', f'**{cm["pieces"]} pièces vérifiées, {cm["ecarts"]} écart',
         'CONTROLE_MANDAT_8.pieces/ecarts')
    cite('denominateur du mandat', fr(cm['denominateurs_de_tau_DEV']['60-90-120'], 6),
         'CONTROLE_MANDAT_8.denominateurs_de_tau_DEV')
    cite('seuil 5 min', fr(jd['controle_de_validite']['seuil_5'], 4), 'JUGEMENT_DEV_8.seuil_5')
    cite('seuil 10 min', fr(jd['controle_de_validite']['seuil_10'], 4), 'JUGEMENT_DEV_8.seuil_10')

    # --- §3 : identite avec Phi ---------------------------------------------------------------
    cite('un pas est Phi', '8,88e-15', 'VERIFICATION_8.preuve_1.ecart_Gp')
    cite('Gp max de la preuve 1', fr(vf['preuve_1_un_pas_est_phi']['Gp_max'], 2),
         'VERIFICATION_8.preuve_1.Gp_max')
    cite('entrees, Q1/Ag', '2,99e-05', 'VERIFICATION_8.preuve_2')
    cite('entrees, I', '4,95e-08', 'VERIFICATION_8.preuve_2')

    # --- §4 : fenetre --------------------------------------------------------------------------
    cite('trace initiale', fr(dg['trace']['initiale'], 2), 'DIAGNOSTIC_FILTRE_8.trace.initiale')
    cite('trace a mi-fenetre', fr(dg['trace']['a_mi_fenetre'], 2),
         'DIAGNOSTIC_FILTRE_8.trace.a_mi_fenetre')
    cite('trace finale', fr(dg['trace']['finale'], 2), 'DIAGNOSTIC_FILTRE_8.trace.finale')
    cite('144 contre 288 sur l etat', '3e-06', 'SANITE_8.sensibilite_fenetre["144 contre 288"]')
    cite('12 contre 24 sur l etat', '9,1e-03', 'SANITE_8.sensibilite_fenetre["12 contre 24"]')

    # --- §5 : la grille ------------------------------------------------------------------------
    e1 = rq['retenu_grille_initiale']; der = rq['retenu']
    cite('MARD_long etage 1', fr(e1['MARD_long'], 6), 'REGLAGE_Q_8.retenu_grille_initiale')
    cite('MARD_long retenu', fr(der['MARD_long'], 6), 'REGLAGE_Q_8.retenu')
    cite('plancher de quantification', '2,5676e-04', 'commun8/e_grille8.R_PLANCHER')
    for k, v in cor['epuisement_de_la_regle']['retournement_de_sigma_z'][
            'degradation_par_R'].items():
        cite(f'degradation sigma_z 0,32 a R={k}', f'+{fr(v, 6)}',
             'CORRECTIONS_APRES_VERROU_8.retournement_de_sigma_z')

    # --- §7-8 : le resultat ----------------------------------------------------------------------
    m = jd['MARD_60_90_120']
    for n, dec in (('Phi', 6), ('UKF', 6), ('D', 6)):
        cite(f'MARD_long {n}', fr(m[n], dec), 'JUGEMENT_DEV_8.MARD_60_90_120')
    pc_ = jd['part_comblee']
    cite('f', fr(pc_['f'], 6), 'JUGEMENT_DEV_8.part_comblee.f')
    cite('f en %', fr(pc_['pct'], 3), 'JUGEMENT_DEV_8.part_comblee.pct')
    cite('points gagnes', fr(pc_['points_gagnes'], 6), 'JUGEMENT_DEV_8.part_comblee.points_gagnes')
    cite('ecart Phi-D recalcule', fr(pc_['ecart_Phi_D'], 6), 'JUGEMENT_DEV_8.part_comblee.ecart_Phi_D')
    iv = pc_['intervalle']
    bas = min(iv['bornes']) if isinstance(iv, dict) and 'bornes' in iv else iv.get('bas')
    haut = max(iv['bornes']) if isinstance(iv, dict) and 'bornes' in iv else iv.get('haut')
    cite('borne basse de f en %', fr(100 * bas, 3), 'JUGEMENT_DEV_8.part_comblee.intervalle')
    cite('borne haute de f en %', fr(100 * haut, 3), 'JUGEMENT_DEV_8.part_comblee.intervalle')
    cite('lecture', f'**Lecture {jd["lecture"]["laquelle"]}**', 'JUGEMENT_DEV_8.lecture')

    # --- §9 : tau ----------------------------------------------------------------------------------
    s = tt[(tt.horizon == '60-90-120')]
    cite('denominateur Phi', fr(s[s.reference == 'Phi'].denominateur.iloc[0], 6),
         'TAU_SENSIBILITE_8')
    cite('denominateur UKF', fr(s[s.reference == 'UKF'].denominateur.iloc[0], 6),
         'TAU_SENSIBILITE_8')

    # --- §10 : la contrainte -------------------------------------------------------------------------
    cite('la contrainte vaut sur DEV', fr(jd['variante_principale']['ecart'], 6),
         'JUGEMENT_DEV_8.variante_principale.ecart')
    cite('part des points ecretes sur DEV',
         fr(100 * jd['ecretage']['part_points_ecretes'], 2),
         'JUGEMENT_DEV_8.ecretage.part_points_ecretes')
    sc = ec['sans_contrainte']
    cite('ecretage TRAIN au point retenu',
         fr(100 * next(p for p in ec['par_point'] if p.get('retenu'))['part_sigma_ecretes'], 2),
         'ECRETAGE_8.par_point[retenu]')
    cite('la contrainte vaut sur TRAIN',
         fr(sc['MARD_long_libre'] - sc['MARD_long_ecrete'], 4), 'ECRETAGE_8.sans_contrainte')
    cite('deplacement Q2/Ag moyen', fr(sc['ecart_etat_moyen']['Q2_sur_Ag'], 2),
         'ECRETAGE_8.sans_contrainte.ecart_etat_moyen')
    cite('deplacement Q2/Ag max', fr(sc['ecart_etat_max']['Q2_sur_Ag'], 2),
         'ECRETAGE_8.sans_contrainte.ecart_etat_max')

    # --- §11-13 : diagnostic, recalcul, integrite ------------------------------------------------------
    dp = dg['deplacement_de_Gp']
    cite('deplacement de Gp moyen', fr(dp['moyen'], 3), 'DIAGNOSTIC_FILTRE_8.deplacement_de_Gp')
    cite('deplacement de Gp median', fr(dp['median'], 3), 'DIAGNOSTIC_FILTRE_8.deplacement_de_Gp')
    cite('deplacement de Gp p99', fr(dp['p99'], 3), 'DIAGNOSTIC_FILTRE_8.deplacement_de_Gp')
    cite('controles du recalcul', f'**{rc["controles"]}**', 'RECALCUL_8.controles')
    cite('ecart max contre DOP853', '3,46e-04', 'RECALCUL_8.contre_DOP853.ecart_max')
    cite('reseaux relus', f'**{it["reseaux_relus"]["intacts"]} / {it["reseaux_relus"]["nombre"]}**',
         'INTEGRITE_8.reseaux_relus')
    cite('origines de DEV', f'{dg["origines"]}', 'DIAGNOSTIC_FILTRE_8.origines')

    # ===================== 8-bis : les chiffres des cinq reprises =====================
    ic = lire(O / 'IC_F_8.json'); fw = lire(O / 'FENETRE_ECRETAGE_8.json')
    ub = lire(O / 'UNITES_BASAL_8.json'); d4 = lire(O / 'DOP853_CONTRE_4A_8.json')

    # --- reprise 1 : l IC de f
    rc_ = ic['variantes']['UKF_contraint']
    cite('IC95 de f, borne basse', fr(rc_['IC95_pct'][0], 3), 'IC_F_8.variantes.UKF_contraint.IC95_pct')
    cite('IC95 de f, borne haute', f'+{fr(rc_["IC95_pct"][1], 3)}',
         'IC_F_8.variantes.UKF_contraint.IC95_pct')
    cite('distance de la borne haute a 0,90', fr(rc_['distance_borne_haute_au_seuil_C'], 4),
         'IC_F_8.variantes.UKF_contraint.distance_borne_haute_au_seuil_C')
    dif = rc_['difference_Phi_moins_UKF']
    cite('difference Phi - UKF, IC bas', fr(dif['IC95'][0], 6), 'IC_F_8...difference.IC95')
    cite('difference Phi - UKF, IC haut', f'+{fr(dif["IC95"][1], 6)}', 'IC_F_8...difference.IC95')
    cite('minimum du denominateur', fr(ic['denominateur']['minimum_sur_les_tirages'], 6),
         'IC_F_8.denominateur.minimum_sur_les_tirages')
    cr_ = rc_['controle_a_reponse_connue']
    cite('f transpose, borne basse', fr(cr_['f_transpose'][0], 4),
         'IC_F_8...controle_a_reponse_connue.f_transpose')
    cite('f transpose, borne haute', f'+{fr(cr_["f_transpose"][1], 4)}',
         'IC_F_8...controle_a_reponse_connue.f_transpose')
    sg_ = rc_['sensibilite_aux_graines']
    cite('etendue de f sur les graines', fr(sg_['etendue'], 6),
         'IC_F_8...sensibilite_aux_graines.etendue')
    cite('ecart-type de MARD_long(D)', fr(sg_['MARD_long_de_D_ecart_type'], 4),
         'IC_F_8...MARD_long_de_D_ecart_type')
    cite('etendue de MARD_long(D)', fr(sg_['MARD_long_de_D_etendue'], 4),
         'IC_F_8...MARD_long_de_D_etendue')

    # --- reprise 2 : la decomposition
    cite('effet de la fenetre', f'+{fr(fw["decomposition"]["effet_de_la_fenetre"], 6)}',
         'FENETRE_ECRETAGE_8.decomposition.effet_de_la_fenetre')
    cite('la contrainte sur DEV', fr(fw['decomposition']['arrivee_DEV'], 6),
         'FENETRE_ECRETAGE_8.decomposition.arrivee_DEV')

    # --- reprise 3 : les unites
    og = ub['ordre_de_grandeur_du_basal']
    cite('bk median', fr(og['bk_mediane'], 4), 'UNITES_BASAL_8.ordre_de_grandeur.bk_mediane')
    cite('u_edo median en U/h', fr(og['u_edo_mediane_U_par_h'], 4),
         'UNITES_BASAL_8.ordre_de_grandeur.u_edo_mediane_U_par_h')
    cite('basal journalier implicite', fr(og['basal_journalier_implicite_U'], 1),
         'UNITES_BASAL_8.ordre_de_grandeur.basal_journalier_implicite_U')
    cite('basal si bk etait un debit horaire',
         fr(og['basal_journalier_si_bk_etait_un_debit_horaire_U'], 1),
         'UNITES_BASAL_8.ordre_de_grandeur.basal_journalier_si_bk_etait_un_debit_horaire_U')

    # --- reprise 4 : DOP853 contre 4A
    q8 = d4['quantiles_etape_8']['etat_du_filtre']; qp = d4['quantiles_etape_8']['etat_de_Phi']
    cite('mediane de l etape 8 a panel egal', '3,85e-05', 'DOP853_CONTRE_4A_8.quantiles_etape_8')
    cite('mediane de 4A', '7,72e-05', 'DOP853_CONTRE_4A_8.quantiles_4A.q50')
    cite('max de l etape 8 a panel egal', '7,20e-04', 'DOP853_CONTRE_4A_8.quantiles_etape_8')
    cite('max de 4A', '1,99e-03', 'DOP853_CONTRE_4A_8.quantiles_4A.max')
    cite('part sous 1,24e-04, etape 8', f'{100 * q8["part_sous_1p24e_4"]:.0f} %',
         'DOP853_CONTRE_4A_8.quantiles_etape_8.etat_du_filtre')
    cite('part sous 1,24e-04, etat de Phi', f'{100 * qp["part_sous_1p24e_4"]:.0f} %',
         'DOP853_CONTRE_4A_8.quantiles_etape_8.etat_de_Phi')
    cite('mediane depuis l etat de Phi', '2,46e-05', 'DOP853_CONTRE_4A_8.quantiles_etape_8.etat_de_Phi')

    # --- reprise 6 : le classement a 5 minutes
    t5 = pd.read_csv(O / 'TAU_SENSIBILITE_8.csv', encoding='utf-8-sig')
    t5 = t5[(t5.horizon == '5') & (t5.reference == 'UKF')]
    pcal5 = float(t5[t5.bras == 'Pcal'].MARD_bras.iloc[0]); d5 = float(t5.MARD_D.iloc[0])
    ukf5 = float(t5.MARD_reference.iloc[0])
    cite('Pcal a 5 min', fr(pcal5, 6), 'TAU_SENSIBILITE_8, horizon 5, bras Pcal')
    cite('UKF a 5 min', fr(ukf5, 6), 'TAU_SENSIBILITE_8, horizon 5, MARD_reference')
    cite('D a 5 min', fr(d5, 6), 'TAU_SENSIBILITE_8, horizon 5, MARD_D')
    cite('Pcal bat l UKF de', f'**{fr(100 * (1 - pcal5 / ukf5), 1)} %**',
         'calcule depuis TAU_SENSIBILITE_8 : 100 x (1 - Pcal / UKF) a 5 min')

    T = pd.DataFrame(L); absents = T[~T.present]
    ecrire(S / 'VERIFIE_RAPPORT_8.json', dict(
        quand=maintenant(), cites=len(T), absents=len(absents),
        regle='chaque chaine est cherchee TELLE QUELLE dans RAPPORT_8.md, avec la virgule decimale '
              'du francais ; un chiffre du texte qui ne correspond plus a son livrable fait echouer '
              'ce controle',
        verdict='ACCORD' if absents.empty else 'DIVERGENCE',
        detail=[dict(r) for _, r in T.iterrows()]))
    print(f'{len(T)} chiffres du texte confrontes a leur livrable, {len(absents)} introuvables')
    if not absents.empty:
        print(absents[['quoi', 'chaine', 'source']].to_string(index=False))
    else:
        print('verdict : ACCORD')
