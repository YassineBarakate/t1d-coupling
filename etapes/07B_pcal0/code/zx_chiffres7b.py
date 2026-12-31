"""Chaque chiffre du rapport, relu dans son fichier. python zx_chiffres7b.py

Les valeurs attendues ci-dessous sont celles ECRITES dans RAPPORT_7B.md. Le script va les chercher dans
les CSV et les JSON et compare sur la VALEUR BRUTE, avec une tolerance fixee a la decimale d'ecriture
DU RAPPORT — pas a celle du fichier. C'est le piege de 6B, 6C, 6E et de l'etape 7 : une comparaison qui
arrondit avant de comparer declenche de faux ecarts aux frontieres.

Sortie : sorties\\CHIFFRES_RAPPORT_7B.json
"""
from commun7b import *

R = O / 'RAPPORT_7B.md'
ORD = ['5', '10', '15', '30', '60', '90', '120', '60-90-120']

# --- 3.1 MARD, a trois decimales
MARD = {
 'DEV': {'D':     [2.032, 3.857, 5.685, 10.390, 16.991, 20.864, 23.134, 20.330],
         'Pcal':  [1.805, 3.646, 5.544, 10.535, 17.360, 21.326, 23.691, 20.792],
         'Pcal0': [1.772, 3.640, 5.573, 10.485, 17.151, 21.154, 23.584, 20.630],
         'persistance': [2.770, 5.219, 7.461, 13.069, 21.123, 26.335, 30.025, 25.828]},
 'VALIDATION': {'D':     [2.028, 3.848, 5.710, 10.494, 17.281, 21.209, 23.466, 20.652],
                'Pcal':  [1.822, 3.695, 5.623, 10.722, 17.725, 21.776, 24.126, 21.209],
                'Pcal0': [1.786, 3.674, 5.619, 10.629, 17.516, 21.579, 24.023, 21.039],
                'persistance': [2.822, 5.315, 7.586, 13.339, 21.690, 27.092, 30.832, 26.538]}}

# --- 3.4 gains relatifs (bootstrap), a deux decimales
GAINS = {
 'DEV': {'Pcal contre D':     [11.19, 5.47, 2.49, -1.40, -2.17, -2.21, -2.41, -2.28],
         'Pcal0 contre D':    [12.80, 5.63, 1.97, -0.91, -0.94, -1.39, -1.95, -1.48],
         'Pcal0 contre Pcal': [1.82, 0.17, -0.53, 0.48, 1.20, 0.81, 0.45, 0.78]},
 'VALIDATION': {'Pcal contre D':     [10.15, 3.97, 1.52, -2.17, -2.57, -2.67, -2.82, -2.70],
                'Pcal0 contre D':    [11.94, 4.53, 1.60, -1.29, -1.36, -1.74, -2.37, -1.87],
                'Pcal0 contre Pcal': [1.99, 0.58, 0.08, 0.87, 1.18, 0.91, 0.43, 0.80]}}

# --- 2 planchers apparies 6c6 retenus, a deux decimales
PLANCHERS = {'DEV': [10.14, 6.21, 4.12, 2.97, 1.42, 1.53, 1.15, 1.03],
             'VALIDATION': [10.58, 5.26, 3.80, 2.26, 1.57, 1.27, 1.40, 1.16]}

# --- 3.2 et 3.3, a cinq decimales
CINQ = {
 ('DEV', 'Pcal0 contre D', '60-90-120'): dict(t_gain_moyen_pct=-1.48097, t_ecart_type=0.91847,
                                              t_IC_bas=-2.06454, t_IC_haut=-0.89741),
 ('VALIDATION', 'Pcal0 contre D', '60-90-120'): dict(t_gain_moyen_pct=-1.87987, t_ecart_type=0.92266,
                                                     t_IC_bas=-2.46610, t_IC_haut=-1.29364),
 ('DEV', 'Pcal0 contre Pcal', '60-90-120'): dict(t_gain_moyen_pct=0.77992, t_ecart_type=0.57266,
                                                 t_IC_bas=0.41608, t_IC_haut=1.14377,
                                                 sujets_ameliores_pct=96.10),
 ('VALIDATION', 'Pcal0 contre Pcal', '60-90-120'): dict(t_gain_moyen_pct=0.80070, t_ecart_type=0.59829,
                                                        t_IC_bas=0.42057, t_IC_haut=1.18084,
                                                        sujets_ameliores_pct=96.35),
 ('DEV', 'Pcal contre D', '60-90-120'): dict(gain_relatif_pct=-2.27501, t_gain_moyen_pct=-2.28229),
 ('VALIDATION', 'Pcal contre D', '60-90-120'): dict(gain_relatif_pct=-2.69843,
                                                    t_gain_moyen_pct=-2.70561),
}

