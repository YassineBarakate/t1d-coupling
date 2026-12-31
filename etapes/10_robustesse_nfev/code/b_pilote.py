"""Relance la calibration 3C aux deux budgets. python b_pilote.py

Pour budget = 55 puis 300, et pour TRAIN puis DEV (VALIDATION N'EST PAS OUVERTE), rejoue
`b_calibration_nfev.un_patient` sujet par sujet et range tout sous T1D_V6_NFEV300. Le `__main__` de
l'original n'est jamais execute : seules ses FONCTIONS sont importees, donc rien ne peut etre ecrit
dans les donnees de 3C.

CONTROLE A REPONSE CONNUE : au budget 55, les theta doivent reproduire theta_PCAL.npy et theta_M.npy
de 3C. Si ce n'est pas le cas, la copie ou le pilote differe de l'original, et la comparaison des deux
budgets ne veut rien dire. Le script s'arrete alors.

Sorties : donnees_privees\\nfev<N>\\<PART>_CAL\\theta_{PCAL,M}.npy, sorties\\CALIBRATION_<PART>_nfev<N>.json
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_calibration_nfev as CAL                      # noqa: E402 - charge numpy via commun
from commun import D as D3C, maintenant              # noqa: E402
import numpy as np, pandas as pd, json, time         # noqa: E402

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_NFEV300'))
BUDGETS = (55, 300)
PARTS = ('TRAIN', 'DEV')                              # VALIDATION volontairement absente
JEUX = ('PCAL', 'M')
TOL_REPRO = 0.0                                       # au bit pres : meme code, memes donnees


def charge(part):
    d = D3C / (part + '_CAL')
    ch = lambda q: np.load(d / f'{q}.npy', mmap_mode='r')          # noqa: E731
    pat = np.array(ch('pat'))
    X = np.column_stack((np.array(ch('gp0'), float), np.array(ch('z'), float),
                         np.array(ch('g0'), float)))
    return pat, X, np.array(ch('u'), float), np.array(ch('y'), float), int(pat.max()) + 1


if __name__ == '__main__':
    assert 'VALIDATION' not in PARTS, 'VALIDATION ne doit pas etre calibree ici'
    resume = {}
    for part in PARTS:
        pat, X, u, y, kp = charge(part)
        print(f'\n=== {part} : {kp} sujets, {len(pat)} origines de calibration')
        for budget in BUDGETS:
            CAL.NFEV = budget                                      # LA seule chose qui varie
            t0 = time.perf_counter()
            R = {j: [] for j in JEUX}
            for p in range(kp):
                i = pat == p
                for j in JEUX:
                    R[j].append(CAL.un_patient(X[i], u[i], y[i], j))
            sec = time.perf_counter() - t0
            dd = O / 'donnees_privees' / f'nfev{budget}' / (part + '_CAL')
            dd.mkdir(parents=True, exist_ok=True)
            th = {}
            for j in JEUX:
                th[j] = np.array([r['theta'] for r in R[j]], float)
                np.save(dd / f'theta_{j}.npy', th[j])

            # les status des TROIS departs, que le CSV de 3C ne conserve pas
            st = {j: np.array([[e[3] for e in r['essais']] for r in R[j]], int) for j in JEUX}
            out = dict(date=maintenant(), partition=part, budget_nfev=budget, sujets=kp,
                       origines=int(len(pat)), secondes=round(sec, 1),
                       replis={j: int(sum(r['repli'] for r in R[j])) for j in JEUX},
                       status_retenu_non_positif={j: int(sum(r['status'] <= 0 for r in R[j]))
                                                  for j in JEUX},
                       sujets_avec_un_depart_non_positif={j: int((st[j] <= 0).any(1).sum())
                                                          for j in JEUX},
                       departs_non_positifs={j: int((st[j] <= 0).sum()) for j in JEUX},
                       departs_par_sujet=3,
                       nfev_median={j: int(np.median([r['nfev'] for r in R[j]])) for j in JEUX},
                       nfev_q90={j: int(np.percentile([r['nfev'] for r in R[j]], 90)) for j in JEUX},
                       nfev_au_budget={j: int(sum(r['nfev'] >= budget for r in R[j])) for j in JEUX},
                       cout_median={j: round(float(np.nanmedian([r['cout'] for r in R[j]])), 8)
                                    for j in JEUX})
            (O / 'sorties' / f'CALIBRATION_{part}_nfev{budget}.json').write_text(
                json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
            pd.DataFrame([dict(partition=part, budget=budget, indice=p, jeu=j,
                               **{CAL.NOMS[q]: R[j][p]['theta'][q] for q in range(4)},
                               cout=R[j][p]['cout'], nfev=R[j][p]['nfev'],
                               status=R[j][p]['status'], repli=R[j][p]['repli'],
                               status_departs='|'.join(str(v) for v in st[j][p]))
                          for j in JEUX for p in range(kp)]).to_csv(
                O / f'CALIBRATION_{part}_nfev{budget}.csv', index=False, encoding='utf-8-sig')
            resume[f'{part}|{budget}'] = out
            print(f'  budget {budget:3d} : {sec:6.1f} s | replis {out["replis"]} | '
                  f'status retenu <= 0 {out["status_retenu_non_positif"]} | '
                  f'sujets avec un depart <= 0 {out["sujets_avec_un_depart_non_positif"]} | '
                  f'nfev median {out["nfev_median"]} | au budget {out["nfev_au_budget"]}')

            # --- CONTROLE A REPONSE CONNUE, au budget d'origine
            if budget == 55:
                for j in JEUX:
                    ref = np.load(D3C / (part + '_CAL') / f'theta_{j}.npy')
                    e = float(np.abs(ref - th[j]).max())
                    print(f'    controle {j:4s} : ecart max a theta_{j}.npy de 3C = {e:.3e} -> '
                          f'{"identique" if e <= TOL_REPRO else "ECART"}')
                    assert e <= TOL_REPRO, (f'la copie ne reproduit pas 3C sur {part}/{j} : la '
                                            f'comparaison des budgets serait sans valeur')
        del pat, X, u, y

    (O / 'sorties' / 'PILOTE.json').write_text(json.dumps(dict(
        date=maintenant(), budgets=list(BUDGETS), partitions=list(PARTS), jeux=list(JEUX),
        validation='NON OUVERTE', resume=resume), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\necrit sous {O}')
