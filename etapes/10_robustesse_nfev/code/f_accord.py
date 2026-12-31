"""Les trois departs convergent-ils vers le meme theta ? python f_accord.py

DEFINITIONS, posees avant de mesurer :

  * accord a 1 % : pour chaque composante j, l'etendue des trois valeurs rapportee a celle du depart
    RETENU, soit (max_d theta[d,j] - min_d theta[d,j]) / |theta[retenu,j]|. Le sujet est dit d'accord
    si cette quantite est <= 1 % sur les QUATRE composantes a la fois.
  * meilleur et pire depart : par le COUT, celui-la meme qui sert a choisir (b_calibration.py:79).
    L'ecart relatif entre les deux est max_j |theta[pire,j] - theta[meilleur,j]| / |theta[meilleur,j]|.
  * depart 1 : les parametres de population de 3B, premier de `departs()` (b_calibration.py:30-32).

Sorties : ACCORD_DEPARTS.csv, sorties\\ACCORD_DEPARTS.json
"""
import os
from pathlib import Path
import json
import numpy as np
import pandas as pd

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_NFEV300'))
BUDGETS = (55, 300)
PARTS = ('TRAIN', 'DEV')
JEUX = ('PCAL', 'M')
NOMS = ('kappa_I', 'kappa_M', 'Gref', 'SG')
SEUIL = .01
# Le jeu M fixe kappa_I = kappa_M = 0 : ces deux colonnes ne sont pas ajustees et un ecart relatif
# n'y a pas de sens (0/0). On les exclut pour ce jeu, et on le dit.
COLS = {'PCAL': (0, 1, 2, 3), 'M': (2, 3)}

if __name__ == '__main__':
    L, D = [], {}
    for part in PARTS:
        for b in BUDGETS:
            z = np.load(O / 'donnees_privees' / f'essais_{part}_nfev{b}.npz')
            for j in JEUX:
                th = z[f'theta_{j}']; ct = z[f'cout_{j}']; st = z[f'status_{j}']
                ret = z[f'retenu_{j}']; rep = z[f'repli_{j}']
                n = len(th); cols = list(COLS[j])
                valides = (st > 0) & np.isfinite(ct) & np.isfinite(th).all(2)
                thc = th[:, :, cols]

                # --- accord entre les trois departs, composante par composante
                etendue = thc.max(1) - thc.min(1)
                base = np.abs(th[np.arange(n), ret][:, cols])
                rel = etendue / np.maximum(base, 1e-30)
                pire_comp = rel.max(1)
                accord = pire_comp <= SEUIL

                # --- meilleur contre pire depart, par le cout
                ctm = np.where(valides, ct, np.inf)
                i_best = ctm.argmin(1)
                ctM = np.where(valides, ct, -np.inf)
                i_pire = ctM.argmax(1)
                tb = thc[np.arange(n), i_best]; tp = thc[np.arange(n), i_pire]
                ecart_bp = (np.abs(tp - tb) / np.maximum(np.abs(tb), 1e-30)).max(1)

                # --- le depart retenu est-il le premier ?
                pas_le_1 = ret != 0

                d = dict(
                    partition=part, budget=b, jeu=j, sujets=int(n),
                    composantes_comparees=[NOMS[c] for c in cols],
                    replis=int(rep.sum()), departs_invalides=int((~valides).sum()),
                    accord_1pct_pct=round(100 * float(accord.mean()), 2),
                    accord_1pct_sujets=int(accord.sum()),
                    ecart_entre_departs=dict(
                        mediane=float(np.median(pire_comp)), p90=float(np.percentile(pire_comp, 90)),
                        maximum=float(pire_comp.max())),
                    meilleur_contre_pire=dict(
                        mediane=float(np.median(ecart_bp)), p90=float(np.percentile(ecart_bp, 90)),
                        maximum=float(ecart_bp.max())),
                    retenu_pas_le_depart_1_pct=round(100 * float(pas_le_1.mean()), 2),
                    retenu_pas_le_depart_1_sujets=int(pas_le_1.sum()),
                    retenu_par_depart={f'depart_{k + 1}': int((ret == k).sum()) for k in range(3)},
                    cout_ecart_relatif_best_vs_pire=dict(
                        mediane=float(np.median((ctM.max(1) - ctm.min(1))
                                                / np.maximum(ctm.min(1), 1e-30))),
                        maximum=float(((ctM.max(1) - ctm.min(1))
                                       / np.maximum(ctm.min(1), 1e-30)).max())))
                D[f'{part}|{b}|{j}'] = d
                L.append(dict(partition=part, budget=b, jeu=j, sujets=n,
                              accord_1pct_pct=d['accord_1pct_pct'],
                              ecart_median=d['ecart_entre_departs']['mediane'],
                              ecart_max=d['ecart_entre_departs']['maximum'],
                              best_vs_pire_median=d['meilleur_contre_pire']['mediane'],
                              best_vs_pire_max=d['meilleur_contre_pire']['maximum'],
                              retenu_pas_le_1_pct=d['retenu_pas_le_depart_1_pct'],
                              **d['retenu_par_depart']))
                print(f'{part:6s} nfev{b:<4d} {j:5s} ({len(cols)} composantes) : '
                      f'accord a 1 % {d["accord_1pct_pct"]:6.2f} % | ecart entre departs median '
                      f'{d["ecart_entre_departs"]["mediane"]:.3e} max '
                      f'{d["ecart_entre_departs"]["maximum"]:.3e}')
                print(f'              meilleur contre pire : median '
                      f'{d["meilleur_contre_pire"]["mediane"]:.3e}, max '
                      f'{d["meilleur_contre_pire"]["maximum"]:.3e} | retenu != depart 1 : '
                      f'{d["retenu_pas_le_depart_1_pct"]:6.2f} % | par depart '
                      f'{d["retenu_par_depart"]}')

    pd.DataFrame(L).to_csv(O / 'ACCORD_DEPARTS.csv', index=False, encoding='utf-8-sig')
    (O / 'sorties' / 'ACCORD_DEPARTS.json').write_text(json.dumps(dict(
        date=pd.Timestamp.now().isoformat(timespec='seconds'), seuil_accord=SEUIL,
        definitions=dict(
            accord='etendue des trois valeurs rapportee a celle du depart retenu, <= 1 % sur toutes '
                   'les composantes ajustees',
            meilleur_et_pire='par le cout, celui qui sert a choisir (b_calibration.py:79)',
            depart_1='parametres de population de 3B'),
        jeu_M='kappa_I et kappa_M y sont fixes a 0 et ne sont pas ajustes : seules Gref et SG sont '
              'comparees',
        resultats=D), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\necrit : {O / "ACCORD_DEPARTS.csv"}')
