"""Phi sur DEV aux deux budgets, et comparaison des theta. python c_evaluer.py

Trois mesures, exactement celles que le mandat demande :
  1. MARD_long de Phi sur DEV, ancien budget (55) et nouveau (300) ;
  2. nombre de sujets dont le theta a change de plus de 1 % (en relatif, composante par composante) ;
  3. nombre de sujets a status <= 0 dans chaque cas, deja compte par le pilote et repris ici.

CONTROLE A REPONSE CONNUE : au budget 55, le MARD_long doit redonner le chiffre publie du prior nu de
3C sur DEV, 21,984 (TABLEAU_MARD.csv, prior nu Pcal). VALIDATION n'est pas touchee.

Sorties : RESULTATS_NFEV.csv, sorties\\COMPARAISON_NFEV.json
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_8', 'code'))
from commun8 import *                                  # noqa: E402 - charge numba/MKL avant numpy
from e_grille8 import predire                          # noqa: E402
import json, time                                      # noqa: E402

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_NFEV300'))
TAB = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_TABLEAU_HORIZONS')) / 'sorties' / 'TABLEAU_MARD.csv'
BUDGETS = (55, 300)
LOT = 200_000
SEUIL = .01                                            # « change de plus de 1 % », en relatif


def origines(part):
    d = D / part
    ret = np.load(d / 'retenu.npy')
    g = lambda q: np.array(np.load(d / f'{q}.npy', mmap_mode='r')[ret])      # noqa: E731
    return (np.column_stack((g('gp0').astype(float), g('z').astype(float),
                             g('g0').astype(float))),
            g('u').astype(float), g('y').astype(float), g('pat').astype(int))


def mard(etat, u, y, pat, th, n):
    som = np.zeros((n, 7)); cpt = np.zeros(n)
    for d0 in range(0, len(u), LOT):
        sl = slice(d0, min(d0 + LOT, len(u)))
        e = np.abs(predire(etat[sl], u[sl], th[pat[sl]]) - y[sl]) / y[sl] * 100
        np.add.at(som, pat[sl], e); np.add.at(cpt, pat[sl], 1)
    vus = cpt > 0
    return (som[vus] / cpt[vus, None]).mean(0)


if __name__ == '__main__':
    garde_validation_8('DEV')
    t0 = time.time()
    etat, u, y, pat = origines('DEV')
    n = int(pat.max()) + 1
    print(f'DEV : {len(u)} origines d evaluation, {len(np.unique(pat))} sujets')

    TH = {b: np.asarray(np.load(O / 'donnees_privees' / f'nfev{b}' / 'DEV_CAL' / 'theta_PCAL.npy'),
                        float) for b in BUDGETS}
    M = {}
    L = []
    for b in BUDGETS:
        m = mard(etat, u, y, pat, TH[b], n)
        M[b] = m
        L.append(dict(budget=b, **{f'MARD_{h}': round(float(v), 6) for h, v in zip(H, m)},
                      MARD_60_90_120=round(float(m[4:7].mean()), 6),
                      sujets=int(len(np.unique(pat))), origines=int(len(u))))
        print(f'  budget {b:3d} : MARD_5 {m[0]:.6f} | MARD_30 {m[3]:.6f} | '
              f'60-90-120 {m[4:7].mean():.6f}')

    # --- comparaison des theta, sujet par sujet
    a, c = TH[55], TH[300]
    rel = np.abs(c - a) / np.maximum(np.abs(a), 1e-30)
    change = (rel > SEUIL).any(1)
    par_param = {NOM: int((rel[:, j] > SEUIL).sum()) for j, NOM in
                 enumerate(('kappa_I', 'kappa_M', 'Gref', 'SG'))}
    print(f'\ntheta : {int(change.sum())} sujets sur {len(a)} changent de plus de '
          f'{100 * SEUIL:.0f} % sur au moins une composante')
    print(f'  par parametre : {par_param}')
    print(f'  ecart relatif maximal observe : {rel.max():.3e} | ecart absolu maximal : '
          f'{np.abs(c - a).max():.3e}')

    # --- contrôle a reponse connue
    tab = pd.read_csv(TAB, encoding='utf-8-sig')
    publie = float(tab[(tab.partition == 'DEV') & (tab.horizon == '60-90-120')
                       & (tab.predicteur == 'prior nu Pcal')].moyenne.iloc[0])
    obtenu = float(M[55][4:7].mean())
    e = abs(publie - obtenu)
    print(f'\ncontrole : MARD_long a 55 = {obtenu:.6f} contre {publie:.6f} publie -> '
          f'{"accord" if e <= 5e-4 else "ECART"}')
    assert e <= 5e-4, 'le chemin d evaluation ne reproduit pas le chiffre publie de 3C'

    # --- les status, repris des JSON du pilote
    st = {}
    for part in ('TRAIN', 'DEV'):
        for b in BUDGETS:
            d = json.loads((O / 'sorties' / f'CALIBRATION_{part}_nfev{b}.json')
                           .read_text(encoding='utf-8'))
            st[f'{part}|{b}'] = {k: d[k] for k in
                                 ('replis', 'status_retenu_non_positif',
                                  'sujets_avec_un_depart_non_positif', 'departs_non_positifs',
                                  'nfev_median', 'nfev_q90', 'nfev_au_budget', 'secondes')}

    pd.DataFrame(L).to_csv(O / 'RESULTATS_NFEV.csv', index=False, encoding='utf-8-sig')
    (O / 'sorties' / 'COMPARAISON_NFEV.json').write_text(json.dumps(dict(
        date=pd.Timestamp.now().isoformat(timespec='seconds'),
        partition_evaluee='DEV', origines=int(len(u)), sujets=int(len(np.unique(pat))),
        MARD=dict({str(b): L[i] for i, b in enumerate(BUDGETS)}),
        MARD_long=dict({str(b): round(float(M[b][4:7].mean()), 6) for b in BUDGETS}),
        difference_MARD_long=round(float(M[300][4:7].mean() - M[55][4:7].mean()), 9),
        theta=dict(seuil_relatif=SEUIL, sujets=int(len(a)),
                   sujets_changes=int(change.sum()), par_parametre=par_param,
                   ecart_relatif_max=float(rel.max()),
                   ecart_absolu_max=float(np.abs(c - a).max()),
                   identiques_au_bit_pres=bool(np.array_equal(a, c))),
        status=st,
        controle_a_reponse_connue=dict(publie=publie, recalcule=obtenu, ecart=round(e, 9),
                                       source='TABLEAU_MARD.csv, prior nu Pcal, DEV, 60-90-120',
                                       accord=True),
        validation='NON OUVERTE',
        duree_min=round((time.time() - t0) / 60, 2)), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\necrit : {O / "RESULTATS_NFEV.csv"} et {O / "sorties" / "COMPARAISON_NFEV.json"}')
