"""Evaluation des 36 reseaux de l'etape 7B sur DEV COMPLET, plus la persistance. python g_evaluer7b.py

Trois bras evalues, douze graines chacun : D, Pcal (les 24 de 6C, repris TELS QUELS, empreintes
verifiees contre VERROU_6C.json) et Pcal0 (les 12 entraines ici).

UN SEUL jeu DEV suffit, contrairement a l'etape 7 : les trois bras partagent la MEME largeur de
contexte (23 colonnes) et le MEME theta de 3C. Pcal0 n'ajoute aucune entree, c'est la definition du
bras ; le controle en est ici, et non seulement dans la campagne.

Controles croises, sujet par sujet :
  * D et Pcal contre 6C (qui les a evalues le premier) ;
  * D et Pcal contre l'etape 7 (qui les a repris aussi) ;
  * la persistance contre l'etape 5, 6C et l'etape 7.
Tout ecart non nul invalide la comparaison.

Sorties : sorties\\DEV_COMPLET_7B.csv, donnees_privees\\DEV\\mard_sujets_{bras}.npz,
          sorties\\EVALUATION_DEV_7B.json
"""
from commun7b import *
from modeles7b import *
from stat6c import metriques, verifier_identite
import torch

RACINE = {'D': M6C, 'Pcal': M6C, 'Pcal0': M}        # ou vivent les reseaux de chaque bras
N_COLONNES_ATTENDU = 23                             # Pcal0 n'ajoute AUCUNE colonne de contexte


def reseaux(bras):
    """Les fini.json du regime retenu, tries par graine."""
    out = []
    for rd in sorted((RACINE[bras] / bras / f'{NT}_{W}').glob('*/fini.json')):
        f = lire(rd)
        assert (f['nt'], f['w'], f['batch'], f['epochs']) == (NT, W, LOT, 25), f'regime inattendu : {rd}'
        assert len(f['hist']) == 25, f'{rd} : {len(f["hist"])} epoques sur 25'
        assert sha(rd.parent / 'meilleur.pt') == f['sha_meilleur'], f'empreinte changee : {rd}'
        out.append((f['seed'], rd.parent, f))
    return out


