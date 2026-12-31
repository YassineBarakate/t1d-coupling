"""Controle des chiffres du MANDAT 7 contre les livrables de 6C, 6D et 6E. python a_controle7.py

Le mandat exige : « Verifie les chiffres de ce mandat contre les livrables de 6C, 6D et 6E plutot que
de les accepter. Plusieurs chiffres des mandats precedents etaient faux. »

Rien n'est calcule ici sauf les comptes de parametres, qui viennent de l'architecture elle-meme.

Sortie : sorties\\CONTROLE_MANDAT_7.json
"""
import os
import json, numpy as np, pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6C', 'code'))
from commun6c import *                              # chemins de lecture, verrous, H, HK, BRAS...
import modeles6c as M

O7 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_7'))
S7 = O7 / 'sorties'
for _d in (O7, S7, O7 / 'code', O7 / 'verrous'):
    _d.mkdir(parents=True, exist_ok=True)

E6C = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6C'))
E6E = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6E'))


def proche(lu, ecrit, dec):
    """Conforme si l'ecriture du mandat est l'arrondi du chiffre source a sa propre decimale.
    Comparaison sur la valeur BRUTE : arrondir puis comparer arrondit deux fois et rejette les
    valeurs posees sur la frontiere. Piege deja rencontre en 6B, 6C, 6D et 6E."""
    return abs(float(lu) - float(ecrit)) <= 10. ** -dec / 2 + 1e-9


