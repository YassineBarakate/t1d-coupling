"""Chaque chiffre du rapport et de la decision, relu dans son fichier. python zx_chiffres7.py

Les valeurs attendues ci-dessous sont celles ECRITES dans RAPPORT_ETAPE_7.md et DECISION_7.md. Le
script va les chercher dans les CSV et les JSON et compare sur la VALEUR BRUTE, avec une tolerance
fixee a la decimale d'ecriture du rapport — pas a celle du CSV. C'est le piege de 6B, 6C et 6E : une
comparaison qui arrondit avant de comparer declenche de faux ecarts aux frontieres.

Sortie : sorties\\CHIFFRES_RAPPORT_7.json
"""
from commun7 import *

R = O / 'RAPPORT_ETAPE_7.md'
DEC = O / 'DECISION_7.md'
ORD = ['5', '10', '15', '30', '60', '90', '120', '60-90-120']

# --- MARD ecrits au §3.1, a trois decimales
MARD = {
 'DEV': {'D':    [2.032, 3.857, 5.685, 10.390, 16.991, 20.864, 23.134, 20.330],
         'Pcal': [1.805, 3.646, 5.544, 10.535, 17.360, 21.326, 23.691, 20.792],
         'Pin':  [1.929, 3.681, 5.527, 10.280, 16.928, 20.709, 22.962, 20.200],
         'persistance': [2.770, 5.219, 7.461, 13.069, 21.123, 26.335, 30.025, 25.828]},
 'VALIDATION': {'D':    [2.028, 3.848, 5.710, 10.494, 17.281, 21.209, 23.466, 20.652],
                'Pcal': [1.822, 3.695, 5.623, 10.722, 17.725, 21.776, 24.126, 21.209],
                'Pin':  [1.917, 3.699, 5.560, 10.394, 17.169, 21.020, 23.285, 20.491],
                'persistance': [2.822, 5.315, 7.586, 13.339, 21.690, 27.092, 30.832, 26.538]}}

# --- gains relatifs ecrits au §3.1, a deux decimales (bootstrap, colonne gain_relatif_pct)
GAINS = {
 'DEV': {'Pcal contre D': [11.19, 5.47, 2.49, -1.40, -2.17, -2.21, -2.41, -2.28],
         'Pin contre D':  [5.07, 4.54, 2.78, 1.06, 0.37, 0.74, 0.74, 0.64]},
 'VALIDATION': {'Pcal contre D': [10.15, 3.97, 1.52, -2.17, -2.57, -2.67, -2.82, -2.70],
                'Pin contre D':  [5.46, 3.88, 2.62, 0.96, 0.65, 0.89, 0.77, 0.78]}}

# --- planchers appries 6c6 ecrits au §2.1, a deux decimales
PLANCHERS = {'DEV': [11.35, 6.21, 4.12, 2.44, 1.75, 1.53, 1.15, 1.03],
             'VALIDATION': [10.58, 5.26, 3.80, 2.26, 1.57, 1.27, 1.40, 1.16]}

# --- profil du test t ecrit au §3.5 : gain, IC bas, IC haut, p Holm, positives, negatives
PROFIL = {
 'DEV': {'5':  (4.585, -1.200, 10.371, 0.247, 8, 4), '10': (4.425, 1.652, 7.197, 0.034, 10, 2),
         '15': (2.708, 0.574, 4.841, 0.089, 10, 2),   '30': (1.034, -0.156, 2.225, 0.247, 9, 3),
         '60': (0.359, -0.803, 1.522, 0.510, 9, 3),   '90': (0.733, 0.027, 1.438, 0.173, 9, 3),
         '120': (0.736, 0.174, 1.298, 0.089, 11, 1)},
 'VALIDATION': {'5':  (4.954, -0.582, 10.489, 0.224, 9, 3), '10': (3.811, 1.575, 6.046, 0.019, 11, 1),
                '15': (2.560, 0.641, 4.480, 0.054, 11, 1),  '30': (0.935, -0.198, 2.068, 0.224, 8, 4),
                '60': (0.637, -0.375, 1.649, 0.224, 8, 4),  '90': (0.888, 0.429, 1.347, 0.009, 11, 1),
                '120': (0.765, 0.246, 1.284, 0.039, 11, 1)}}

