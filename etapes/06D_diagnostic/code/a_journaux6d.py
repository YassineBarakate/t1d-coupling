"""Qualite des journaux de MetaboNet : les hausses sans repas note. python a_journaux6d.py

Mesure prealable du test 1, jamais faite sur MetaboNet. Definition reprise MOT POUR MOT de l'etape 1
(code etape1.py, champ `strates`) :

    hausse  : y(t + h) - y(t) > 3 mmol/L, avec h = 120 min
    repas   : glucides > 0 dans (t - 60 min ; t + h]

Deux ensembles de pas sont rapportes, parce qu'ils ne disent pas la meme chose :
  * ORIGINES  : les pas qui servent reellement de point de prevision en 6C, apres tous les filtres
                (pas de 30 min, 13 glucoses valides, 7 cibles presentes, hors fenetre de calibration).
                C'est l'ensemble qui porte le diagnostic.
  * TOUS      : tous les pas de la serie ou y(t) et y(t + 24) sont valides. Plus large, et comparable a
                ce que l'etape 1 mesurait sur T1D-UOM, qui ne filtrait pas de la meme facon.

Les parts sont calculees PAR SUJET, puis resumees par la mediane et les centiles : un chiffre global
serait domine par les sujets qui ont le plus d'origines.

Aucun identifiant n'est ecrit : les lignes portent un indice de sujet, celui de l'ordre fige du decoupage.

Sortie : QUALITE_JOURNAUX_6D.csv, sorties\\QUALITE_JOURNAUX_6D.json
"""
from commun6d import *

SEUIL = 3.0            # mmol/L
HMAX = 24              # 120 min en pas de 5 min
AVANT = 12             # 60 min


def par_sujet(s, deb, fin, k_orig):
    """Compte les hausses et celles sans repas, sur les deux ensembles de pas, pour un sujet."""
    y = np.asarray(s[deb:fin, 0], float); ok = np.asarray(s[deb:fin, 1], float) > .5
    carbs, _ = evenements(s[deb:fin])
    n = len(y)
    # l'evenement du pas t se lit en canal[t+1] : on ramene les glucides sur leur propre pas
    c = np.r_[carbs[1:], 0.]
    cs = np.r_[0., np.cumsum(c > 0, dtype=float)]

    def bloc(t):
        """t : pas candidats (indices locaux). Renvoie (hausses, hausses sans repas, candidats)."""
        t = t[(t >= AVANT) & (t + HMAX < n)]
        t = t[ok[t] & ok[t + HMAX]]
        if not len(t):
            return 0, 0, 0
        h = (y[t + HMAX] - y[t]) > SEUIL
        # repas note dans (t - 60 ; t + 120] : bornes exclusive a gauche, inclusive a droite
        rep = (cs[t + HMAX + 1] - cs[t - AVANT + 1]) > 0
        return int(h.sum()), int((h & ~rep).sum()), int(len(t))

    tous = bloc(np.arange(n))
    org = bloc(np.asarray(k_orig, int) - deb) if len(k_orig) else (0, 0, 0)
    return tous, org


if __name__ == '__main__':
    L = []
    for part in PARTS:
        s = serie(part); b = bornes(part); m = patients(part)
        k = index(part, 'k').astype(np.int64); pat = index(part, 'pat').astype(int)
        for p in range(len(m)):
            tous, org = par_sujet(s, int(b[p]), int(b[p + 1]), k[pat == p])
            L.append(dict(partition=part, indice=p, etude=m.etude.iloc[p],
                          pas=int(b[p + 1] - b[p]), origines=int((pat == p).sum()),
                          hausses_tous=tous[0], hausses_sans_repas_tous=tous[1], candidats_tous=tous[2],
                          part_sans_repas_tous_pct=(round(100 * tous[1] / tous[0], 3) if tous[0] else None),
                          hausses_origines=org[0], hausses_sans_repas_origines=org[1],
                          candidats_origines=org[2],
                          part_sans_repas_origines_pct=(round(100 * org[1] / org[0], 3)
                                                        if org[0] else None)))
        print(f'  {part} : {len(m)} sujets parcourus', flush=True)
    T = pd.DataFrame(L)
    ecrire_csv(T, 'QUALITE_JOURNAUX_6D.csv')

    res = dict(quand=maintenant(), statut='mesure prealable, exploratoire',
               definition=dict(hausse=f'y(t+120) - y(t) > {SEUIL} mmol/L',
                               repas='glucides > 0 dans (t-60 ; t+120]',
                               source='etape 1, code etape1.py, champ strates, mot pour mot'),
               reference_etape_1=dict(
                   mesure='714 hausses sans repas note sur 1 395, soit 51,18 %, sur SELECT (T1D-UOM)',
                   source='T1D_V6_ETAPES_1_2/RAPPORT_ETAPE_1.md, tableau des strates et ligne de synthese',
                   note='le mandat 6D annonce "de 9 a 47 %" ; ce chiffre n a pas ete retrouve pour cette '
                        'grandeur. Les deux valeurs voisines du rapport de l etape 1 sont 51,18 % '
                        '(hausses sans repas, global) et "32 a 81 % des bolus saisis sans repas proche"'),
               par_partition={})
    for part, g in T.groupby('partition'):
        for ens in ('tous', 'origines'):
            c = f'part_sans_repas_{ens}_pct'
            q = g[g[c].notna()]
            tot_h = int(g[f'hausses_{ens}'].sum()); tot_s = int(g[f'hausses_sans_repas_{ens}'].sum())
            res['par_partition'][f'{part}|{ens}'] = dict(
                sujets_avec_hausses=int(len(q)), sujets=int(len(g)),
                hausses=tot_h, hausses_sans_repas=tot_s,
                part_globale_pct=(round(100 * tot_s / tot_h, 3) if tot_h else None),
                par_sujet=dict(mediane=round(float(q[c].median()), 2),
                               q10=round(float(np.percentile(q[c], 10)), 2),
                               q90=round(float(np.percentile(q[c], 90)), 2),
                               min=round(float(q[c].min()), 2), max=round(float(q[c].max()), 2)),
                candidats=int(g[f'candidats_{ens}'].sum()))
    ecrire(S6 / 'QUALITE_JOURNAUX_6D.json', res)
    print()
    for cle, v in res['par_partition'].items():
        print(f"  {cle:22s} hausses {v['hausses']:>7d} | sans repas {v['hausses_sans_repas']:>7d} "
              f"| global {v['part_globale_pct']} % | par sujet mediane {v['par_sujet']['mediane']} % "
              f"[{v['par_sujet']['min']} ; {v['par_sujet']['max']}]")