if __name__ == '__main__':
    p = verifier('PROTOCOLE_7B'); ident = verifier_identite(verbeux=True)
    print('  ' + str(verrous_bien_places()['hors_du_dossier']))
    gr = lire(V / 'GRAINES_7B.json')
    assert sha(V / 'GRAINES_7B.json') == p['graines_sha256'], 'les graines ont change'
    attendu = sorted(GRAINES)

    # --- les 24 reseaux repris de 6C doivent etre intacts a leurs empreintes de 6C
    v6c = verifier('VERROU_6C', racine=O6C / 'verrous')
    intacts = 0
    for b in ('D', 'Pcal'):
        for s in attendu:
            cle = f'{b}|{NT}|{W}|{s}'
            assert sha(M6C / b / f'{NT}_{W}' / str(s) / 'meilleur.pt') == v6c['reseaux']['sha256'][cle], \
                f'{cle} modifie'
            intacts += 1
    print(f'  {intacts} reseaux de 6C verifies intacts a leurs empreintes de VERROU_6C')

    inv = {b: reseaux(b) for b in BRAS_EVALUES}
    for b in BRAS_EVALUES:
        assert sorted(s for s, _, _ in inv[b]) == attendu, f'{b} : graines inattendues'
        print(f'{b:6s} {len(inv[b])} reseaux, racine {RACINE[b].name}')

    # --- capacite : Pcal0 doit avoir exactement les parametres de Pcal
    cap = {b: sorted({f['parametres'] for _, _, f in inv[b]}) for b in BRAS_EVALUES}
    for b, v in cap.items():
        assert len(v) == 1, f'{b} : plusieurs comptes de parametres {v}'
    assert cap['Pcal0'][0] == cap['Pcal'][0], 'Pcal0 n a pas la capacite de Pcal'
    print(f'  parametres : D {cap["D"][0]}, Pcal {cap["Pcal"][0]}, Pcal0 {cap["Pcal0"][0]}')

    (P / 'DEV').mkdir(parents=True, exist_ok=True)
    mt = pd.read_pickle(D / 'DEV' / 'patients.pkl'); k = len(mt)
    L = []; store = {}
    jr = dict(identite_fonctions=ident, reseaux={}, controle_croise={},
              reseaux_6C_intacts=intacts, parametres={b: cap[b][0] for b in BRAS_EVALUES})

    jeu = Jeu('DEV', NT, avec_q=False, bras='Pcal')     # un seul jeu : meme contexte pour les trois
    y = jeu.y.cpu().numpy(); pat = jeu.pat; nc = int(jeu.c.shape[1])
    assert nc == N_COLONNES_ATTENDU, f'contexte de {nc} colonnes, {N_COLONNES_ATTENDU} attendues'
    pr_min = float(jeu.prior.min()); pr_plancher = float((jeu.prior <= .1 + 1e-6).float().mean())
    print(f'  jeu DEV : {jeu.n} origines, {nc} colonnes, prior [{pr_min:.4f} ; '
          f'{float(jeu.prior.max()):.4f}], part au plancher 0,1 = {100 * pr_plancher:.3f} %')
    jr['reseaux']['jeu_DEV'] = dict(origines=int(jeu.n), colonnes=nc, prior_min=round(pr_min, 7),
                                    prior_max=round(float(jeu.prior.max()), 7),
                                    part_au_plancher_pct=round(100 * pr_plancher, 5),
                                    un_seul_jeu='les trois bras partagent les 23 memes colonnes')

    for bras in BRAS_EVALUES:
        store[bras] = {}
        for seed, rd, f in inv[bras]:
            net = creer(bras, NT, W, seed, nc)
            net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=DEV, weights_only=True))
            m = metriques(prevoir(jeu, net).cpu().numpy(), y, pat, k)
            store[bras][f'{bras}|{NT}|{W}|{seed}'] = m['MARD']
            for j, h in [*enumerate(H), ('long', '60-90-120')]:
                L.append(dict(bras=bras, nt=NT, w=W, graine=seed, horizon=str(h), sujets=k,
                              origines=int(mt.n.sum()), epoque=f['meilleure_epoque'],
                              DEV_selection=round(f['DEV_long'], 4),
                              **{c: round(float(np.nanmean(v[:, LONG] if j == 'long' else v[:, j])), 9)
                                 for c, v in m.items()}))
            print(f'  {bras:6s} graine {seed:4d} epoque {f["meilleure_epoque"]:2d} '
                  f'MARD 60-90-120 {L[-1]["MARD"]:.4f}', flush=True)
            del net
        torch.cuda.empty_cache()

    # ---------------------------------------------------------------- persistance, recalculee ici
    g0 = jeu.g0.cpu().numpy()
    mp = metriques(np.repeat(g0[:, None], 7, 1), y, pat, k)
    store['persistance'] = {'persistance|0|0|0': mp['MARD']}
    for j, h in [*enumerate(H), ('long', '60-90-120')]:
        L.append(dict(bras='persistance', nt=0, w=0, graine=0, horizon=str(h), sujets=k,
                      origines=int(mt.n.sum()), epoque=0, DEV_selection=0.0,
                      **{c: round(float(np.nanmean(v[:, LONG] if j == 'long' else v[:, j])), 9)
                         for c, v in mp.items()}))
    for nom, f in (('etape_5', D / 'DEV' / 'mard_sujets_persistance.npz'),
                   ('6C', P6C / 'DEV' / 'mard_sujets_persistance.npz'),
                   ('etape_7', E7 / 'donnees_privees' / 'DEV' / 'mard_sujets_persistance.npz')):
        if f.exists():
            ecart = float(np.abs(np.load(f)['persistance|0|0|0'] - mp['MARD']).max())
            jr['controle_croise'][f'persistance_{nom}'] = dict(ecart_max=ecart, accord=bool(ecart == 0.0))
            print(f'  persistance : ecart a {nom} {ecart:.3e}')

    # ---------------------------------------------------------------- controle croise des 24 repris
    for nom, racine in (('6C', P6C / 'DEV'), ('etape_7', E7 / 'donnees_privees' / 'DEV')):
        for b in ('D', 'Pcal'):
            fz = racine / f'mard_sujets_{b}.npz'
            if not fz.exists():
                continue
            Z = np.load(fz)
            e = {s: float(np.abs(Z[f'{b}|{NT}|{W}|{s}'] - store[b][f'{b}|{NT}|{W}|{s}']).max())
                 for s in attendu}
            jr['controle_croise'][f'{b}_{nom}'] = dict(
                graines=sorted(e), ecart_max=max(e.values()), accord=bool(max(e.values()) == 0.0),
                par_graine=e, compare=f'MARD par sujet, sujet par sujet, contre {nom}')
            print(f'  controle croise {b:5s} contre {nom:8s} : {len(e)} reseaux, '
                  f'ecart max {max(e.values()):.3e}')

    for b, z in store.items():
        np.savez_compressed(P / 'DEV' / f'mard_sujets_{b}.npz', **z)
    T = pd.DataFrame(L)
    T.to_csv(S / 'DEV_COMPLET_7B.csv', index=False, encoding='utf-8-sig')
    ecrire(S / 'EVALUATION_DEV_7B.json', dict(quand=maintenant(), sujets=k, origines=int(mt.n.sum()),
                                              regime=[NT, W], graines=attendu, **jr))
    print()
    print(T[T.horizon == '60-90-120'].sort_values('MARD')[
        ['bras', 'graine', 'epoque', 'DEV_selection', 'MARD', 'MAE', 'RMSE']].to_string(index=False))
    print()
    print(T[T.horizon == '60-90-120'].groupby('bras').MARD.agg(['mean', 'std', 'min', 'max']).to_string())