# --- contrastes 1, 2 et 3, a cinq decimales (§3.2 a §3.4 et DECISION_7)
CINQ = {
 ('DEV', 'Pin contre D', '60-90-120'): dict(t_gain_moyen_pct=0.63391, t_IC_bas=0.05007,
                                            t_IC_haut=1.21774),
 ('VALIDATION', 'Pin contre D', '60-90-120'): dict(t_gain_moyen_pct=0.77472, t_IC_bas=0.30960,
                                                   t_IC_haut=1.23985),
 ('DEV', 'Pin contre D', '5'): dict(t_gain_moyen_pct=4.58548, t_IC_bas=-1.20016, t_IC_haut=10.37113),
 ('VALIDATION', 'Pin contre D', '5'): dict(t_gain_moyen_pct=4.95379, t_IC_bas=-0.58170,
                                           t_IC_haut=10.48928),
 ('DEV', 'Pin contre Pcal', '60-90-120'): dict(gain_relatif_pct=2.84913, t_gain_moyen_pct=2.84733),
 ('VALIDATION', 'Pin contre Pcal', '60-90-120'): dict(gain_relatif_pct=3.38636,
                                                      t_gain_moyen_pct=3.38414),
 ('DEV', 'Pin contre Pcal', '5'): dict(t_gain_moyen_pct=-6.95966),
 ('VALIDATION', 'Pin contre Pcal', '5'): dict(t_gain_moyen_pct=-5.27243),
 ('DEV', 'Pcal contre D', '60-90-120'): dict(gain_relatif_pct=-2.27501, t_gain_moyen_pct=-2.28229),
 ('VALIDATION', 'Pcal contre D', '60-90-120'): dict(gain_relatif_pct=-2.69843,
                                                    t_gain_moyen_pct=-2.70561),
 ('DEV', 'Pcal contre D', '5'): dict(gain_relatif_pct=11.18548, t_gain_moyen_pct=10.69603),
 ('VALIDATION', 'Pcal contre D', '5'): dict(gain_relatif_pct=10.15446, t_gain_moyen_pct=9.61733),
}

# --- gains a 5 min par graine, DEV, §3.3, a deux decimales
PAR_GRAINE = {101: 1.40, 149: -3.06, 263: -6.02, 397: 18.75, 541: -4.14, 647: 1.76,
              659: 8.49, 673: 6.14, 727: -3.15, 787: 11.08, 829: 22.37, 983: 1.41}

L = []


def ctrl(nom, ecrit, lu, dec):
    tol = 10. ** -dec / 2 + 1e-9
    e = abs(float(ecrit) - float(lu))
    L.append(dict(chiffre=nom, ecrit=float(ecrit), lu=float(lu), ecart=e, tolerance=tol,
                  accord=bool(e <= tol)))


