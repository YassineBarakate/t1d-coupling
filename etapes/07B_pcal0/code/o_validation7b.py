"""Ouverture UNIQUE de VALIDATION : evaluation des 36 reseaux. python o_validation7b.py

Ne tourne qu'apres n_verrou7b.py. AUCUN REENTRAINEMENT, et ce n'est pas un raccourci : entrainer()
(modeles7b.py) ne calcule de gradient que sur J, qui est TRAIN ; DEV n'intervient qu'a la ligne
`mard_patient(E, prevoir(E, net))`, qui ne fait que noter le score pour retenir la meilleure epoque.

La partition VALIDATION n'est pas reconstruite : ce sont les series preparees de l'etape 5, lues en
place et en lecture seule, donc le jeu est le meme au bit pres. Un seul jeu suffit, les trois bras
partageant les 23 memes colonnes de contexte.

CE N'EST PAS UN TEST INDEPENDANT. C'est la SIXIEME ouverture de VALIDATION du projet : 3B, 3C,
etape 5, 6C, etape 7, puis celle-ci ; et elle a de plus ete mesuree sans verdict en 6B, 6D et 6E.
C'est une reproduction sur d'autres sujets. test.parquet reste scelle.

Controle croise : D et Pcal ont deja ete evalues sur VALIDATION par 6C et par l'etape 7. Leurs MARD
par sujet sont relus en lecture seule et compares SUJET PAR SUJET.

Sorties : VALIDATION_7B.csv, sorties\\VALIDATION_COMPLET_7B.csv,
          donnees_privees\\VALIDATION\\mard_sujets_{bras}.npz
"""
from commun7b import *
from modeles7b import *
from stat6c import metriques, verifier_identite
from g_evaluer7b import reseaux, N_COLONNES_ATTENDU
import torch

SEUILS = ((30, 7.0), (60, 12.0))     # horizon en minutes, seuil de MARD en % ; jamais optimises

if __name__ == '__main__':
    p = verifier('PROTOCOLE_7B'); verifier_identite(); verrous_bien_places()
    ouv = verifier('VERROU_7B')
    inv = {b: reseaux(b) for b in BRAS_EVALUES}
    vu = {f'{b}|{NT}|{W}|{s}': f['sha_meilleur'] for b in BRAS_EVALUES for s, _, f in inv[b]}
    assert vu == ouv['reseaux']['sha256'], 'les reseaux ont change depuis le gel'
    print(f'gel verifie : {len(vu)} reseaux identiques a VERROU_7B')

    (P / 'VALIDATION').mkdir(parents=True, exist_ok=True)
    mt = pd.read_pickle(D / 'VALIDATION' / 'patients.pkl'); k = len(mt); norig = int(mt.n.sum())
    print(f'VALIDATION : {k} sujets, {norig} origines')

    jeu = Jeu('VALIDATION', NT, avec_q=False, bras='Pcal')
    y = jeu.y.cpu().numpy(); pat = jeu.pat; nc = int(jeu.c.shape[1])
    assert nc == N_COLONNES_ATTENDU, f'contexte de {nc} colonnes, {N_COLONNES_ATTENDU} attendues'
    print(f'  jeu VALIDATION : {jeu.n} origines, {nc} colonnes, '
          f'prior [{float(jeu.prior.min()):.4f} ; {float(jeu.prior.max()):.4f}]', flush=True)

    X = {}
    for bras in BRAS_EVALUES:
        for seed, rd, f in inv[bras]:
            net = creer(bras, NT, W, seed, nc)
            net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=DEV, weights_only=True))
            X[(bras, seed)] = metriques(prevoir(jeu, net).cpu().numpy(), y, pat, k)
            print(f'  {bras:6s} graine {seed:4d} MARD 60-90-120 '
                  f'{np.nanmean(X[(bras, seed)]["MARD"][:, LONG]):.4f}', flush=True)
            del net
        torch.cuda.empty_cache()
    X[('persistance', 0)] = metriques(np.repeat(jeu.g0.cpu().numpy()[:, None], 7, 1), y, pat, k)

    for b in [*BRAS_EVALUES, 'persistance']:
        np.savez_compressed(P / 'VALIDATION' / f'mard_sujets_{b}.npz',
                            **{f'{b}|{NT if b != "persistance" else 0}|{W if b != "persistance" else 0}|{s}':
                               d['MARD'] for (bb, s), d in X.items() if bb == b})
    np.savez_compressed(P / 'VALIDATION' / 'metriques_sujets_7B.npz',
                        **{f'{b}|{s}|{q}': v for (b, s), d in X.items() for q, v in d.items()})

    # ---------------------------------------------------------------- controles croises
    cc = {}
    for nom, racine in (('6C', P6C / 'VALIDATION'), ('etape_7', E7 / 'donnees_privees' / 'VALIDATION')):
        for b in ('D', 'Pcal'):
            fz = racine / f'mard_sujets_{b}.npz'
            if not fz.exists():
                continue
            Z = np.load(fz)
            e = {s: float(np.abs(Z[f'{b}|{NT}|{W}|{s}'] - X[(b, s)]['MARD']).max())
                 for s in sorted(GRAINES)}
            cc[f'{b}_{nom}'] = dict(ecart_max=max(e.values()), accord=bool(max(e.values()) == 0.0),
                                    par_graine=e)
            print(f'  controle croise {b:5s} contre {nom:8s} : ecart max {max(e.values()):.3e}')
    for nom, fz in (('6C', P6C / 'VALIDATION' / 'mard_sujets_persistance.npz'),
                    ('etape_7', E7 / 'donnees_privees' / 'VALIDATION' / 'mard_sujets_persistance.npz')):
        if fz.exists():
            ref = np.load(fz); ecart = float(np.abs(ref[ref.files[0]] - X[('persistance', 0)]['MARD']).max())
            cc[f'persistance_{nom}'] = dict(ecart_max=ecart, accord=bool(ecart == 0.0))
            print(f'  persistance : ecart a {nom} {ecart:.3e}')
    ecrire(S / 'CONTROLE_VALIDATION_7B.json', dict(quand=maintenant(), sujets=k, origines=norig,
                                                   ouverture='sixieme du projet', controles=cc))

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
    T.to_csv(S / 'VALIDATION_COMPLET_7B.csv', index=False, encoding='utf-8-sig')
    mes = ['MARD', 'MAE', 'RMSE', 'biais', 'MARD_hypo', 'MARD_hyper'] + \
          [c for c in T.columns if c.startswith('sujets_sous_')]
    moy = T[T.bras != 'persistance'].groupby(['bras', 'nt', 'w', 'horizon'])[mes].mean().reset_index()
    moy['graine'] = 'moyenne'; moy['sujets'] = k; moy['origines'] = norig
    R = pd.concat([T, moy], ignore_index=True).sort_values(['bras', 'nt', 'w', 'horizon', 'graine'])
    R.to_csv(O / 'VALIDATION_7B.csv', index=False, encoding='utf-8-sig')
    print()
    print(R[R.graine == 'moyenne'][['bras', 'horizon', 'MARD', 'MAE', 'RMSE', 'biais',
                                    'MARD_hypo', 'MARD_hyper']].to_string(index=False))
