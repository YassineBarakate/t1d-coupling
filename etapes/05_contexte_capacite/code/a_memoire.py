"""Phase 0a, premiere mesure : taille reelle des series completes par sujet, et memoire vive necessaire.

Mesure, sans ouvrir les parquet : la grille de 3B/3C va de dmin a dmax par pas de 5 min (b_origines.grille),
donc le nombre de pas vaut (dmax - dmin)/300 + 1. Les dates sont lues dans passe1_train.pkl (etape 3A).
Deux dispositions comparees :
  - 'plein'   : 6 canaux float32, ce que le reseau consomme aujourd'hui ;
  - 'compact' : CGM float32 + masque uint8 + 3 canaux d'evenements float32, les 2 canaux derives
                (constante, pente) etant calcules a la volee sur le lot.
"""
from commun5 import *

OCTETS = dict(plein=CANAUX * 4, compact=4 + 1 + 3 * 4)


if __name__ == '__main__':
    P = pd.read_pickle(A3 / 'sorties/passe1_train.pkl').set_index(['s', 'i'])
    L = decoupage(); R = {}; tot = 0; jours_tot = 0.
    for part in ('TRAIN', 'DEV', 'VALIDATION'):
        k = sujets_de(part); q = P.loc[k]
        pas = ((q.dmax - q.dmin).dt.total_seconds() / 300).round().astype(int) + 1
        jours = pas / 288
        R[part] = dict(sujets=len(k), pas_5min=int(pas.sum()), jours=float(jours.sum()),
                       jours_med=float(jours.median()), jours_min=float(jours.min()), jours_max=float(jours.max()),
                       lignes_parquet=int(q.n.sum()), remplissage=float(q.n.sum() / pas.sum()),
                       **{f'Mo_{d}': round(pas.sum() * o / 1e6, 1) for d, o in OCTETS.items()})
        tot += int(pas.sum()); jours_tot += float(jours.sum())
    R['TOTAL'] = dict(sujets=sum(R[p]['sujets'] for p in ('TRAIN', 'DEV', 'VALIDATION')), pas_5min=tot,
                      jours=jours_tot, **{f'Mo_{d}': round(tot * o / 1e6, 1) for d, o in OCTETS.items()})
    R['TRAIN_DEV'] = {f'Mo_{d}': round((R['TRAIN']['pas_5min'] + R['DEV']['pas_5min']) * o / 1e6, 1) for d, o in OCTETS.items()}
    R['estimation_mandat'] = dict(jours=328000, Mo_plein=round(328000 * 288 * CANAUX * 4 / 1e6, 1),
                                  ecart_jours_pct=round(100 * (jours_tot / 328000 - 1), 1))
    # index des origines : (sujet int16, position int32) par origine, a comparer aux fenetres materialisees
    R['par_origine_octets'] = dict(index=2 + 4, fenetre_materialisee={f'{c} pas': c * CANAUX * 4 for c in CONTEXTES})
    ecrire(S / 'MEMOIRE.json', R)
    print(json.dumps(R, indent=1, ensure_ascii=False))
