"""Ouverture UNIQUE de VALIDATION : evaluation des 36 reseaux. python k_validation7.py

Ne tourne qu'apres j_verrou7.py. AUCUN REENTRAINEMENT, et ce n'est pas un raccourci : entrainer()
(modeles7.py) ne calcule de gradient que sur J, qui est TRAIN ; DEV n'intervient qu'a la ligne
`mard_patient(E, prevoir(E, net))`, qui ne fait que noter le score pour retenir la meilleure epoque.

La partition VALIDATION n'est pas reconstruite : ce sont les series preparees de l'etape 5, lues en
place et en lecture seule, donc le jeu est le meme au bit pres.

CE N'EST PAS UN TEST INDEPENDANT. VALIDATION a deja ete ouverte en 3B, en 3C, a l'etape 5 et en 6C.
C'est une reproduction sur d'autres sujets. test.parquet reste scelle.

Sorties : VALIDATION_7.csv, sorties\\VALIDATION_COMPLET_7.csv,
          donnees_privees\\VALIDATION\\mard_sujets_{bras}.npz
"""
from commun7 import *
from modeles7 import *
from stat6c import metriques, verifier_identite
from g_evaluer7 import reseaux
import torch

SEUILS = ((30, 7.0), (60, 12.0))     # horizon en minutes, seuil de MARD en % ; jamais optimises

if __name__ == '__main__':
    p = verifier('PROTOCOLE_7'); verifier_identite()
    ouv = verifier('VERROU_7')
    inv = {b: reseaux(b) for b in BRAS}
    vu = {f'{b}|{NT}|{W}|{s}': f['sha_meilleur'] for b in BRAS for s, _, f in inv[b]}
    assert vu == ouv['reseaux']['sha256'], 'les reseaux ont change depuis le gel'
    print(f'gel verifie : {len(vu)} reseaux identiques a VERROU_7')

    (P / 'VALIDATION').mkdir(parents=True, exist_ok=True)
    mt = pd.read_pickle(D / 'VALIDATION' / 'patients.pkl'); k = len(mt); norig = int(mt.n.sum())
    print(f'VALIDATION : {k} sujets, {norig} origines')

    X = {}; jeu = None; ctx_en_cours = None
    for bras in BRAS:
        src = 'Pin' if bras == 'Pin' else 'Pcal'          # largeur de contexte
        if src != ctx_en_cours:
            del jeu; jeu = None
            torch.cuda.empty_cache()
            jeu = Jeu('VALIDATION', NT, avec_q=False, bras=src)
            ctx_en_cours = src
            y = jeu.y.cpu().numpy(); pat = jeu.pat
            print(f'  jeu VALIDATION contexte {src} : {jeu.n} origines, {jeu.c.shape[1]} colonnes, '
                  f'prior [{float(jeu.prior.min()):.4f} ; {float(jeu.prior.max()):.4f}]', flush=True)
        for seed, rd, f in inv[bras]:
            net = creer(bras, NT, W, seed, jeu.c.shape[1])
            net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=DEV, weights_only=True))
            X[(bras, seed)] = metriques(prevoir(jeu, net).cpu().numpy(), y, pat, k)
            print(f'  {bras:5s} graine {seed:4d} MARD 60-90-120 '
                  f'{np.nanmean(X[(bras, seed)]["MARD"][:, LONG]):.4f}', flush=True)
            del net
        torch.cuda.empty_cache()
    X[('persistance', 0)] = metriques(np.repeat(jeu.g0.cpu().numpy()[:, None], 7, 1), y, pat, k)

    for b in [*BRAS, 'persistance']:
        np.savez_compressed(P / 'VALIDATION' / f'mard_sujets_{b}.npz',
                            **{f'{b}|{NT if b != "persistance" else 0}|{W if b != "persistance" else 0}|{s}':
                               d['MARD'] for (bb, s), d in X.items() if bb == b})
    np.savez_compressed(P / 'VALIDATION' / 'metriques_sujets_7.npz',
                        **{f'{b}|{s}|{q}': v for (b, s), d in X.items() for q, v in d.items()})

    L = []
    for (bras, s), d in X.items():
        for j, h in [*enumerate(H), ('long', '60-90-120')]:
            ligne = dict(bras=bras, nt=NT if bras != 'persistance' else 0,
                         w=W if bras != 'persistance' else 0, graine=s, horizon=str(h),
                         sujets=k, origines=norig,
                         **{c: round(float(np.nanmean(v[:, LONG] if j == 'long' else v[:, j])), 9)
                            for c, v in d.items()})
            for hs, seuil in SEUILS:
                ligne[f'sujets_sous_{seuil:g}pct_a_{hs}min'] = round(
                    100 * float(np.nanmean(d['MARD'][:, H.index(hs)] <= seuil)), 2)
            L.append(ligne)
    T = pd.DataFrame(L)
    T.to_csv(S / 'VALIDATION_COMPLET_7.csv', index=False, encoding='utf-8-sig')
    mes = ['MARD', 'MAE', 'RMSE', 'biais', 'MARD_hypo', 'MARD_hyper'] + \
          [c for c in T.columns if c.startswith('sujets_sous_')]
    moy = T[T.bras != 'persistance'].groupby(['bras', 'nt', 'w', 'horizon'])[mes].mean().reset_index()
    moy['graine'] = 'moyenne'; moy['sujets'] = k; moy['origines'] = norig
    R = pd.concat([T, moy], ignore_index=True).sort_values(['bras', 'nt', 'w', 'horizon', 'graine'])
    R.to_csv(O / 'VALIDATION_7.csv', index=False, encoding='utf-8-sig')
    print()
    print(R[R.graine == 'moyenne'][['bras', 'horizon', 'MARD', 'MAE', 'RMSE', 'biais',
                                    'MARD_hypo', 'MARD_hyper']].to_string(index=False))
    print()
    print(T[T.bras == 'persistance'][['horizon', 'MARD', 'MAE', 'RMSE', 'biais']].to_string(index=False))
