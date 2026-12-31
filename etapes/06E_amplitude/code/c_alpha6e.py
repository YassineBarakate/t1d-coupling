"""TEST A, lecture : alpha* choisi sur DEV, evalue a cette valeur FIXEE sur VALIDATION.
python c_alpha6e.py

C'est la protection contre le sur-ajustement que le mandat rend obligatoire. Rien n'est recalcule :
tout est relu dans BALAYAGE_AMPLITUDE_6E.csv.

Trois colonnes sont ecrites cote a cote, et l'ecart entre les deux dernieres MESURE le sur-ajustement
du choix de alpha :
  MARD(alpha*_DEV) sur DEV          — optimiste, puisque alpha* y a ete choisi
  MARD(alpha*_DEV) sur VALIDATION   — l'evaluation honnete
  MARD(alpha*_VAL) sur VALIDATION   — ce qu'on aurait obtenu en rechoisissant, donc la borne basse

EXPLORATOIRE. Aucun seuil n'est preenregistre.

Sorties : ALPHA_ETOILE_6E.csv, sorties\\ALPHA_ETOILE_6E.json
"""
from commun6e import *

CRIT = 'MARD_par_sujet'


def lire_balayage():
    T = pd.read_csv(O6 / 'BALAYAGE_AMPLITUDE_6E.csv', encoding='utf-8-sig')
    assert set(T.partition) == {'DEV', 'VALIDATION'}, 'les deux partitions sont necessaires'
    return T


def au(T, part, bras, h, al):
    r = T[(T.partition == part) & (T.bras == bras) & (T.horizon == h) & np.isclose(T.alpha, al)]
    assert len(r) == 1, (part, bras, h, al, len(r))
    return r.iloc[0]


