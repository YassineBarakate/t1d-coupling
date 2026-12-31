"""Indicateur d'evenement FUTUR aux 100 origines par patient de TRAIN hors DEV (sous-echantillon de 3B).

Un bolus >= 0,5 U ou >= 15 g de glucides survenant dans la fenetre de prevision (t, t+120 min],
c'est-a-dire les lignes k+1 a k+24 incluses. Lu sur une seule ligne, pas en somme glissante.

Cet indicateur ne sert QU'A PONDERER l'ajustement : il n'entre dans aucune entree de modele.
Le prior reste aveugle aux evenements futurs. Ecrit sorties\\EVENEMENTS_BIS.npz.
"""
from commun import *
import sys, time
from concurrent.futures import ProcessPoolExecutor
import acces, b_origines as bo

SEUIL_BOLUS, SEUIL_CARBS, FENETRE = .5, 15., 24


def un(a):
    s, i, commun = a
    r = bo.grille(acces.patient(s, i, bo.P))
    k, _ = bo.origines(r, 'TRAIN', commun)
    if len(k) == 0:
        return None
    loc = np.linspace(0, len(k) - 1, 100).round().astype(int)     # meme sous-echantillon que c_population
    kk = k[loc]
    B = np.nan_to_num(r['bolus'])
    C = np.nan_to_num(r['carbs'])
    j = kk[:, None] + np.arange(1, FENETRE + 1)                   # (t, t+120 min]
    ev = (B[j] >= SEUIL_BOLUS).any(1) | (C[j] >= SEUIL_CARBS).any(1)
    return ev, kk, (B[j] >= SEUIL_BOLUS).any(1), (C[j] >= SEUIL_CARBS).any(1)


if __name__ == '__main__':
    L = verifier('DECOUPAGE_3B_LOCK')
    T = [(s, i, i in L['communs'].get(s, [])) for s in sorted(L['TRAIN']) for i in L['TRAIN'][s]]
    t0 = time.time()
    with ProcessPoolExecutor(8) as ex:
        R = list(ex.map(un, T, chunksize=2))
    assert all(x is not None for x in R), 'patient sans origine'
    ev = np.concatenate([x[0] for x in R])
    kk = np.concatenate([x[1] for x in R])
    eb = np.concatenate([x[2] for x in R])
    ec = np.concatenate([x[3] for x in R])
    pat = np.repeat(np.arange(len(T)), 100).astype(np.int32)
    np.savez_compressed(S / 'EVENEMENTS_BIS.npz', evenement=ev, k=kk, bolus=eb, carbs=ec, pat=pat)
    print(json.dumps(dict(date=maintenant(), patients=len(T), origines=int(len(ev)),
                          part_evenement_pct=round(100 * float(ev.mean()), 2),
                          part_bolus_pct=round(100 * float(eb.mean()), 2),
                          part_carbs_pct=round(100 * float(ec.mean()), 2),
                          patients_sans_evenement=int((np.bincount(pat, ev.astype(float), len(T)) == 0).sum()),
                          seuils=dict(bolus_U=SEUIL_BOLUS, carbs_g=SEUIL_CARBS, fenetre_min=FENETRE * 5),
                          secondes=round(time.time() - t0)), ensure_ascii=False, indent=1))