if __name__ == '__main__':
    verifier('PROTOCOLE_7')
    assert R.exists() and DEC.exists(), 'rapport ou decision absent'

    # --- §3.1 MARD et gains
    for part, f in (('DEV', O / 'RESULTATS_7.csv'), ('VALIDATION', O / 'VALIDATION_7.csv')):
        T = pd.read_csv(f, encoding='utf-8-sig')
        M = T[(T.graine.astype(str) == 'moyenne') | (T.bras == 'persistance')]
        for bras, vals in MARD[part].items():
            for h, v in zip(ORD, vals):
                lu = M[(M.bras == bras) & (M.horizon.astype(str) == h)].MARD
                assert len(lu) == 1, f'{part} {bras} {h} : {len(lu)} lignes'
                ctrl(f'§3.1 MARD {part} {bras} {h}', v, float(lu.iloc[0]), 3)

    C = pd.read_csv(O / 'CONTRASTES_7.csv', encoding='utf-8-sig')

    def ligne(part, contraste, h):
        r = C[(C.partition == part) & (C.contraste == contraste) & (C.horizon.astype(str) == h)]
        assert len(r) == 1, f'{part} {contraste} {h} : {len(r)} lignes'
        return r.iloc[0]

    for part, d in GAINS.items():
        for contraste, vals in d.items():
            for h, v in zip(ORD, vals):
                ctrl(f'§3.1 gain {part} {contraste} {h}', v,
                     float(ligne(part, contraste, h).gain_relatif_pct), 2)

    # --- §2.1 planchers
    pl = lire(S / 'PLANCHER_7.json')
    for part, vals in PLANCHERS.items():
        for h, v in zip(ORD, vals):
            ctrl(f'§2.1 plancher {part} {h}', v,
                 float(pl[f'plancher_retenu|{part}|apparie_6c6|{h}']), 2)

    # --- §3.5 profil
    for part, d in PROFIL.items():
        for h, (g, lo, hi, ph, pos, neg) in d.items():
            r = ligne(part, 'Pin contre D', h)
            ctrl(f'§3.5 gain t {part} {h}', g, float(r.t_gain_moyen_pct), 3)
            ctrl(f'§3.5 IC bas {part} {h}', lo, float(r.t_IC_bas), 3)
            ctrl(f'§3.5 IC haut {part} {h}', hi, float(r.t_IC_haut), 3)
            ctrl(f'§3.5 p Holm {part} {h}', ph, float(r.t_p_holm), 3)
            ctrl(f'§3.5 graines + {part} {h}', pos, int(r.t_graines_positives), 0)
            ctrl(f'§3.5 graines - {part} {h}', neg, int(r.t_graines_negatives), 0)

    # --- contrastes a cinq decimales
    for (part, contraste, h), d in CINQ.items():
        r = ligne(part, contraste, h)
        for col, v in d.items():
            ctrl(f'§3 {part} {contraste} {h} {col}', v, float(r[col]), 5)

    # --- §3.3 gains par graine a 5 min sur DEV
    from h_placebo7 import mard
    det = mard('DEV')
    for s, v in PAR_GRAINE.items():
        g = 100 * (1 - det['Pin'][s][:, :1].mean(1).mean() / det['D'][s][:, :1].mean(1).mean())
        ctrl(f'§3.3 gain a 5 min graine {s}', v, g, 2)

    # --- §1 campagne, capacite, controles
    ca = lire(S / 'CAMPAGNE_7.json'); cap = verifier('CAPACITE_7')
    ctrl('§1 campagne secondes', 31526, round(ca['secondes']), 0)
    ctrl('§1 campagne heures', 8.76, ca['secondes'] / 3600, 2)
    ctrl('§1 campagne entrainements', 12, ca['entrainements_neufs'], 0)
    for b, v in (('D', 110303), ('Pcal', 108696), ('Pin', 114503)):
        ctrl(f'§1.2 parametres {b}', v, cap['parametres'][b], 0)
    ctrl('§1.2 ecart de Pin', 3.808, cap['ecart_a_D_pct']['Pin'], 3)
    ctrl('§1.2 plafond', 115818, cap['plafond_5_pct'], 0)
    ev = lire(S / 'EVALUATION_DEV_7.json')
    ctrl('§1.4 ecart croise D', 0.0, ev['controle_croise']['D']['ecart_max'], 12)
    ctrl('§1.4 ecart croise Pcal', 0.0, ev['controle_croise']['Pcal']['ecart_max'], 12)
    ctrl('§1.4 persistance contre etape 5', 0.0, ev['controle_croise']['persistance_etape_5']['ecart_max'], 12)
    ctrl('§1.4 persistance contre 6C', 0.0, ev['controle_croise']['persistance_6C']['ecart_max'], 12)
    for q, e in ev['reseaux']['coincidence_des_deux_jeux']['ecarts'].items():
        ctrl(f'§1.4 coincidence des deux jeux, {q}', 0.0, e, 12)
    ctrl('§1.4 sujets DEV', 77, ev['sujets'], 0)
    ctrl('§1.4 origines DEV', 853279, ev['origines'], 0)
    VC = pd.read_csv(S / 'VALIDATION_COMPLET_7.csv', encoding='utf-8-sig')
    ctrl('§3.1 sujets VALIDATION', 137, int(VC.sujets.iloc[0]), 0)
    ctrl('§3.1 origines VALIDATION', 1498564, int(VC.origines.iloc[0]), 0)
    np_ = lire(S / 'NORMES_PIN.json')
    ctrl('§1.1 origines TRAIN', 885890, np_['origines'], 0)
    ctrl('§1.1 sujets TRAIN', 691, np_['sujets'], 0)
    for j, att in zip(ca['journal'], [4, 6, 9, 3, 2, 5, 3, 4, 2, 8, 4, 3]):
        ctrl(f'§1 epoque retenue, graine {j["graine"]}', att, j['meilleure_epoque'], 0)

    # --- §8 empreintes et classes de code
    v7 = verifier('VERROU_7')
    emp = {'§8 VERROU_7': (sha(V / 'VERROU_7.json'), 'fd3b34d9a3966e10'),
           '§8 PROTOCOLE_6C': (sha(O6C / 'verrous' / 'PROTOCOLE_6C.json'), '332b1bae0ae58f25'),
           '§8 VERROU_6C': (sha(O6C / 'verrous' / 'VERROU_6C.json'), 'f6889ce8e6ba8ea8'),
           '§1.1 NORMES_PIN': (sha(S / 'NORMES_PIN.json'), '495e07d1af375f55')}
    emp_ok = {}
    for n, (h, att) in emp.items():
        emp_ok[n] = dict(ecrit=att, lu=h[:16], accord=bool(h.startswith(att)))
        L.append(dict(chiffre=n, ecrit=0., lu=0., ecart=0., tolerance=0.,
                      accord=emp_ok[n]['accord']))
    ctrl('§8 reseaux figes', 36, v7['reseaux']['nombre'], 0)
    ctrl('§8 resultats DEV figes', 30, v7['resultats_sur_DEV']['nombre'], 0)
    for cl, v in (('verrouille', 6), ('corrige', 1), ('consigne', 3), ('posterieur', 5)):
        ctrl(f'§8 code {cl}', v, v7['code']['par_classe'][cl], 0)
    aj = lire(S / 'AJOUTS_APRES_GEL_7.json')
    for n, (dev, tot) in (('PLACEBO_APPARIE_7.csv', (12672, 25344)),
                          ('CONTRASTES_7.csv', (48, 96)),
                          ('PROFIL_HORIZON_7.csv', (21, 42))):
        ctrl(f'§8 {n} lignes DEV', dev, aj['fichiers_qui_grandissent'][n]['lignes_DEV_au_gel'], 0)
        ctrl(f'§8 {n} lignes totales', tot, aj['fichiers_qui_grandissent'][n]['lignes_totales_apres'], 0)

    T = pd.DataFrame(L)
    mauvais = T[~T.accord]
    ecrire(S / 'CHIFFRES_RAPPORT_7.json', dict(
        quand=maintenant(), chiffres=len(T), non_conformes=len(mauvais),
        regle='tolerance a la decimale d ecriture DU RAPPORT, comparaison sur la valeur brute',
        empreintes=emp_ok,
        verdict='CONFORME' if mauvais.empty else 'ECARTS',
        ecarts=[dict(r) for _, r in mauvais.iterrows()]))
    print(f'{len(T)} chiffres du rapport verifies, {len(mauvais)} non conformes')
    if not mauvais.empty:
        print(mauvais[['chiffre', 'ecrit', 'lu', 'ecart', 'tolerance']].to_string(index=False))
