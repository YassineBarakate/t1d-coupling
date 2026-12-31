"""TEST B, lisibilite : le degat d'une cellule est-il separable du bruit entre graines ?
python g_lisibilite6e.py

Le premier passage du test B a ete lu a trois graines, et les cellules a HAUSSE OBSERVEE y avaient
une etendue entre graines superieure au degat mesure. Le mandat de 6D disait quoi faire dans ce cas
— « le dire et etendre » — et l'etape est passee aux DOUZE graines de 6C.

Mais l'ETENDUE est le mauvais resume a douze graines : l'etendue d'un echantillon croit avec sa
taille, donc passer de 3 a 12 graines l'augmente mecaniquement, meme quand la moyenne se precise.
Elle est restee dans INSULINE_STRATES_6E.csv parce qu'elle montre la dispersion brute, mais ce n'est
pas elle qui dit si une cellule est lisible.

Ce script reprend la statistique de 6C : appariement PAR GRAINE. Les douze reseaux de `D` et les
douze de `Pord` partagent les graines une a une, donc le degat se lit graine par graine, et sa
moyenne a une erreur type. Par cellule et par horizon :
    degat_j = MARD_Pord(graine j) - MARD_D(graine j),  j = 1..12
    moyenne, erreur type, t = moyenne / erreur type, et le nombre de graines defavorables sur 12.
Une cellule est declaree LISIBLE quand |t| > 2 et que les douze graines vont dans le meme sens.

Aucune inference : tout est relu dans sorties\\MARD_PAR_CELLULE_6E_<partition>.json.

EXPLORATOIRE. Le seuil |t| > 2 n'est pas preenregistre ; il sert a trier le lisible de l'illisible,
pas a conclure.

Sortie : LISIBILITE_CELLULES_6E.csv, sorties\\LISIBILITE_CELLULES_6E.json
"""
from commun6e import *

TER = ('X bas', 'X moyen', 'X haut')
CAS = tuple(f'{t} | {r}' for t in TER for r in ('hausse', 'reste'))


if __name__ == '__main__':
    STR = pd.read_csv(O6 / 'INSULINE_STRATES_6E.csv', encoding='utf-8-sig')
    L = []
    for part in ('DEV', 'VALIDATION'):
        f = S6 / f'MARD_PAR_CELLULE_6E_{part}.json'
        if not f.exists():
            print(f'  {part} : absent, ignore'); continue
        J = lire(f); det = J['detail']; gr = J['graines']
        for cle, v in det.items():
            # le nom de cellule du croisement contient lui-meme ' | ' : maxsplit obligatoire
            base, typ, h, cel = cle.split('|', 3)
            d = np.array(v['Pord'], float) - np.array(v['D'], float)
            dc = np.array(v['Pcal'], float) - np.array(v['D'], float)
            n = len(d); se = float(d.std(ddof=1) / np.sqrt(n)) if n > 1 else float('nan')
            sec = float(dc.std(ddof=1) / np.sqrt(n)) if n > 1 else float('nan')
            q = STR[(STR.partition == part) & (STR.base_terciles == base)
                    & (STR.stratification == typ) & (STR.horizon == int(h)) & (STR.cellule == cel)]
            L.append(dict(
                partition=part, base_terciles=base, stratification=typ, cellule=cel,
                horizon=int(h), graines=n, origines=int(q.origines.iloc[0]) if len(q) else None,
                degat_Pord_points=round(float(d.mean()), 4),
                erreur_type_Pord=round(se, 4),
                t_Pord=round(float(d.mean() / se), 3) if se else None,
                graines_defavorables_Pord=int((d > 0).sum()),
                lisible_Pord=bool(abs(d.mean() / se) > 2 and ((d > 0).all() or (d < 0).all()))
                if se else False,
                degat_Pcal_points=round(float(dc.mean()), 4),
                erreur_type_Pcal=round(sec, 4),
                t_Pcal=round(float(dc.mean() / sec), 3) if sec else None,
                graines_defavorables_Pcal=int((dc > 0).sum()),
                lisible_Pcal=bool(abs(dc.mean() / sec) > 2 and ((dc > 0).all() or (dc < 0).all()))
                if sec else False))
    T = pd.DataFrame(L)
    # Part des origines portee par la cellule, et contribution APPROCHEE au degat total : le produit
    # du degat par la part d'origines. Approchee, et le mot compte : la MARD est agregee par sujet
    # puis moyennee sur les sujets, ce qui n'est pas une ponderation par origine, donc la somme des
    # contributions ne redonne pas exactement le degat global. Elle sert a situer l'ordre de
    # grandeur de ce que chaque cellule apporte, pas a decomposer.
    tot = T.groupby(['partition', 'base_terciles', 'stratification', 'horizon']).origines \
           .transform('sum')
    T['origines_pct'] = (100 * T.origines / tot).round(3)
    T['contribution_approchee_points'] = (T.degat_Pord_points * T.origines / tot).round(4)
    T.to_csv(O6 / 'LISIBILITE_CELLULES_6E.csv', index=False, encoding='utf-8-sig')

    for part in T.partition.unique():
        for typ, noms in (('tercile', TER), ('croisement', CAS)):
            q = T[(T.partition == part) & (T.base_terciles == 'par_sujet')
                  & (T.stratification == typ)]
            if not len(q):
                continue
            print()
            print(f'--- {part} / par_sujet / {typ} : degat de Pord en points, +- erreur type par '
                  f'graine, et nombre de graines defavorables sur {int(q.graines.iloc[0])}')
            for h in H:
                r = q[q.horizon == int(h)].set_index('cellule')
                bout = []
                for nom in noms:
                    x = r.loc[nom]
                    bout.append(f'{nom}: {x.degat_Pord_points:+6.3f}+-{x.erreur_type_Pord:5.3f} '
                                f'({x.graines_defavorables_Pord:>2d}){"*" if x.lisible_Pord else " "}')
                print(f'  h={int(h):>3} ' + '  '.join(bout))
            print('  * = lisible : |t| > 2 et les graines vont toutes dans le meme sens')

    ecrire(S6 / 'LISIBILITE_CELLULES_6E.json', dict(
        quand=maintenant(), statut='EXPLORATOIRE, le seuil |t| > 2 n est pas preenregistre',
        methode='appariement par graine, comme en 6C : les reseaux de D et de Pord partagent les '
                'douze graines une a une, donc le degat se lit graine par graine',
        pourquoi_pas_l_etendue='l etendue d un echantillon croit avec sa taille : a douze graines '
                               'elle grandit mecaniquement par rapport a trois, sans que la '
                               'moyenne soit moins precise',
        lignes=T.to_dict('records')))
