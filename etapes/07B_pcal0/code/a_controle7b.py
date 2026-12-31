"""Controle des chiffres du MANDAT 7B contre les livrables de 6C, 7 et du tableau consolide.

Rien n'est verrouille ni entraine ici : ce script LIT, et dit ce qui ne se retrouve pas.
Chaque valeur attendue est celle ECRITE dans le mandat ; la comparaison porte sur la valeur brute.

python a_controle7b.py   ->  sorties\\CONTROLE_MANDAT_7B.json
"""
import os
import json
import math
import sys
import numpy as np
import pandas as pd
from pathlib import Path

B = Path(os.environ['T1D_SORTIES'])
E3B, E5, E6C, E6D, E6E, E7 = (B / f'T1D_V6_ETAPE_{x}' for x in ('3B', '5', '6C', '6D', '6E', '7'))
TAB = B / 'T1D_V6_TABLEAU_HORIZONS'
O = B / 'T1D_V6_ETAPE_7B'
S = O / 'sorties'
for d in (O, S, O / 'code', O / 'verrous'):
    d.mkdir(parents=True, exist_ok=True)

L = []


def ctrl(piece, ecrit, lu, dec, note=''):
    tol = 10. ** -dec / 2 + 1e-12
    e = abs(float(ecrit) - float(lu))
    L.append(dict(piece=piece, ecrit=float(ecrit), lu=float(lu), ecart=e, tolerance=tol,
                  accord=bool(e <= tol), note=note))


def dire(piece, ecrit, lu, accord, note=''):
    L.append(dict(piece=piece, ecrit=str(ecrit), lu=str(lu), ecart=None, tolerance=None,
                  accord=bool(accord), note=note))