if __name__ == '__main__':
    ctrl = []

    def a(quoi, mandat, source, fichier, colonne, conforme, note=''):
        ctrl.append(dict(quoi=quoi, mandat=mandat, source=source, fichier=fichier, colonne=colonne,
                         conforme=conforme, note=note))

    # ------------------------------------------------------------------ 6C : contraste Pcal / D
    C = pd.read_csv(E6C / 'CONTRASTES_6C.csv', encoding='utf-8-sig')
    q = C[C.contraste == 'Pcal contre D']

    def g(part, h, col='gain_relatif_pct'):
        return float(q[(q.partition == part) & (q.horizon.astype(str) == str(h))][col].iloc[0])

    a('perte longue DEV', -2.3, round(g('DEV', '60-90-120'), 5), 'CONTRASTES_6C.csv',
      'gain_relatif_pct', proche(g('DEV', '60-90-120'), -2.3, 1))
    a('perte longue VALIDATION', -2.9, round(g('VALIDATION', '60-90-120'), 5), 'CONTRASTES_6C.csv',
      'gain_relatif_pct', proche(g('VALIDATION', '60-90-120'), -2.9, 1),
      'le test t apparie donne -2,70561 ; aucune des deux lectures ne vaut -2,9')
    a('gain court DEV (Objet)', 11.2, round(g('DEV', '5'), 5), 'CONTRASTES_6C.csv',
      'gain_relatif_pct', proche(g('DEV', '5'), 11.2, 1))
    a('perte DEV citee en 3.1', -2.275, round(g('DEV', '60-90-120'), 5), 'CONTRASTES_6C.csv',
      'gain_relatif_pct', proche(g('DEV', '60-90-120'), -2.275, 3))
    a('gain court cite en 3.2', 11.17, round(g('DEV', '5'), 5), 'CONTRASTES_6C.csv',
      'gain_relatif_pct', proche(g('DEV', '5'), 11.17, 2),
      f'bootstrap {g("DEV", "5"):.5f}, test t apparie {g("DEV", "5", "t_gain_moyen_pct"):.5f} ; '
      f'ni l un ni l autre ne vaut 11,17')
    # arithmetique des deux marges declarees
    a('marge de non-inferiorite = moitie de la perte', 1.15, round(-g('DEV', '60-90-120') / 2, 5),
      'CONTRASTES_6C.csv', 'gain_relatif_pct / 2',
      proche(-g('DEV', '60-90-120') / 2, 1.15, 2),
      'la moitie de 2,27501 vaut 1,1375 ; 1,15 est la moitie de 2,30, le chiffre arrondi')
    a('seuil du gain court = moitie du gain de A', 5.6, round(g('DEV', '5') / 2, 5),
      'CONTRASTES_6C.csv', 'gain_relatif_pct / 2', proche(g('DEV', '5') / 2, 5.6, 1))

    # ------------------------------------------------------------------ 6C : protocole et verrou
    p = lire(E6C / 'verrous' / 'PROTOCOLE_6C.json')
    a('coupes de placebo', 462, int(p['coupes_placebo']), 'PROTOCOLE_6C.json', 'coupes_placebo',
      int(p['coupes_placebo']) == 462)
    a('graines de 6C', 12, len(p['graines']), 'PROTOCOLE_6C.json', 'graines',
      len(p['graines']) == 12, f'{p["graines"]}')
    dec = verrou_3b('DECOUPAGE_3B_LOCK')
    n = {k: len(v) for k, v in dec.items() if isinstance(v, list)} if isinstance(dec, dict) else {}
    a('decoupage TRAIN/DEV/VALIDATION', '696 / 77 / 137', n, 'DECOUPAGE_3B_LOCK.json', '-',
      None, 'verifie par les tailles des theta et des patients.pkl ci-dessous')
    for part, att in (('TRAIN', 696), ('DEV', 77), ('VALIDATION', 137)):
        ns = len(np.load(theta('Pcal', part)))
        a(f'sujets {part}', att, ns, 'theta_PCAL.npy', 'lignes', ns == att)

    # ------------------------------------------------------------------ capacite
    nc = M.dim_contexte()
    cpt = {'D': M.nb_parametres('D', 288, 64, nc=nc),
           'Pcal': M.nb_parametres('Pcal', 288, 64, nc=nc),
           'Pin (tete de D, nc + 25)': M.nb_parametres('D', 288, 64, nc=nc + 25)}
    a('parametres de D', 110303, cpt['D'], 'modeles6c.py', 'nb_parametres', cpt['D'] == 110303)
    a('parametres des bras a prior', 108696, cpt['Pcal'], 'modeles6c.py', 'nb_parametres',
      cpt['Pcal'] == 108696)
    a('plafond de capacite a 5 %', round(1.05 * 110303), cpt['Pin (tete de D, nc + 25)'],
      'modeles6c.py', 'nb_parametres', cpt['Pin (tete de D, nc + 25)'] <= 1.05 * 110303,
      f'ecart a D : {100 * (cpt["Pin (tete de D, nc + 25)"] / cpt["D"] - 1):.3f} %')

    # ------------------------------------------------------------------ cout annonce
    import glob
    sec = {}
    for f in glob.glob(str(E6C / 'modeles' / '*' / '288_64' / '*' / 'fini.json')):
        d = lire(f); sec.setdefault(d['bras'], []).append(d['secondes'])
    h12 = float(np.median(sec['D'])) * 12 / 3600
    a('cout de 12 entrainements, en heures', '8 a 9', round(h12, 2), 'fini.json de 6C', 'secondes',
      8. <= h12 <= 9., f'mediane de D : {np.median(sec["D"]):.1f} s par reseau')

    # ------------------------------------------------------------------ 6E : les deux affirmations
    AL = pd.read_csv(E6E / 'ALPHA_ETOILE_6E.csv', encoding='utf-8-sig')
    al = AL[(AL.bras == 'Pcal') & (AL.horizon > 0)].alpha_etoile_DEV
    a('alpha* de Pcal entre 0,85 et 1,05', '[0,85 ; 1,05]',
      f'[{al.min():.2f} ; {al.max():.2f}]', 'ALPHA_ETOILE_6E.csv', 'alpha_etoile_DEV',
      bool(al.min() == 0.85 and al.max() == 1.05))
    AM = pd.read_csv(Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6D')) / 'AMPLITUDE_PRIOR_6D.csv',
                     encoding='utf-8-sig')
    d = AM[(AM.partition == 'DEV') & (AM.bras == 'Pcal')]
    bat = int((d.MARD_prior_nu < d.MARD_persistance).sum())
    a('le prior nu de Pcal bat la persistance', '7 horizons sur 7', f'{bat} sur 7',
      'AMPLITUDE_PRIOR_6D.csv', 'MARD_prior_nu vs MARD_persistance', bat == 7)
    J = lire(E6E / 'sorties' / 'ALPHA_ETOILE_6E.json')
    a('6E : Pord sous Pcal partout, meme a son alpha*', True, bool(J['Pord_en_dessous_partout']),
      'ALPHA_ETOILE_6E.json', 'Pord_en_dessous_partout', bool(J['Pord_en_dessous_partout']))

    T = pd.DataFrame(ctrl)
    ok = T.conforme.dropna()
    verdict = 'TOUS CONFORMES' if bool(ok.all()) else f'{int((~ok.astype(bool)).sum())} ECARTS'
    for _, r in T.iterrows():
        if r.conforme is None:
            print(f'  ....   {r.quoi:46s} mandat {str(r.mandat):>16s}  source {r.source}')
        else:
            print(f'  {"OK " if r.conforme else "ECART"}  {r.quoi:46s} mandat {str(r.mandat):>16s}  '
                  f'source {r.source}' + (f'   [{r.note}]' if r.note and not r.conforme else ''))
    print()
    print('VERDICT DU CONTROLE :', verdict)
    ecrire(S7 / 'CONTROLE_MANDAT_7.json',
           dict(quand=maintenant(), verdict=verdict, statut='relecture, aucun entrainement',
                capacite=cpt, controles=T.to_dict('records')))
