"""Relecture de chaque chiffre de RAPPORT_6E.md dans son fichier source. python zx_chiffres6e.py

Aucun calcul : chaque entree dit ou le chiffre est ecrit dans le rapport, dans quel fichier il se
trouve, et sous quelle requete. Le script relit et compare a la decimale d'ecriture du rapport.

Sortie : sorties\\CHIFFRES_6E.json
"""
from commun6e import *

BAL = pd.read_csv(O6 / 'BALAYAGE_AMPLITUDE_6E.csv', encoding='utf-8-sig')
ALP = pd.read_csv(O6 / 'ALPHA_ETOILE_6E.csv', encoding='utf-8-sig')
PRE = pd.read_csv(O6 / 'PREMISSE_INSULINE_6E.csv', encoding='utf-8-sig')
STR = pd.read_csv(O6 / 'INSULINE_STRATES_6E.csv', encoding='utf-8-sig')
CTR = lire(S6 / 'CONTROLE_MANDAT_6E.json')
REC = lire(S6 / 'RECALCUL_6E.json')


def alp(bras, h, col):
    return float(ALP[(ALP.bras == bras) & (ALP.horizon == h)][col].iloc[0])


def pre(part, bras, h, col):
    return float(PRE[(PRE.partition == part) & (PRE.bras == bras)
                     & (PRE.horizon == h)][col].iloc[0])


def stc(part, base, typ, cel, h, col):
    return float(STR[(STR.partition == part) & (STR.base_terciles == base)
                     & (STR.stratification == typ) & (STR.cellule == cel)
                     & (STR.horizon == h)][col].iloc[0])