# --- 3.4 p de Holm cites pour Pcal0 contre Pcal : (valeur ecrite, decimales d ecriture)
HOLM = {('DEV', '60'): (1.9e-03, 4), ('DEV', '90'): (1.9e-02, 3), ('DEV', '120'): (3.3e-02, 3),
        ('VALIDATION', '60'): (1.9e-03, 4), ('VALIDATION', '90'): (1.3e-02, 3),
        ('VALIDATION', '120'): (0.123, 3)}

# --- 5 tau, a quatre decimales ; ordre Pcal, Pord, Pin, Pcal0, puis le denominateur
TAU = {
 'DEV': {'5': (-3.0859, -1.5594, -1.3978, -3.5312, 0.0737),
         '10': (-0.6078, 0.7810, -0.5053, -0.6258, 0.3467),
         '15': (-0.2381, 1.4426, -0.2656, -0.1885, 0.5952),
         '30': (0.1126, 1.8140, -0.0857, 0.0733, 1.2876),
         '60': (0.2041, 1.8878, -0.0352, 0.0887, 1.8048),
         '90': (0.2771, 1.8816, -0.0928, 0.1737, 1.6666),
         '120': (0.3737, 1.8547, -0.1150, 0.3020, 1.4913),
         '60-90-120': (0.2796, 1.8757, -0.0785, 0.1813, 1.6543)},
 'VALIDATION': {'5': (-1.8580, -0.7084, -0.9992, -2.1852, 0.1108),
                '10': (-0.3629, 0.8676, -0.3550, -0.4142, 0.4210),
                '15': (-0.1311, 1.4446, -0.2270, -0.1381, 0.6604),
                '30': (0.1668, 1.8021, -0.0735, 0.0986, 1.3681),
                '60': (0.2398, 1.8661, -0.0607, 0.1265, 1.8522),
                '90': (0.3339, 1.8395, -0.1115, 0.2176, 1.6980),
                '120': (0.4276, 1.7431, -0.1171, 0.3606, 1.5455),
                '60-90-120': (0.3281, 1.8200, -0.0948, 0.2279, 1.6985)}}

# --- 9.2 ecarts du recalcul, en unites de 1e-8, a trois decimales
RECAL_A = {('D', 829): 1.576, ('D', 983): 1.214, ('Pcal', 541): 2.344, ('Pcal', 727): 3.141,
           ('Pcal0', 647): 2.344, ('Pcal0', 983): 2.344}

L = []


def ctrl(nom, ecrit, lu, dec):
    tol = 10. ** -dec / 2 + 1e-9
    e = abs(float(ecrit) - float(lu))
    L.append(dict(chiffre=nom, ecrit=float(ecrit), lu=float(lu), ecart=e, tolerance=tol,
                  accord=bool(e <= tol)))


