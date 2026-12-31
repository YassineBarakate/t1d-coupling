"""Relance en conservant le champ `essais` : les TROIS theta, pas le seul retenu. python e_essais.py

`un_patient` construit `essais` (b_calibration.py:78 et 83) avec, pour chacun des trois departs,
(cout, theta, nfev, status). Ni le __main__ de 3C ni le premier pilote d'ici ne l'ecrivaient : seuls
les trois `status` avaient ete gardes. Ce script le conserve en entier.

Les deux budgets sont rejoues : les theta RETENUS sont identiques a 55 et a 300 (deja etabli), mais
rien ne garantissait que les departs NON retenus le soient — leur nfev n'avait jamais ete releve.

VALIDATION n'est pas ouverte. Rien n'est ecrit hors de T1D_V6_NFEV300.

Sortie : donnees_privees\\essais_<PART>_nfev<N>.npz
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_calibration_nfev as CAL                      # noqa: E402 - charge numpy via commun
from commun import D as D3C, maintenant              # noqa: E402
import numpy as np, json, time                        # noqa: E402

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_NFEV300'))
BUDGETS = (55, 300)
PARTS = ('TRAIN', 'DEV')
JEUX = ('PCAL', 'M')
N_DEP = 3


def charge(part):
    d = D3C / (part + '_CAL')
    ch = lambda q: np.load(d / f'{q}.npy', mmap_mode='r')          # noqa: E731
    pat = np.array(ch('pat'))
    X = np.column_stack((np.array(ch('gp0'), float), np.array(ch('z'), float),
                         np.array(ch('g0'), float)))
    return pat, X, np.array(ch('u'), float), np.array(ch('y'), float), int(pat.max()) + 1


if __name__ == '__main__':
    assert 'VALIDATION' not in PARTS
    meta = {}
    for part in PARTS:
        pat, X, u, y, kp = charge(part)
        print(f'\n=== {part} : {kp} sujets')
        for budget in BUDGETS:
            CAL.NFEV = budget
            t0 = time.perf_counter()
            TH = {j: np.full((kp, N_DEP, 4), np.nan) for j in JEUX}
            CT = {j: np.full((kp, N_DEP), np.nan) for j in JEUX}
            NF = {j: np.zeros((kp, N_DEP), int) for j in JEUX}
            ST = {j: np.zeros((kp, N_DEP), int) for j in JEUX}
            RET = {j: np.full(kp, -1, int) for j in JEUX}           # index du depart retenu
            REP = {j: np.zeros(kp, bool) for j in JEUX}
            for p in range(kp):
                i = pat == p
                for j in JEUX:
                    r = CAL.un_patient(X[i], u[i], y[i], j)
                    for d, (c, th, nf, st) in enumerate(r['essais']):
                        CT[j][p, d] = c; TH[j][p, d] = th; NF[j][p, d] = nf; ST[j][p, d] = st
                    REP[j][p] = r['repli']
                    if not r['repli']:
                        # le depart retenu est celui du cout le plus bas PARMI LES VALIDES,
                        # exactement comme min(ok, key=...) a la ligne 79 de l'original
                        ok = [d for d in range(N_DEP)
                              if np.isfinite(CT[j][p, d]) and ST[j][p, d] > 0
                              and np.isfinite(TH[j][p, d]).all()]
                        RET[j][p] = min(ok, key=lambda d: CT[j][p, d]) if ok else -1
            sec = time.perf_counter() - t0
            f = O / 'donnees_privees' / f'essais_{part}_nfev{budget}.npz'
            np.savez_compressed(f, **{f'theta_{j}': TH[j] for j in JEUX},
                                **{f'cout_{j}': CT[j] for j in JEUX},
                                **{f'nfev_{j}': NF[j] for j in JEUX},
                                **{f'status_{j}': ST[j] for j in JEUX},
                                **{f'retenu_{j}': RET[j] for j in JEUX},
                                **{f'repli_{j}': REP[j] for j in JEUX},
                                departs=CAL.departs())
            meta[f'{part}|{budget}'] = dict(
                sujets=kp, secondes=round(sec, 1),
                nfev_max_tous_departs={j: int(NF[j].max()) for j in JEUX},
                nfev_au_budget_tous_departs={j: int((NF[j] >= budget).sum()) for j in JEUX},
                departs_invalides={j: int((ST[j] <= 0).sum()) for j in JEUX},
                fichier=str(f))
            print(f'  budget {budget:3d} : {sec:6.1f} s | nfev max sur les 3 departs '
                  f'{meta[f"{part}|{budget}"]["nfev_max_tous_departs"]} | au budget '
                  f'{meta[f"{part}|{budget}"]["nfev_au_budget_tous_departs"]} | departs invalides '
                  f'{meta[f"{part}|{budget}"]["departs_invalides"]}')

            # --- controle : le theta retenu ici doit egaler celui du premier pilote
            for j in JEUX:
                ref = np.load(O / 'donnees_privees' / f'nfev{budget}' / (part + '_CAL')
                              / f'theta_{j}.npy')
                mine = np.array([TH[j][p, RET[j][p]] if RET[j][p] >= 0 else ref[p]
                                 for p in range(kp)])
                e = float(np.abs(ref - mine).max())
                assert e == 0., f'{part}/{j}/{budget} : le depart retenu reconstruit differe ({e:.3e})'
            print('    controle : le depart retenu reconstruit egale theta_*.npy a 0,000e+00')
        del pat, X, u, y

    (O / 'sorties' / 'ESSAIS.json').write_text(json.dumps(dict(
        date=maintenant(), budgets=list(BUDGETS), partitions=list(PARTS), jeux=list(JEUX),
        departs_par_sujet=N_DEP, validation='NON OUVERTE',
        contenu='theta (n,3,4), cout (n,3), nfev (n,3), status (n,3), retenu (n,), repli (n,)',
        regle_du_retenu='cout le plus bas parmi les departs a status > 0 et theta fini, comme '
                        'min(ok, key=...) a b_calibration.py:79',
        meta=meta), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\necrit : {O / "sorties" / "ESSAIS.json"}')