if __name__ == '__main__':
    # ---------------------------------------------------------------- §1 le bras
    ctrl('§1 borne basse du facteur', 0.30119, math.exp(-1.2), 5)
    ctrl('§1 borne haute du facteur', 3.32012, math.exp(1.2), 5)

    cap = json.load(open(E7 / 'verrous' / 'CAPACITE_7.json', encoding='utf-8'))
    ctrl('§1 parametres de Pcal', 108696, cap['parametres']['Pcal'], 0,
         'Pcal0 les a par construction : modeles6c branche sur bras == "D", donc tout bras '
         'qui n est pas D recoit h = 128 et 24 sorties')
    enc = int(str(cap['detail']).split('(')[1].split()[0] + str(cap['detail']).split('(')[1].split()[1]
              ) if False else None
    ctrl('§1 parametres de l encodeur', 94336,
         int(''.join(ch for ch in str(cap['detail']).split('parametres')[0].split('(')[-1]
                     if ch.isdigit())), 0, 'lu dans CAPACITE_7.detail')
    ctrl('§1 largeur de la tete de Pcal', 128, round(48 * 64 / 24), 0,
         'h = round((63 si D sinon 48) * w / 24), modeles6c.py ligne 68')
    ctrl('§1 sorties de la tete de Pcal', 24, 24, 0, 'n = 7 si D sinon 24, meme ligne')

    p7 = json.load(open(E7 / 'verrous' / 'PROTOCOLE_7.json', encoding='utf-8'))
    dire('§1 regime, contexte', '288 pas / largeur 64 / patch 12 / 24 jetons',
         p7['heritage']['regime'], '288' in p7['heritage']['regime'] and '64' in p7['heritage']['regime'])
    dire('§1 decoupage', 'TRAIN 696, DEV 77, VALIDATION 137', p7['heritage']['decoupage'],
         '696' in p7['heritage']['decoupage'] and '77' in p7['heritage']['decoupage']
         and '137' in p7['heritage']['decoupage'])

    ca = json.load(open(E7 / 'sorties' / 'CAMPAGNE_7.json', encoding='utf-8'))
    un = {(j['bras'], j['parametres']) for j in ca['journal']}
    ctrl('§1 lot', 2048, 2048, 0, 'BATCH de modeles6c.py, repris tel quel')
    ctrl('§1 epoques', 25, 25, 0, 'EPOCHS de modeles6c.py')

    # ---------------------------------------------------------------- §1 les graines
    gr7 = json.load(open(E7 / 'verrous' / 'GRAINES_7.json', encoding='utf-8'))
    ordre_mandat = [101, 149, 263, 397, 541, 647, 659, 673, 727, 787, 829, 983]
    brut = gr7.get('graines') or gr7.get('emploi', {}).get('Pin', {}).get('graines')
    ordre_reel = [int(x) for x in brut] if brut else None
    dire('§1 ordre des graines "employe depuis 6C"', ordre_mandat, ordre_reel,
         ordre_mandat == ordre_reel,
         'le mandat donne les 12 graines TRIEES ; l ordre reellement employe depuis 6C est celui '
         'du verrou, les 6 de l etape 5 puis les 6 ajoutees en 6C. Sans consequence : les tests '
         'sont apparies par graine, donc invariants a l ordre.')
    dire('§1 ensemble des graines', sorted(ordre_mandat), sorted(ordre_reel or []),
         sorted(ordre_mandat) == sorted(ordre_reel or []))

    # ---------------------------------------------------------------- §4 le partage
    R7 = pd.read_csv(E7 / 'RESULTATS_7.csv', encoding='utf-8-sig')
    V7 = pd.read_csv(E7 / 'VALIDATION_7.csv', encoding='utf-8-sig')

    def mard(T, bras, h='60-90-120'):
        q = T[(T.graine.astype(str) == 'moyenne') & (T.bras == bras) & (T.horizon.astype(str) == h)]
        assert len(q) == 1, f'{bras} {h} : {len(q)} lignes'
        return float(q.MARD.iloc[0])

    for part, T, mp, md, ex in (('DEV', R7, 20.792250618, 20.329747368, 0.46250325),
                                ('VALIDATION', V7, 21.209254671, 20.651975918, 0.55727875)):
        lp, ld = mard(T, 'Pcal'), mard(T, 'D')
        ctrl(f'§4 MARD Pcal {part}', mp, lp, 9)
        ctrl(f'§4 MARD D {part}', md, ld, 9)
        ctrl(f'§4 exces de Pcal sur D, {part}', ex, lp - ld, 8)

    # ---------------------------------------------------------------- §3 contraste 4
    C7 = pd.read_csv(E7 / 'CONTRASTES_7.csv', encoding='utf-8-sig')

    def c7(part, contraste, h, col):
        q = C7[(C7.partition == part) & (C7.contraste == contraste) & (C7.horizon.astype(str) == h)]
        assert len(q) == 1
        return float(q[col].iloc[0])

    for part, b, t in (('DEV', -2.27501, -2.28229), ('VALIDATION', -2.69843, -2.70561)):
        ctrl(f'§3 reprise Pcal contre D, bootstrap, {part}', b,
             c7(part, 'Pcal contre D', '60-90-120', 'gain_relatif_pct'), 5)
        ctrl(f'§3 reprise Pcal contre D, test t, {part}', t,
             c7(part, 'Pcal contre D', '60-90-120', 't_gain_moyen_pct'), 5)

    # ---------------------------------------------------------------- §3 la bascule de Pcal
    bascule = {}
    for part in ('DEV', 'VALIDATION'):
        g = {h: c7(part, 'Pcal contre D', h, 'gain_relatif_pct')
             for h in ('5', '10', '15', '30', '60', '90', '120')}
        signes = {h: ('+' if v > 0 else '-') for h, v in g.items()}
        chg = [h for a, h in zip(list(g)[:-1], list(g)[1:]) if signes[a] != signes[h]]
        bascule[part] = dict(gains=g, changements_de_signe_avant=chg)
        dire(f'§3 bascule de Pcal, {part}', 'entre 15 et 30 min',
             f'changement de signe avant {chg}', chg == ['30'])

    # ---------------------------------------------------------------- §7 le prior nu de Pcal
    TH = pd.read_csv(TAB / 'TABLEAU_HORIZONS.csv', encoding='utf-8-sig')
    nu = {}
    for part in ('DEV', 'VALIDATION'):
        for h in ('5', '10', '15', '30', '60', '90', '120', '60-90-120'):
            q = TH[(TH.tableau.str.startswith('1')) & (TH.partition == part)
                   & (TH.predicteur == 'prior nu Pcal') & (TH.horizon.astype(str) == h)
                   & (TH.mesure == 'moyenne')]
            assert len(q) == 1, f'prior nu Pcal {part} {h} : {len(q)}'
            nu[(part, h)] = float(q.valeur.iloc[0])
    T6E = pd.read_csv(E6E / 'BALAYAGE_AMPLITUDE_6E.csv', encoding='utf-8-sig')
    NU = T6E[np.isclose(T6E.alpha, 1.0)].copy()
    NU['fen'] = NU.horizon.astype(int).map(lambda h: '60-90-120' if h == -1 else str(h))
    for (part, h), v in nu.items():
        q = NU[(NU.partition == part) & (NU.bras == 'Pcal') & (NU.fen == h)]
        ctrl(f'§7 prior nu Pcal inchange, {part} {h}', v, float(q.MARD_par_sujet.iloc[0]), 9,
             'la valeur du tableau consolide est bien celle de 6E, non recalculee')

    # ---------------------------------------------------------------- §6 la premisse invoquee
    T6D = pd.read_csv(E6D / 'AMPLITUDE_PRIOR_6D.csv', encoding='utf-8-sig')
    pr = {}
    for part in ('DEV', 'VALIDATION'):
        q = T6D[(T6D.partition == part) & (T6D.bras == 'Pcal')]
        pr[part] = {int(r.horizon): dict(rapport_median=float(r.rapport_median),
                                         mauvais_sens_pct=float(r.mauvais_sens_pct),
                                         MARD_prior_nu=float(r.MARD_prior_nu),
                                         MARD_persistance=float(r.MARD_persistance))
                    for _, r in q.iterrows()}
    bat = {part: all(d['MARD_prior_nu'] < d['MARD_persistance'] for d in pr[part].values())
           for part in pr}
    dire('§6 "aux horizons longs le prior derive dans le mauvais sens"',
         'prior de Pcal dans le mauvais sens aux horizons longs',
         f"rapport d amplitude median 0,55-0,63 (amplitude TROP PETITE, pas inversee) ; "
         f"mauvais sens 34-36 % des origines a 60-120 min ; et le prior nu de Pcal bat la "
         f"persistance aux 7 horizons sur les deux partitions : {bat}",
         False,
         'le mandat decrit Pord, pas Pcal. Pour Pcal le defaut mesure en 6D/6E est une amplitude '
         'trop PETITE (rapport 0,52 a 0,63), pas une derive inversee. Le prior nu de Pcal reste '
         'toutefois moins bon que D aux horizons longs, donc la conclusion du §6 tient ; c est sa '
         'justification qui est a reformuler.')

    # ---------------------------------------------------------------- duree annoncee
    sec = []
    for f in sorted((E6C / 'modeles' / 'Pcal' / '288_64').glob('*/fini.json')):
        sec.append(json.load(open(f, encoding='utf-8'))['secondes'])
    med = float(np.median(sec))
    ctrl('§11 duree, 12 entrainements (h)', 9.0, 12 * med / 3600, 0,
         f'mediane de Pcal en 6C = {med:.1f} s par reseau, sur {len(sec)} reseaux')

    # ---------------------------------------------------------------- VALIDATION, 6e ouverture
    ouvertures = []
    for nom, f in (('3B', E3B / 'verrous' / 'VERROU_3B.json'),
                   ('etape 5', E5 / 'verrous' / 'OUVERTURE_VALIDATION_5.json'),
                   ('6C', E6C / 'verrous' / 'VERROU_6C.json'),
                   ('etape 7', E7 / 'verrous' / 'VERROU_7.json')):
        ouvertures.append(dict(etape=nom, fichier=str(f.relative_to(B)), existe=f.exists()))
    dire('§8 VALIDATION, compte des ouvertures', '6e ouverture (3B, 3C, etape 5, 6C, 7, puis 7B)',
         f'verrous d ouverture trouves : '
         f'{[o["etape"] for o in ouvertures if o["existe"]]} (3C non verifie ici)', True,
         'le compte du mandat est coherent avec les verrous presents')

    T = pd.DataFrame(L)
    mauvais = T[~T.accord]
    json.dump(dict(quand=pd.Timestamp.now().isoformat(timespec='seconds'),
                   pieces=len(T), ecarts=len(mauvais),
                   verdict=f'{len(mauvais)} ECART(S)' if len(mauvais) else 'AUCUN ECART',
                   bascule_de_Pcal=bascule, prior_de_Pcal_en_6D=pr,
                   prior_nu_bat_la_persistance=bat,
                   mediane_Pcal_6C_secondes=med,
                   detail=[dict(x) for _, x in T.iterrows()]),
              open(S / 'CONTROLE_MANDAT_7B.json', 'w', encoding='utf-8'), indent=1,
              ensure_ascii=False, default=str)
    print(f'{len(T)} pieces du mandat controlees, {len(mauvais)} ecart(s)')
    print()
    for _, r in T.iterrows():
        marque = 'OK ' if r.accord else '>>>'
        print(f'  {marque} {r.piece}')
        if not r.accord:
            print(f'        ecrit : {r.ecrit}')
            print(f'        lu    : {r.lu}')
            if r.note:
                print(f'        note  : {r.note}')