if __name__ == '__main__':
    T = lire_balayage()
    L = []
    for bras in ('Pcal', 'Pord'):
        for h in [int(x) for x in H] + [-1]:
            d = T[(T.partition == 'DEV') & (T.bras == bras) & (T.horizon == h)]
            v = T[(T.partition == 'VALIDATION') & (T.bras == bras) & (T.horizon == h)]
            aD = float(d.loc[d[CRIT].idxmin(), 'alpha'])
            aV = float(v.loc[v[CRIT].idxmin(), 'alpha'])
            L.append(dict(
                bras=bras, horizon=h,
                alpha_etoile_DEV=aD, alpha_etoile_VALIDATION=aV,
                MARD_DEV_a_0=float(au(T, 'DEV', bras, h, 0.)[CRIT]),
                MARD_DEV_a_1=float(au(T, 'DEV', bras, h, 1.)[CRIT]),
                MARD_DEV_a_etoile=float(au(T, 'DEV', bras, h, aD)[CRIT]),
                MARD_VAL_a_0=float(au(T, 'VALIDATION', bras, h, 0.)[CRIT]),
                MARD_VAL_a_1=float(au(T, 'VALIDATION', bras, h, 1.)[CRIT]),
                MARD_VAL_a_etoile_DEV=float(au(T, 'VALIDATION', bras, h, aD)[CRIT]),
                MARD_VAL_a_etoile_VAL=float(au(T, 'VALIDATION', bras, h, aV)[CRIT])))
    A = pd.DataFrame(L)
    A['surajustement_du_choix'] = (A.MARD_VAL_a_etoile_DEV - A.MARD_VAL_a_etoile_VAL).round(4)
    A['gain_du_reglage_DEV_pct'] = (100 * (1 - A.MARD_DEV_a_etoile / A.MARD_DEV_a_1)).round(3)
    A['gain_du_reglage_VAL_pct'] = (100 * (1 - A.MARD_VAL_a_etoile_DEV / A.MARD_VAL_a_1)).round(3)
    # Contenu d'information du prior, au mieux de son echelle : ce qu'il gagne sur la persistance,
    # qui est exactement alpha = 0. A alpha* fixe, c'est la seule part du prior qui ne vienne pas de
    # son amplitude, puisque l'amplitude y a ete reglee au mieux.
    A['information_DEV_pct'] = (100 * (1 - A.MARD_DEV_a_etoile / A.MARD_DEV_a_0)).round(3)
    A['information_VAL_pct'] = (100 * (1 - A.MARD_VAL_a_etoile_DEV / A.MARD_VAL_a_0)).round(3)

    # --- la comparaison que le mandat demande : Pord a son alpha* contre Pcal a son alpha* -------
    cmp = []
    for part, cD, cV in (('DEV', 'MARD_DEV_a_etoile', 'MARD_DEV_a_etoile'),
                         ('VALIDATION', 'MARD_VAL_a_etoile_DEV', 'MARD_VAL_a_etoile_DEV')):
        for h in [int(x) for x in H] + [-1]:
            pc = A[(A.bras == 'Pcal') & (A.horizon == h)].iloc[0]
            po = A[(A.bras == 'Pord') & (A.horizon == h)].iloc[0]
            cmp.append(dict(partition=part, horizon=h,
                            Pcal_a_etoile=round(float(pc[cD]), 4),
                            Pord_a_etoile=round(float(po[cV]), 4),
                            ecart_points=round(float(po[cV] - pc[cD]), 4),
                            ecart_relatif_pct=round(100 * float(po[cV] / pc[cD] - 1), 3),
                            Pord_au_moins_aussi_bon=bool(po[cV] <= pc[cD])))
    C = pd.DataFrame(cmp)
    A.to_csv(O6 / 'ALPHA_ETOILE_6E.csv', index=False, encoding='utf-8-sig')

    print('--- alpha* par horizon, choisi sur DEV, et la MARD par sujet correspondante')
    print(f'{"bras":>5s} {"horizon":>9s} {"a*_DEV":>7s} {"a*_VAL":>7s} {"DEV(a*)":>8s} '
          f'{"VAL(a*_DEV)":>11s} {"VAL(a*_VAL)":>11s} {"surajust.":>9s}')
    for _, r in A.iterrows():
        nom = '60-90-120' if r.horizon == -1 else str(int(r.horizon))
        print(f'{r.bras:>5s} {nom:>9s} {r.alpha_etoile_DEV:7.2f} {r.alpha_etoile_VALIDATION:7.2f} '
              f'{r.MARD_DEV_a_etoile:8.3f} {r.MARD_VAL_a_etoile_DEV:11.3f} '
              f'{r.MARD_VAL_a_etoile_VAL:11.3f} {r.surajustement_du_choix:9.4f}')
    print()
    print('--- Pord a son alpha* contre Pcal a son alpha* (le test du mandat)')
    print(f'{"partition":>11s} {"horizon":>9s} {"Pcal(a*)":>9s} {"Pord(a*)":>9s} {"ecart":>8s} '
          f'{"relatif":>8s}  lecture')
    for _, r in C.iterrows():
        nom = '60-90-120' if r.horizon == -1 else str(int(r.horizon))
        print(f'{r.partition:>11s} {nom:>9s} {r.Pcal_a_etoile:9.3f} {r.Pord_a_etoile:9.3f} '
              f'{r.ecart_points:+8.3f} {r.ecart_relatif_pct:+7.2f}%  '
              f'{"Pord au moins aussi bon" if r.Pord_au_moins_aussi_bon else "Pord en dessous"}')

    print()
    print('--- contenu d information : ce que le prior gagne sur la persistance a son alpha*')
    print(f'{"horizon":>9s} {"Pcal DEV":>9s} {"Pcal VAL":>9s} {"Pord DEV":>9s} {"Pord VAL":>9s} '
          f'{"Pord/Pcal DEV":>13s}')
    for h in [int(x) for x in H] + [-1]:
        pc = A[(A.bras == 'Pcal') & (A.horizon == h)].iloc[0]
        po = A[(A.bras == 'Pord') & (A.horizon == h)].iloc[0]
        nom = '60-90-120' if h == -1 else str(h)
        rap = po.information_DEV_pct / pc.information_DEV_pct if pc.information_DEV_pct else float('nan')
        print(f'{nom:>9s} {pc.information_DEV_pct:8.2f}% {pc.information_VAL_pct:8.2f}% '
              f'{po.information_DEV_pct:8.2f}% {po.information_VAL_pct:8.2f}% {rap:13.2f}')

    sur = float(A.surajustement_du_choix.abs().max())
    tous = bool((~C.Pord_au_moins_aussi_bon).all())
    ecrire(S6 / 'ALPHA_ETOILE_6E.json', dict(
        quand=maintenant(), statut='EXPLORATOIRE, rien n est preenregistre', critere=CRIT,
        protection='alpha* choisi sur DEV, evalue a cette valeur fixee sur VALIDATION',
        surajustement_du_choix_max=sur,
        Pord_en_dessous_partout=tous,
        alpha_etoile=A.to_dict('records'), comparaison=C.to_dict('records')))
    print()
    print(f'sur-ajustement maximal du choix de alpha : {sur:.4f} point de MARD')
    print(f'Pord reste en dessous de Pcal a tous les horizons et sur les deux partitions : {tous}')
