"""Mesure un jeu de parametres par le chemin unique de b_mesures.py.

python d_mesurer.py <etiquette> <source> [partitions]
  <etiquette> : nom libre, ex. 'sans_contrainte' ou 'avec_contrainte'
  <source>    : '3C' pour les theta_PCAL de 3C (lecture seule), sinon un dossier sous donnees_privees\\
  [partitions]: liste separee par des virgules ; par defaut les trois. Les poids de sensibilite ne
                sont calibres que sur TRAIN, la partition de reference du verrou.

Ecrit donnees_privees\\MESURES_<etiquette>.csv (une ligne par sujet, identifiants pseudonymes : NON
PARTAGEABLE) et sorties\\MESURES_<etiquette>.json (distributions et parts, agregees : partageable).
"""
from commun6 import *
from b_mesures import *
import sys, time

PARTS = ('TRAIN', 'DEV', 'VALIDATION')


def charger(source, part):
    if source == '3C':
        return np.load(cal_3c(part) / 'theta_PCAL.npy'), pd.read_pickle(cal_3c(part) / 'patients.pkl')
    d = D / source / (part + '_CAL')
    return np.load(d / 'theta_ORDRE.npy'), pd.read_pickle(cal_3c(part) / 'patients.pkl')


def mesurer(th, bas, part, marge):
    L = []
    for p in range(len(th)):
        L.append(dict(partition=part, indice=p, **{NOMS[q]: float(th[p, q]) for q in range(4)},
                      basal_median_U_par_min=float(bas[p]),
                      **controle_3c(th[p], bas[p]),
                      **reponses_signees(th[p], bas[p]),
                      defaut_ordre=float(defauts_ordre(th[p], bas[p], marge).sum()),
                      ordre_respecte=bool(defauts_ordre(th[p], bas[p], marge).max() <= 0)))
    return pd.DataFrame(L)


if __name__ == '__main__':
    etiq, source = sys.argv[1], sys.argv[2]
    if len(sys.argv) > 3:
        PARTS = tuple(x.strip() for x in sys.argv[3].split(','))
        assert all(x in ('TRAIN', 'DEV', 'VALIDATION') for x in PARTS), PARTS
    marge = float(verifier('PROTOCOLE_6_PHASE1')['contrainte']['marge_mmol_par_L']) \
        if (V / 'PROTOCOLE_6_PHASE1.json').exists() else 0.30
    t0 = time.perf_counter()
    T = []
    for part in PARTS:
        th, mt = charger(source, part)
        T.append(mesurer(th, mt.basal_median_U_par_min.to_numpy(float), part, marge))
    T = pd.concat(T, ignore_index=True)
    T.round(6).to_csv(D / f'MESURES_{etiq}.csv', index=False, encoding='utf-8-sig')

    COLS = ('sensibilite_1U', 'repas_10g', 'evenements_60g_6U', 'derive_120min', 'part_evenements',
            'glucides_50g_a_120min', 'insuline_1U_a_120min', 'defaut_ordre')
    out = dict(date=maintenant(), etiquette=etiq, source=source, marge_mmol_par_L=marge,
               protocole_3c='reference_solution depuis Gp=Gs=9 mmol/L, basal median du patient, cascades '
                            'vides ; ecart maximal NON SIGNE a la trajectoire sans evenement',
               reponses_signees='Gp(dose, t) - Gp(0, t) aux instants 60, 90 et 120 min',
               par_partition={})
    for part in PARTS:
        q = T[T.partition == part]
        th = np.column_stack([q[n].to_numpy(float) for n in NOMS])
        out['par_partition'][part] = dict(
            sujets=int(len(q)),
            distributions={c: resume(q, c) for c in COLS},
            part_sensibilite_dans_0p5_6=round(float(((q.sensibilite_1U >= SENS_OK[0]) &
                                                     (q.sensibilite_1U <= SENS_OK[1])).mean()), 4),
            mediane_part_evenements=round(float(np.nanmedian(q.part_evenements)), 4),
            part_ordre_respecte=round(float(q.ordre_respecte.mean()), 4),
            part_a_la_borne={NOMS[j]: round(float(a_la_borne(th, j).mean()), 4) for j in range(4)})
    out['secondes'] = round(time.perf_counter() - t0, 1)
    ecrire(S / f'MESURES_{etiq}.json', out)
    print(json.dumps(out, ensure_ascii=False, indent=1))
