"""Chaque chiffre cle du rapport, relu dans le fichier qui le produit. python zx_chiffres6c.py

Le rapport cite ses sources dans le texte ; ce script les relit et imprime la valeur, pour que la
verification ne depende pas de la lecture du rapport. Tout ecart entre le chiffre attendu, recopie du
rapport, et le chiffre du fichier est signale.

Sortie : sorties\\CHIFFRES_6C.json
"""
from commun6c import *

# (libelle, valeur ecrite dans le rapport, decimales, acces)
ATTENDUS = []


def csv_(nom):
    return pd.read_csv(O / nom, encoding='utf-8-sig')


if __name__ == '__main__':
    C = csv_('CONTRASTES_6C.csv'); R = csv_('RESULTATS_6C.csv'); PR = csv_('PROFIL_HORIZON_6C.csv')
    VA = csv_('VALIDATION_6C.csv')
    pl = lire(S / 'PLANCHER_6C.json'); li = lire(S / 'LIEN_INSULINE_6C.json')
    ev = lire(S / 'EVALUATION_DEV_6C.json'); pp = lire(S / 'PLANCHER_PRIOR_6C.json')
    aj = lire(O / 'AJOUTS_APRES_GEL_6C.json')
    rec = {p: lire(S / f'RECALCUL_6C_{p}.json') for p in ('DEV', 'VALIDATION')}

    def ct(part, contraste, horizon, col):
        q = C[(C.partition == part) & (C.contraste == contraste) & (C.horizon.astype(str) == str(horizon))]
        assert len(q) == 1, f'{part} {contraste} {horizon} : {len(q)} lignes'
        return float(q.iloc[0][col])

    def md(part, bras, horizon):
        T = R if part == 'DEV' else VA
        q = T[(T.bras == bras) & (T.horizon.astype(str) == str(horizon))
              & (T.graine.astype(str) == ('moyenne' if bras != 'persistance' else '0'))]
        assert len(q) == 1, f'{part} {bras} {horizon} : {len(q)} lignes'
        return float(q.iloc[0]['MARD'])

    A = [
        ('MARD 60-90-120, DEV, D', 20.3297, md('DEV', 'D', '60-90-120'), 4),
        ('MARD 60-90-120, DEV, Pcal', 20.7923, md('DEV', 'Pcal', '60-90-120'), 4),
        ('MARD 60-90-120, DEV, Pord', 23.4327, md('DEV', 'Pord', '60-90-120'), 4),
        ('MARD 60-90-120, DEV, persistance', 25.8276, md('DEV', 'persistance', '60-90-120'), 4),
        ('MARD 60-90-120, VAL, D', 20.6520, md('VALIDATION', 'D', '60-90-120'), 4),
        ('MARD 60-90-120, VAL, Pcal', 21.2093, md('VALIDATION', 'Pcal', '60-90-120'), 4),
        ('MARD 60-90-120, VAL, Pord', 23.7433, md('VALIDATION', 'Pord', '60-90-120'), 4),
        ('MARD 60-90-120, VAL, persistance', 26.5381, md('VALIDATION', 'persistance', '60-90-120'), 4),
        ('principal DEV, gain', -12.699, ct('DEV', 'Pord contre Pcal', '60-90-120',
                                            'gain_relatif_pct'), 3),
        ('principal DEV, IC bas', -15.861, ct('DEV', 'Pord contre Pcal', '60-90-120', 'IC95_bas'), 3),
        ('principal DEV, IC haut', -9.980, ct('DEV', 'Pord contre Pcal', '60-90-120', 'IC95_haut'), 3),
        ('principal VAL, gain', -11.948, ct('VALIDATION', 'Pord contre Pcal', '60-90-120',
                                            'gain_relatif_pct'), 3),
        ('secondaire DEV, gain', -15.263, ct('DEV', 'Pord contre D', '60-90-120',
                                             'gain_relatif_pct'), 3),
        ('secondaire VAL, gain', -14.968, ct('VALIDATION', 'Pord contre D', '60-90-120',
                                             'gain_relatif_pct'), 3),
        ('Pcal contre D, DEV, gain', -2.275, ct('DEV', 'Pcal contre D', '60-90-120',
                                                'gain_relatif_pct'), 3),
        ('Pcal contre D, VAL, gain', -2.698, ct('VALIDATION', 'Pcal contre D', '60-90-120',
                                                'gain_relatif_pct'), 3),
        ('test t DEV principal, gain moyen', -12.702, ct('DEV', 'Pord contre Pcal', '60-90-120',
                                                         't_gain_moyen_pct'), 3),
        ('test t DEV principal, graines negatives', 12, ct('DEV', 'Pord contre Pcal', '60-90-120',
                                                          't_graines_negatives'), 0),
        ('test t VAL principal, graines negatives', 12, ct('VALIDATION', 'Pord contre Pcal',
                                                           '60-90-120', 't_graines_negatives'), 0),
        ('plancher apparie DEV, D', 1.02736, pl['planchers']['DEV|apparie_6c6|D']['plancher'], 5),
        ('plancher apparie DEV, Pcal', 0.67230, pl['planchers']['DEV|apparie_6c6|Pcal']['plancher'], 5),
        ('plancher apparie DEV, Pord', 0.60500, pl['planchers']['DEV|apparie_6c6|Pord']['plancher'], 5),
        ('plancher apparie VAL, D', 1.15843, pl['planchers']['VALIDATION|apparie_6c6|D']['plancher'], 5),
        ('profil Pord/D DEV a 30 min', -22.480,
         float(PR[(PR.partition == 'DEV') & (PR.contraste == 'Pord contre D')
                  & (PR.horizon_min == 30)].iloc[0].gain_relatif_pct), 3),
        ('profil Pord/D VAL a 30 min', -23.494,
         float(PR[(PR.partition == 'VALIDATION') & (PR.contraste == 'Pord contre D')
                  & (PR.horizon_min == 30)].iloc[0].gain_relatif_pct), 3),
        ('profil Pcal/D DEV a 5 min', 11.185,
         float(PR[(PR.partition == 'DEV') & (PR.contraste == 'Pcal contre D')
                  & (PR.horizon_min == 5)].iloc[0].gain_relatif_pct), 3),
        # le rapport cite la FENETRE 60-90-120, pas l horizon 60 : la valeur est dans le CSV, le champ
        # `correlations` de LIEN_INSULINE_6C.json ne portant que les trois horizons longs separement
        ('5a DEV 60-90-120, Pearson', 0.2346, float(
            pd.read_csv(O / 'LIEN_INSULINE_6C.csv', encoding='utf-8-sig').query(
                "analyse=='5a' and partition=='DEV' and contraste=='Pord contre D' and "
                "variable=='sensibilite_1U' and horizon=='60-90-120'").iloc[0].pearson), 4),
        ('5a DEV, horizon 60 seul, Pearson', 0.2504,
         li['a_5']['DEV']['correlations']['60']['pearson'], 4),
        ('5a VAL 60-90-120, Pearson', 0.3190, float(
            pd.read_csv(O / 'LIEN_INSULINE_6C.csv', encoding='utf-8-sig').query(
                "analyse=='5a' and partition=='VALIDATION' and contraste=='Pord contre D' and "
                "variable=='sensibilite_1U' and horizon=='60-90-120'").iloc[0].pearson), 4),
        ('5b kappa_I, Pcal/D, DEV', -0.8622,
         li['b_5']['croisement']['population_3B | DEV | Pcal contre D']['part_kappa_I']['pearson'], 4),
        ('5b kappa_I, Pord/D, DEV', -0.5307,
         li['b_5']['croisement']['population_3B | DEV | Pord contre D']['part_kappa_I']['pearson'], 4),
        ('5b kappa_I, Pord/D, VAL', -0.4365,
         li['b_5']['croisement']['population_3B | VALIDATION | Pord contre D']['part_kappa_I']['pearson'],
         4),
        ('controle croise D, ecart max', 0.0, ev['controle_croise']['D']['ecart_max'], 12),
        ('controle croise Pcal, ecart max', 0.0, ev['controle_croise']['Pcal']['ecart_max'], 12),
        ('persistance, ecart a l etape 5', 0.0, ev['controle_croise']['persistance']['ecart_max'], 12),
        ('plancher prior TRAIN Pcal, valeurs', 5,
         pp['mesures']['TRAIN|Pcal']['valeurs_au_plancher'], 0),
        ('plancher prior TRAIN Pord, valeurs', 5,
         pp['mesures']['TRAIN|Pord']['valeurs_au_plancher'], 0),
        ('recalcul DEV, hors tolerance', 0, rec['DEV']['lignes_hors_tolerance'], 0),
        ('recalcul VAL, hors tolerance', 0, rec['VALIDATION']['lignes_hors_tolerance'], 0),
        ('ajouts apres gel, lignes DEV du placebo',
         1584, aj['fichiers']['PLACEBO_APPARIE_6C.csv']['lignes_DEV_courant'], 0),
    ]

    out = {}; ecarts = []
    for nom, attendu, lu, dec in A:
        tol = 5 * 10.0 ** -(dec + 1) if dec else .5
        ok = abs(float(attendu) - float(lu)) <= tol
        out[nom] = dict(rapport=attendu, fichier=round(float(lu), max(dec, 4)), accord=bool(ok))
        if not ok:
            ecarts.append(nom)
        print(f'  {"OK " if ok else "ECART"} {nom:42s} rapport {attendu:>12} | fichier {lu!r}')
    # ---- 5a est rapporte sur la fenetre longue : relu a part
    out['5a DEV, fenetre 60-90-120'] = dict(
        source='LIEN_INSULINE_6C.csv, analyse 5a, variable sensibilite_1U, horizon 60-90-120')
    L = pd.read_csv(O / 'LIEN_INSULINE_6C.csv', encoding='utf-8-sig')
    q = L[(L.analyse == '5a') & (L.contraste == 'Pord contre D') & (L.variable == 'sensibilite_1U')
          & (L.horizon == '60-90-120')]
    for _, r in q.iterrows():
        out[f'5a {r.partition}, 60-90-120'] = dict(pearson=float(r.pearson), spearman=float(r.spearman),
                                                   p=float(r.p_pearson), n=int(r.n))
        print(f'  LU  5a {r.partition:10s} 60-90-120 : pearson {r.pearson}, p {r.p_pearson}')
    ecrire(S / 'CHIFFRES_6C.json', dict(quand=maintenant(), chiffres=out, ecarts=ecarts,
                                        verdict='TOUS CONFORMES' if not ecarts else f'ECARTS : {ecarts}'))
    print()
    print('VERDICT', 'TOUS CONFORMES' if not ecarts else f'ECARTS : {ecarts}')