# (libelle, valeur ecrite dans le rapport, valeur relue, decimales)
def liste():
    L = []
    a = L.append
    # --- controle du mandat
    f = CTR['facteurs_parametres']
    a(('facteur kappa_I, rapport des medianes', 8.95, f['kappa_I']['rapport_des_medianes'], 2))
    a(('facteur kappa_I, mediane par sujet', 8.62, f['kappa_I']['mediane_du_rapport_par_sujet'], 2))
    a(('facteur SG', 3.843, f['SG']['rapport_des_medianes'], 3))
    a(('facteur kappa_M', 7.793, f['kappa_M']['rapport_des_medianes'], 3))
    a(('facteur Gref', 1.317, f['Gref']['rapport_des_medianes'], 3))
    # --- test A : alpha*
    for h, v in ((5, .70), (10, .35), (15, .25), (30, .20), (60, .30), (90, .40), (120, .50)):
        a((f'alpha* Pord h{h}', v, alp('Pord', h, 'alpha_etoile_DEV'), 2))
    for h, v in ((5, .95), (10, 1.05), (15, 1.05), (30, .95), (60, .85), (90, .85), (120, .85)):
        a((f'alpha* Pcal h{h}', v, alp('Pcal', h, 'alpha_etoile_DEV'), 2))
    a(('alpha* Pord 60-90-120', .40, alp('Pord', -1, 'alpha_etoile_DEV'), 2))
    a(('alpha* Pcal 60-90-120', .85, alp('Pcal', -1, 'alpha_etoile_DEV'), 2))
    a(('Pord a alpha*, DEV, h30', 12.484, alp('Pord', 30, 'MARD_DEV_a_etoile'), 3))
    a(('Pcal a alpha*, DEV, h30', 11.671, alp('Pcal', 30, 'MARD_DEV_a_etoile'), 3))
    a(('Pord a alpha=1, DEV, h30', 18.350, alp('Pord', 30, 'MARD_DEV_a_1'), 3))
    a(('persistance DEV h30', 13.069, alp('Pord', 30, 'MARD_DEV_a_0'), 3))
    a(('Pord a alpha*, VAL, h30', 12.728, alp('Pord', 30, 'MARD_VAL_a_etoile_DEV'), 3))
    a(('Pcal a alpha*, VAL, h30', 11.851, alp('Pcal', 30, 'MARD_VAL_a_etoile_DEV'), 3))
    a(('Pord a alpha*, DEV, 60-90-120', 22.578, alp('Pord', -1, 'MARD_DEV_a_etoile'), 3))
    a(('Pcal a alpha*, DEV, 60-90-120', 21.877, alp('Pcal', -1, 'MARD_DEV_a_etoile'), 3))
    a(('Pord a alpha*, VAL, 60-90-120', 23.076, alp('Pord', -1, 'MARD_VAL_a_etoile_DEV'), 3))
    a(('Pcal a alpha*, VAL, 60-90-120', 22.226, alp('Pcal', -1, 'MARD_VAL_a_etoile_DEV'), 3))
    a(('sur-ajustement max du choix de alpha', .0023,
       float(ALP.surajustement_du_choix.abs().max()), 4))
    for h, v in ((5, 15.98), (10, 7.15), (15, 4.74), (30, 4.47), (60, 8.42), (90, 12.83),
                 (120, 16.50)):
        a((f'information Pord DEV h{h}', v, alp('Pord', h, 'information_DEV_pct'), 2))
    for h, v in ((5, 24.00), (10, 19.50), (15, 15.88), (30, 10.70), (60, 11.42), (90, 14.88),
                 (120, 18.39)):
        a((f'information Pcal DEV h{h}', v, alp('Pcal', h, 'information_DEV_pct'), 2))
    # --- test B : premisse
    for h, v in ((5, 93.88), (15, 154.54), (30, 172.97), (60, 182.76), (120, 150.85)):
        a((f'part insuline Pord DEV h{h}', v, pre('DEV', 'Pord', h, 'part_sans_I_pct'), 2))
    for h, v in ((5, 11.13), (30, 52.04), (60, 62.02), (120, 57.62)):
        a((f'part insuline Pcal DEV h{h}', v, pre('DEV', 'Pcal', h, 'part_sans_I_pct'), 2))
    for h, v in ((15, 43.410), (30, 45.647), (60, 45.515)):
        a((f'signe change Pord DEV h{h}', v, pre('DEV', 'Pord', h, 'signe_change_sans_I_pct'), 3))
    a(('signe change Pcal DEV h30', 20.372, pre('DEV', 'Pcal', 30, 'signe_change_sans_I_pct'), 3))
    # le rapport ecrit ces trois MARD a TROIS decimales ; la decimale de comparaison est la sienne
    a(('MARD complet Pord DEV h30', 18.350, pre('DEV', 'Pord', 30, 'MARD_complet'), 3))
    a(('MARD sans_I Pord DEV h30', 25.641, pre('DEV', 'Pord', 30, 'MARD_sans_I'), 3))
    a(('MARD derive Pord DEV h30', 19.631, pre('DEV', 'Pord', 30, 'MARD_derive'), 3))
    a(('MARD complet Pcal DEV h30', 11.678, pre('DEV', 'Pcal', 30, 'MARD_complet'), 3))
    a(('MARD complet Pord DEV h60', 27.036, pre('DEV', 'Pord', 60, 'MARD_complet'), 3))
    a(('MARD sans_I Pord DEV h60', 43.794, pre('DEV', 'Pord', 60, 'MARD_sans_I'), 3))
    a(('contribution signee Pord DEV h30', -1.6696,
       pre('DEV', 'Pord', 30, 'contribution_sans_I_mediane_signee'), 4))
    a(('contribution signee Pord DEV h60', -2.8823,
       pre('DEV', 'Pord', 60, 'contribution_sans_I_mediane_signee'), 4))
    a(('contribution signee Pcal DEV h30', -0.1804,
       pre('DEV', 'Pcal', 30, 'contribution_sans_I_mediane_signee'), 4))
    a(('contribution negative Pord DEV h30', 98.66,
       pre('DEV', 'Pord', 30, 'contribution_sans_I_negative_pct'), 2))
    a(('mouvement complet Pord DEV h30', .9652, pre('DEV', 'Pord', 30,
                                                    'mouvement_complet_median'), 4))
    a(('mouvement derive Pord DEV h30', .9317, pre('DEV', 'Pord', 30,
                                                   'mouvement_derive_median'), 4))
    a(('part insuline Pord VAL h30', 176.31, pre('VALIDATION', 'Pord', 30, 'part_sans_I_pct'), 2))
    a(('part insuline Pord VAL h60', 188.46, pre('VALIDATION', 'Pord', 60, 'part_sans_I_pct'), 2))
    a(('signe change Pord VAL h30', 45.286, pre('VALIDATION', 'Pord', 30,
                                                'signe_change_sans_I_pct'), 3))
    # --- test B : strates et lisibilite
    LIS = pd.read_csv(O6 / 'LISIBILITE_CELLULES_6E.csv', encoding='utf-8-sig')

    def lis(part, typ, cel, h, col):
        return float(LIS[(LIS.partition == part) & (LIS.base_terciles == 'par_sujet')
                         & (LIS.stratification == typ) & (LIS.cellule == cel)
                         & (LIS.horizon == h)][col].iloc[0])

    for part, h, cel, v in (('DEV', 30, 'X bas', 1.760), ('DEV', 30, 'X moyen', 1.912),
                            ('DEV', 30, 'X haut', 3.343), ('DEV', 60, 'X haut', 4.622),
                            ('VALIDATION', 30, 'X haut', 3.639),
                            ('VALIDATION', 60, 'X haut', 4.825)):
        a((f'degat tercile {part} h{h} {cel}', v, lis(part, 'tercile', cel, h,
                                                      'degat_Pord_points'), 3))
    for part, h, cel, v in (('DEV', 30, 'X haut | hausse', 1.051),
                            ('DEV', 60, 'X haut | hausse', 2.003),
                            ('DEV', 30, 'X bas | hausse', -1.164),
                            ('VALIDATION', 30, 'X haut | hausse', 1.448),
                            ('VALIDATION', 60, 'X bas | hausse', -2.259),
                            ('DEV', 30, 'X haut | reste', 3.386)):
        a((f'degat croisement {part} h{h} {cel}', v,
           lis(part, 'croisement', cel, h, 'degat_Pord_points'), 3))
    a(('part d origines X haut | hausse DEV h30', 0.796,
       lis('DEV', 'croisement', 'X haut | hausse', 30, 'origines_pct'), 3))
    a(('part d origines X haut | hausse DEV h60', 2.603,
       lis('DEV', 'croisement', 'X haut | hausse', 60, 'origines_pct'), 3))
    a(('contribution X haut | hausse DEV h30', 0.0084,
       lis('DEV', 'croisement', 'X haut | hausse', 30, 'contribution_approchee_points'), 4))
    a(('contribution X haut | hausse DEV h60', 0.0521,
       lis('DEV', 'croisement', 'X haut | hausse', 60, 'contribution_approchee_points'), 4))
    a(('contribution X haut | reste DEV h30', 1.1032,
       lis('DEV', 'croisement', 'X haut | reste', 30, 'contribution_approchee_points'), 4))
    for part, h, cel, v in (('DEV', 30, 'X haut | hausse', 51.524),
                            ('DEV', 60, 'X haut | hausse', 56.570),
                            ('DEV', 30, 'X bas | hausse', 21.730),
                            ('VALIDATION', 30, 'X haut | hausse', 51.724)):
        a((f'mauvais sens {part} h{h} {cel}', v,
           stc(part, 'par_sujet', 'croisement', cel, h, 'mauvais_sens_Pord_pct'), 3))
    for cel, v in (('X bas', 1.343), ('X moyen', 1.400), ('X haut', 1.825)):
        a((f'rapport amplitude tercile DEV h30 {cel}', v,
           stc('DEV', 'par_sujet', 'tercile', cel, 30, 'rapport_amplitude_Pord'), 3))
    a(('degat Pcal tercile X haut DEV h30', 0.236,
       lis('DEV', 'tercile', 'X haut', 30, 'degat_Pcal_points'), 3))
    # --- appariement
    APP = pd.read_csv(O6 / 'APPARIE_ALPHA_6E.csv', encoding='utf-8-sig')

    def app(part, h, col):
        return float(APP[(APP.partition == part) & (APP.comparaison == 'Pord contre Pcal')
                         & (APP.horizon == h)][col].iloc[0])

    for h, v in ((5, 100.00), (10, 100.00), (15, 100.00), (30, 94.81), (60, 90.91), (120, 76.62)):
        a((f'sujets defavorables DEV h{h}', v,
           app('DEV', h, 'sujets_ou_a_fait_moins_bien_pct'), 2))
    a(('sujets defavorables VAL h120', 79.56,
       app('VALIDATION', 120, 'sujets_ou_a_fait_moins_bien_pct'), 2))
    return L


if __name__ == '__main__':
    L = liste()
    R = []
    for nom, ecrit, lu, dec in L:
        # comparaison sur la valeur BRUTE, pas sur son arrondi : arrondir puis comparer arrondit
        # deux fois et rejette les valeurs posees exactement sur la frontiere (1,3995 ecrit 1,400)
        ok = abs(float(lu) - float(ecrit)) <= 10 ** -dec / 2 + 1e-9
        R.append(dict(chiffre=nom, rapport=ecrit, source=round(float(lu), dec + 2), decimales=dec,
                      conforme=bool(ok)))
        if not ok:
            print(f'  ECART  {nom:42s} rapport {ecrit}  source {lu}')
    n = len(R); k = sum(1 for r in R if r['conforme'])
    verdict = 'TOUS CONFORMES' if k == n else f'{n - k} ECARTS'
    print(f'  {k} / {n} chiffres conformes a leur source')
    print('  VERDICT :', verdict)
    ecrire(S6 / 'CHIFFRES_6E.json', dict(quand=maintenant(), verdict=verdict, nb=n, conformes=k,
                                         recalcul=REC.get('verdict'),
                                         controle_mandat=CTR.get('verdict'), chiffres=R))