if __name__ == '__main__':
    verifier('PROTOCOLE_7B'); verrous_bien_places()
    assert R.exists(), 'rapport absent'

    # --- 3.1 MARD
    for part, f in (('DEV', O / 'RESULTATS_7B.csv'), ('VALIDATION', O / 'VALIDATION_7B.csv')):
        T = pd.read_csv(f, encoding='utf-8-sig')
        M = T[(T.graine.astype(str) == 'moyenne') | (T.bras == 'persistance')]
        for bras, vals in MARD[part].items():
            for h, v in zip(ORD, vals):
                lu = M[(M.bras == bras) & (M.horizon.astype(str) == h)].MARD
                assert len(lu) == 1, f'{part} {bras} {h} : {len(lu)} lignes'
                ctrl(f'3.1 MARD {part} {bras} {h}', v, float(lu.iloc[0]), 3)

    C = pd.read_csv(O / 'CONTRASTES_7B.csv', encoding='utf-8-sig')

    def ligne(part, contraste, h):
        r = C[(C.partition == part) & (C.contraste == contraste) & (C.horizon.astype(str) == str(h))]
        assert len(r) == 1, f'{part} {contraste} {h} : {len(r)} lignes'
        return r.iloc[0]

    # --- 3.4 gains
    for part, d in GAINS.items():
        for contraste, vals in d.items():
            for h, v in zip(ORD, vals):
                ctrl(f'3.4 gain {part} {contraste} {h}', v,
                     float(ligne(part, contraste, h).gain_relatif_pct), 2)

    # --- 2 planchers
    pl = lire(S / 'PLANCHER_7B.json')
    for part, vals in PLANCHERS.items():
        for h, v in zip(ORD, vals):
            ctrl(f'2 plancher {part} {h}', v, float(pl[f'plancher_retenu|{part}|apparie_6c6|{h}']), 2)
    for b, v in (('D', 1.027), ('Pcal', 0.672), ('Pcal0', 0.593)):
        ctrl(f'2 plancher par bras DEV long {b}', v,
             float(pl['planchers'][f'DEV|apparie_6c6|{b}|60-90-120']['plancher']), 3)
    TD = pd.read_csv(S / 'DEV_COMPLET_7B.csv', encoding='utf-8-sig')
    for b, v in (('D', 0.147), ('Pcal', 0.099), ('Pcal0', 0.084)):
        s = TD[(TD.bras == b) & (TD.horizon == '60-90-120')].MARD
        ctrl(f'2 ecart-type entre graines DEV long {b}', v, float(s.std(ddof=1)), 3)

    # --- 3.2, 3.3 et 3.5 a cinq decimales
    for (part, contraste, h), d in CINQ.items():
        r = ligne(part, contraste, h)
        for col, v in d.items():
            ctrl(f'3 {part} {contraste} {h} {col}', v, float(r[col]),
                 2 if col == 'sujets_ameliores_pct' else 5)

    # --- 3.4 p de Holm et comptes de graines
    PH = pd.read_csv(O / 'PROFIL_HORIZON_7B.csv', encoding='utf-8-sig')
    for (part, h), (v, dec) in HOLM.items():
        r = PH[(PH.partition == part) & (PH.contraste == 'Pcal0 contre Pcal')
               & (PH.horizon_min.astype(str) == h)]
        assert len(r) == 1
        ctrl(f'3.4 p Holm {part} {h}', v, float(r.t_p_holm.iloc[0]), dec)
    for part, h, pos in (('DEV', '60', 12), ('VALIDATION', '60', 12), ('DEV', '90', 11),
                         ('VALIDATION', '90', 10), ('DEV', '120', 11),
                         ('DEV', '5', 11), ('VALIDATION', '5', 12)):
        c = 'Pcal0 contre Pcal' if h != '5' else 'Pcal0 contre D'
        r = PH[(PH.partition == part) & (PH.contraste == c) & (PH.horizon_min.astype(str) == h)]
        ctrl(f'3.4 graines + {part} {c} {h}', pos, int(r.t_graines_positives.iloc[0]), 0)

    # --- 3.5 les quatre MARD a neuf decimales, les deux exces et la reprise
    PA = lire(O / 'PARTAGE_LAMBDA_7B.json')
    for part, (md, mp) in (('DEV', (20.329747368, 20.792250618)),
                           ('VALIDATION', (20.651975918, 21.209254671))):
        ctrl(f'3.5 MARD_D {part}', md, PA['partitions'][part]['controle']['MARD_D'], 9)
        ctrl(f'3.5 MARD_Pcal {part}', mp, PA['partitions'][part]['controle']['MARD_Pcal'], 9)
    for part, ex in (('DEV', 0.462503250), ('VALIDATION', 0.557278753)):
        ctrl(f'3.5 exces {part}', ex, PA['partitions'][part]['exces_en_points'], 9)
    for part, (b, t) in (('DEV', (-2.27501, -2.28229)), ('VALIDATION', (-2.69843, -2.70561))):
        r = ligne(part, 'Pcal contre D', '60-90-120')
        ctrl(f'3.5 reprise bootstrap {part}', b, float(r.gain_relatif_pct), 5)
        ctrl(f'3.5 reprise test t {part}', t, float(r.t_gain_moyen_pct), 5)

    # --- 4 le partage
    for part, pts_l, pts_c, pl_, pc_ in (('DEV', 0.162540, 0.299963, 35.14, 64.86),
                                         ('VALIDATION', 0.170250, 0.387029, 30.55, 69.45)):
        d = PA['partitions'][part]
        ctrl(f'4 points lambda {part}', pts_l, d['ponctuel']['points_lambda'], 6)
        ctrl(f'4 points couplage {part}', pts_c, d['ponctuel']['points_couplage'], 6)
        ctrl(f'4 part lambda {part}', pl_, 100 * d['ponctuel']['part_lambda'], 2)
        ctrl(f'4 part couplage {part}', pc_, 100 * d['ponctuel']['part_couplage'], 2)
    for part, (m, lo, hi, sd) in (('DEV', (35.14, 18.65, 51.63, 0.2595)),
                                  ('VALIDATION', (30.55, 15.99, 45.11, 0.2291))):
        d = PA['partitions'][part]['IC_i_denominateur_fixe']
        ctrl(f'4 (i) moyenne {part}', m, 100 * d['moyenne'], 2)
        ctrl(f'4 (i) IC bas {part}', lo, 100 * d['IC95'][0], 2)
        ctrl(f'4 (i) IC haut {part}', hi, 100 * d['IC95'][1], 2)
        ctrl(f'4 (i) ecart-type {part}', sd, d['ecart_type'], 4)
    for part, (m, lo, hi, sd) in (('DEV', (10.25, -42.83, 63.34, 0.8355)),
                                  ('VALIDATION', (32.00, 17.00, 47.00, 0.2361))):
        d = PA['partitions'][part]['IC_ii_denominateur_apparie']
        ctrl(f'4 (ii) moyenne {part}', m, 100 * d['moyenne'], 2)
        ctrl(f'4 (ii) IC bas {part}', lo, 100 * d['IC95'][0], 2)
        ctrl(f'4 (ii) IC haut {part}', hi, 100 * d['IC95'][1], 2)
        ctrl(f'4 (ii) ecart-type {part}', sd, d['ecart_type'], 4)
    ctrl('4 denominateur de la graine 829 sur DEV', -0.029329,
         PA['partitions']['DEV']['IC_ii_denominateur_apparie']['denominateur_par_graine']['829'], 6)
    assert PA['partitions']['DEV']['IC_ii_denominateur_apparie']['denominateurs_negatifs'] == ['829']
    assert PA['partitions']['VALIDATION']['IC_ii_denominateur_apparie']['denominateurs_negatifs'] == []
    for part in ('DEV', 'VALIDATION'):
        assert PA['partitions'][part]['lecture']['laquelle'] == 'C', f'{part} : lecture != C'

    # --- 5 tau
    TA = pd.read_csv(O / 'TAU_7B.csv', encoding='utf-8-sig')
    for part, d in TAU.items():
        for h, (p_, po, pi, p0, den) in d.items():
            s = TA[(TA.partition == part) & (TA.horizon.astype(str) == h)]
            for b, v in (('Pcal', p_), ('Pord', po), ('Pin', pi), ('Pcal0', p0)):
                r = s[s.bras == b]
                assert len(r) == 1, f'tau {part} {h} {b}'
                ctrl(f'5 tau {part} {b} {h}', v, float(r.tau.iloc[0]), 4)
            ctrl(f'5 denominateur {part} {h}', den, float(s.denominateur.iloc[0]), 4)
    ctrl('5 TAU_CONTROLE ecart max', 0.0,
         float(pd.read_csv(S / 'TAU_CONTROLE_7B.csv', encoding='utf-8-sig').ecart.abs().max()), 12)

    # --- 1 campagne, capacite, controles
    ca = lire(S / 'CAMPAGNE_7B.json'); cap = verifier('CAPACITE_7B')
    ctrl('1.4 campagne secondes', 31463, round(ca['secondes']), 0)
    ctrl('1.4 campagne heures', 8.74, ca['secondes'] / 3600, 2)
    ctrl('1.4 campagne entrainements', 12, ca['entrainements_neufs'], 0)
    ctrl('1.4 reseaux de 6C intacts', 24, ca['reseaux_de_6C_intacts'], 0)
    ctrl('1.4 epoques du controle 2.2', 300, ca['controle_2_2']['epoques'], 0)
    ctrl('1.4 max phys', 0.0, ca['controle_2_2']['max_phys'], 12)
    for j, att in zip(ca['journal'], [14, 6, 8, 5, 2, 4, 4, 6, 10, 5, 10, 7]):
        ctrl(f'1.4 epoque retenue, graine {j["graine"]}', att, j['meilleure_epoque'], 0)
    for b, v in (('D', 110303), ('Pcal', 108696), ('Pcal0', 108696)):
        ctrl(f'1.1 parametres {b}', v, cap['parametres'][b], 0)
        ctrl(f'1.1 contexte {b}', 23, cap['contexte'][b], 0)
    assert cap['Pcal0_identique_a_Pcal'] is True
    rp = lire(S / 'REPRISE_6C_SOUS_7B.json')
    assert rp['verdict'] == 'REGIME INCHANGE'
    for r in rp['reseaux']:
        for q in ('ecart_obs', 'ecart_phys', 'ecart_DEV', 'ecart_DEV_long'):
            ctrl(f'1.3 {r["bras"]} {q}', 0.0, r[q], 12)
        if r['bras'] == 'Pcal':
            ctrl('1.3 phys de Pcal', 0.26548898220062256, r['phys_7B'], 12)
    ev = lire(S / 'EVALUATION_DEV_7B.json')
    ctrl('1.5 sujets DEV', 77, ev['sujets'], 0)
    ctrl('1.5 origines DEV', 853279, ev['origines'], 0)
    ctrl('1.5 prior max DEV', 24.7509, ev['reseaux']['jeu_DEV']['prior_max'], 4)
    for c, d in ev['controle_croise'].items():
        ctrl(f'1.5 ecart croise {c}', 0.0, d['ecart_max'], 12)
    cv = lire(S / 'CONTROLE_VALIDATION_7B.json')
    ctrl('3.1 sujets VALIDATION', 137, cv['sujets'], 0)
    ctrl('3.1 origines VALIDATION', 1498564, cv['origines'], 0)
    for c, d in cv['controles'].items():
        ctrl(f'1.5 ecart croise VALIDATION {c}', 0.0, d['ecart_max'], 12)

    # --- 6 prior nu et distances
    tb = pd.read_csv(TAB / 'TABLEAU_HORIZONS.csv', encoding='utf-8-sig')
    tb = tb[tb.tableau.str.startswith('1') & (tb.mesure == 'moyenne')]
    for part, pn, dd, pc in (('DEV', 2.106, 2.032, 1.805), ('VALIDATION', 2.139, 2.028, 1.822)):
        for nom, att in (('prior nu Pcal', pn), ('D', dd), ('Pcal', pc)):
            v = tb[(tb.partition == part) & (tb.horizon.astype(str) == '5')
                   & (tb.predicteur == nom)].valeur
            ctrl(f'6 {part} 5 min {nom}', att, float(v.iloc[0]), 3)
    for part, dP, dD in (('DEV', 0.163, 0.300), ('VALIDATION', 0.170, 0.387)):
        c = PA['partitions'][part]['controle']
        ctrl(f'6 distance a Pcal {part}', dP, c['MARD_Pcal'] - c['MARD_Pcal0'], 3)
        ctrl(f'6 distance a D {part}', dD, c['MARD_Pcal0'] - c['MARD_D'], 3)

    # --- 9 gel, ajouts, recalcul, integrite
    v7b = verifier('VERROU_7B'); aj = lire(S / 'AJOUTS_APRES_GEL_7B.json')
    ctrl('9.1 reseaux figes', 36, v7b['reseaux']['nombre'], 0)
    ctrl('9.1 repris de 6C', 24, v7b['reseaux']['repris_de_6C'], 0)
    ctrl('9.1 entraines ici', 12, v7b['reseaux']['entraines_ici'], 0)
    ctrl('9.1 resultats DEV figes', 31, v7b['resultats_sur_DEV']['nombre'], 0)
    for cl, v in (('verrouille', 6), ('corrige', 0), ('consigne', 1), ('posterieur', 9)):
        ctrl(f'9.1 code {cl}', v, v7b['code']['par_classe'][cl], 0)
    for n, (dev, tot) in (('PLACEBO_APPARIE_7B.csv', (12672, 25344)),
                          ('CONTRASTES_7B.csv', (48, 96)),
                          ('PROFIL_HORIZON_7B.csv', (21, 42)),
                          ('TAU_7B.csv', (32, 64))):
        ctrl(f'9.1 {n} lignes DEV', dev, aj['fichiers_qui_grandissent'][n]['lignes_DEV_au_gel'], 0)
        ctrl(f'9.1 {n} lignes totales', tot,
             aj['fichiers_qui_grandissent'][n]['lignes_totales_apres'], 0)
    ctrl('9.1 PARTAGE entrees DEV', 101,
         aj['fichiers_qui_grandissent']['PARTAGE_LAMBDA_7B.json']['entrees_DEV_verifiees'], 0)
    ctrl('9.1 PLANCHER planchers DEV', 24,
         aj['fichiers_qui_grandissent']['sorties/PLANCHER_7B.json']['entrees_DEV_verifiees'], 0)
    ctrl('9.1 TAU_CONTROLE lignes', 32, aj['TAU_CONTROLE_7B']['lignes'], 0)
    assert aj['lignes_DEV_toutes_inchangees'] is True
    assert aj['fichiers_disparus'] == []

    rec = lire(S / 'RECALCUL_7B.json')
    ctrl('9.2 controles du recalcul', 1476, rec['controles'], 0)
    ctrl('9.2 hors tolerance', 0, rec['hors_tolerance'], 0)
    ctrl('9.2 pire marge', 0.997, rec['pire_marge'], 3)
    assert rec['verdict'] == 'ACCORD'
    ctrl('8 premier passage, hors tolerance', 15, rec['premier_passage']['hors_tolerance'], 0)
    ctrl('8 premier passage, pire marge', 1.996, rec['premier_passage']['pire_marge'], 3)
    for (b, s), att in RECAL_A.items():
        d = rec['ecarts_a'][f'{b}|{s}']
        ctrl(f'9.2 {b} {s} boucle float64, en 1e-8', att, d['boucle_float64'] * 1e8, 3)
        ctrl(f'9.2 {b} {s} conversion de metriques', 0.0, d['boucle_conversion_de_metriques'], 12)

    integ = lire(S / 'INTEGRITE_7B.json')
    assert integ['verdict'] == 'COMPLETE'
    ctrl('9.4 reseaux intacts', 36, integ['reseaux']['intacts'], 0)
    ctrl('9.4 aussi dans 6C', 24, integ['reseaux']['aussi_dans_6C'], 0)
    ctrl('9.4 ecritures hors du dossier', 0, integ['ecritures_hors_etape_7B']['nombre'], 0)
    assert all(integ['verrous_7B'].values())
    assert all(d['aucun_verrou_de_7B'] for d in integ['verrous_voisins'].values())

    # --- 9.5 empreintes
    emp = {'PROTOCOLE_7B.json': 'bf78428efc1454fc', 'GRAINES_7B.json': '3a19697185693f67',
           'CONTRASTES_PREVUS_7B.json': 'f2c2aa4c2be45314', 'CAPACITE_7B.json': '1dfef9192a891ef5',
           'CORRECTIONS_APRES_VERROU_7B.json': 'ed68e3c466fe4c63',
           'VERROU_7B.json': 'a61beb47b297303b'}
    emp_ok = {}
    for n, att in emp.items():
        h = sha(V / n)
        emp_ok[f'9.5 {n}'] = dict(ecrit=att, lu=h[:16], accord=bool(h.startswith(att)))
    for n, att, f in (('modeles7b.py', '0bd2a09b45809d16', O / 'code' / 'modeles7b.py'),
                      ('NORMES.json', '678472786ff78a41', S / 'NORMES.json'),
                      ('v3_core.py', 'e11f686f0221e0bc', O6C / 'code' / 'v3_core.py'),
                      ('v5_final.py', '966b9a4411dbb3bb', O6C / 'code' / 'v5_final.py')):
        h = sha(f)
        emp_ok[f'9.5 {n}'] = dict(ecrit=att, lu=h[:16], accord=bool(h.startswith(att)))
    for n, d in emp_ok.items():
        L.append(dict(chiffre=n, ecrit=0., lu=0., ecart=0., tolerance=0., accord=d['accord']))

    T = pd.DataFrame(L)
    mauvais = T[~T.accord]
    ecrire(S / 'CHIFFRES_RAPPORT_7B.json', dict(
        quand=maintenant(), chiffres=len(T), non_conformes=len(mauvais),
        regle='tolerance a la decimale d ecriture DU RAPPORT, comparaison sur la valeur brute',
        note='les libelles reprennent la numerotation des sections de RAPPORT_7B.md',
        empreintes=emp_ok,
        verdict='CONFORME' if mauvais.empty else 'ECARTS',
        ecarts=[dict(r) for _, r in mauvais.iterrows()]))
    print(f'{len(T)} chiffres du rapport verifies, {len(mauvais)} non conformes')
    if not mauvais.empty:
        print(mauvais[['chiffre', 'ecrit', 'lu', 'ecart', 'tolerance']].to_string(index=False))
