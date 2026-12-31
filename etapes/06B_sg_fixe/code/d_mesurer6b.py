"""Mesure un jeu de parametres par le chemin unique de b_mesures.py, et ecrit sous 6B.

python d_mesurer6b.py <etiquette> <source> [partitions]
  <source> : '3C' pour les theta_PCAL de 3C ; 'E6:<tag>' pour un prior de l'etape 6 (SG libre) ;
             sinon un dossier sous donnees_privees\\ de 6B, contenant theta_SGFIXE.npy

Le chemin de mesure est exactement celui de l'etape 6 : `b_mesures.py` est la copie de son fichier,
d'empreinte identique, de sorte que TOUTES les colonnes du tableau comparatif passent par le meme
code, comme le mandat l'exige.

Ecrit donnees_privees\\MESURES_<etiquette>.csv (une ligne par sujet, NON PARTAGEABLE) et
sorties\\MESURES_<etiquette>.json (agrege, partageable).
"""
from commun6b import *
from b_mesures import (controle_3c, reponses_signees, defauts_ordre, SENS_OK, INSTANTS, GLUCIDES,
                       INSULINE)
import sys, time

TOL_ORDRE = 1e-3                 # tolerance de la condition 1 du verrou 6B
GREF_LARGE = (4., 16.)           # domaine physiologique large de la condition 4bis


def charger(source, part):
    mt = pd.read_pickle(cal_3c(part) / 'patients.pkl')
    if source == '3C':
        return np.load(cal_3c(part) / 'theta_PCAL.npy'), mt
    if source.startswith('E6:'):
        return np.load(E6 / 'donnees_privees' / source[3:] / f'{part}_CAL' / 'theta_ORDRE.npy'), mt
    return np.load(D / source / f'{part}_CAL' / 'theta_SGFIXE.npy'), mt


def mesurer(th, bas, part, marge):
    L = []
    for p in range(len(th)):
        d = defauts_ordre(th[p], bas[p], marge)
        L.append(dict(partition=part, indice=p, **{NOMS[q]: float(th[p, q]) for q in range(4)},
                      basal_median_U_par_min=float(bas[p]),
                      **controle_3c(th[p], bas[p]),
                      **reponses_signees(th[p], bas[p]),
                      defaut_ordre=float(d.sum()), defaut_ordre_max=float(d.max()),
                      ordre_respecte=bool(d.max() <= 0),
                      ordre_respecte_tol=bool(d.sum() <= TOL_ORDRE)))
    return pd.DataFrame(L)


def quant(s):
    return dict(n=int(s.size), min=round(float(s.min()), 6), q1=round(float(np.percentile(s, 25)), 6),
                mediane=round(float(np.median(s)), 6), q3=round(float(np.percentile(s, 75)), 6),
                max=round(float(s.max()), 6))


if __name__ == '__main__':
    etiq, source = sys.argv[1], sys.argv[2]
    parts = tuple(x.strip() for x in sys.argv[3].split(',')) if len(sys.argv) > 3 else PARTS
    assert all(x in PARTS for x in parts), parts
    p = verifier_6b('PROTOCOLE_6B')
    marge = float(p['contrainte']['marge_mmol_par_L'])
    t0 = time.perf_counter()

    T = []
    for part in parts:
        th, mt = charger(source, part)
        T.append(mesurer(np.asarray(th, float), mt.basal_median_U_par_min.to_numpy(float), part, marge))
    T = pd.concat(T, ignore_index=True)
    T.round(9).to_csv(D / f'MESURES_{etiq}.csv', index=False, encoding='utf-8-sig')

    COLS = ('sensibilite_1U', 'repas_10g', 'evenements_60g_6U', 'derive_120min', 'part_evenements',
            'glucides_50g_a_60min', 'glucides_50g_a_90min', 'glucides_50g_a_120min',
            'insuline_1U_a_60min', 'insuline_1U_a_90min', 'insuline_1U_a_120min',
            'defaut_ordre', 'defaut_ordre_max', 'kappa_I', 'kappa_M', 'Gref', 'SG')
    out = dict(date=maintenant(), etiquette=etiq, source=source, marge_mmol_par_L=marge,
               tolerance_ordre=TOL_ORDRE, par_partition={})
    for part in parts:
        q = T[T.partition == part]
        th = np.column_stack([q[n].to_numpy(float) for n in NOMS])
        g = q.Gref.to_numpy(float)
        s = q.sensibilite_1U.to_numpy(float)
        out['par_partition'][part] = dict(
            sujets=int(len(q)),
            distributions={c: quant(q[c].to_numpy(float)) for c in COLS},
            part_sensibilite_dans_0p5_6=round(float(((s >= SENS_OK[0]) & (s <= SENS_OK[1])).mean()), 6),
            part_ordre_respecte=round(float(q.ordre_respecte.mean()), 6),
            part_ordre_respecte_tol=round(float(q.ordre_respecte_tol.mean()), 6),
            mediane_part_evenements=round(float(q.part_evenements.median()), 6),
            part_a_la_borne={n: round(float(((th[:, j] <= BORNES[j, 0] * TOL_BORNE[0]) |
                                             (th[:, j] >= BORNES[j, 1] * TOL_BORNE[1])).mean()), 6)
                             for j, n in enumerate(NOMS)},
            Gref=dict(mediane=round(float(np.median(g)), 6),
                      part_dans_4_16=round(float(((g >= GREF_LARGE[0]) &
                                                  (g <= GREF_LARGE[1])).mean()), 6),
                      part_sous_4=round(float((g < GREF_LARGE[0]).mean()), 6),
                      part_au_dessus_16=round(float((g > GREF_LARGE[1]).mean()), 6)))
    out['secondes'] = round(time.perf_counter() - t0, 1)
    ecrire(S / f'MESURES_{etiq}.json', out)
    print(json.dumps(out, ensure_ascii=False, indent=1))
