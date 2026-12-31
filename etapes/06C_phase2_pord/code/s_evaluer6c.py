"""Evaluation des 36 reseaux sur DEV COMPLET, plus la persistance. python s_evaluer6c.py

La selection d'epoque s'est faite sur le sous-echantillon de DEV (1550 origines par sujet) ; ici chaque
reseau retenu est evalue une seule fois sur DEV entier, avec la fonction `metriques` de l'etape 5,
recopiee et verifiee caractere par caractere par stat6c.verifier_identite().

Trois bras, douze graines chacun. Le jeu DEV est construit une fois par SOURCE de prior :
  * theta de 3C   -> sert a Pcal, et a D qui ignore le prior (forward renvoie g0 * a) ;
  * theta de 6B   -> sert a Pord.

Controle croise : les douze reseaux D et Pcal repris de l'etape 5 y avaient deja ete evalues sur DEV
complet. Leurs MARD par sujet sont relus (lecture seule) et compares ici sujet par sujet.

Sorties : sorties\\DEV_COMPLET_6C.csv, donnees_privees\\DEV\\mard_sujets_{bras}.npz,
          sorties\\EVALUATION_DEV_6C.json
"""
from commun6c import *
from modeles6c import *
from stat6c import metriques, verifier_identite
import torch


def reseaux(bras):
    """Les fini.json du regime retenu, tries par graine, hors dossier de controle."""
    out = []
    for rd in sorted((M / bras / f'{NT}_{W}').glob('*/fini.json')):
        f = lire(rd)
        assert (f['nt'], f['w'], f['batch'], f['epochs']) == (NT, W, LOT, 25), f'regime inattendu : {rd}'
        assert len(f['hist']) == 25, f'{rd} : {len(f["hist"])} epoques sur 25'
        assert sha(rd.parent / 'meilleur.pt') == f['sha_meilleur'], f'empreinte changee : {rd}'
        out.append((f['seed'], rd.parent, f))
    return out


if __name__ == '__main__':
    p = verifier('PROTOCOLE_6C'); ident = verifier_identite(verbeux=True)
    gr = lire(O / 'GRAINES_6C.json')
    assert sha(O / 'GRAINES_6C.json') == p['graines_sha256'], 'les graines ont change'
    attendu = {b: sorted(int(s) for s in gr['emploi'][b]['graines']) for b in BRAS}

    inv = {b: reseaux(b) for b in BRAS}
    for b in BRAS:
        assert sorted(s for s, _, _ in inv[b]) == attendu[b], f'{b} : graines inattendues'
        print(f'{b:5s} {len(inv[b])} reseaux, graines {sorted(s for s, _, _ in inv[b])}')

    (P / 'DEV').mkdir(parents=True, exist_ok=True)
    mt = pd.read_pickle(D / 'DEV' / 'patients.pkl'); k = len(mt)
    L = []; store = {b: {} for b in BRAS}; jr = dict(identite_fonctions=ident, reseaux={}, controle_croise={})

    jeu = None; src_en_cours = None
    for bras in BRAS:
        src = 'Pord' if bras == 'Pord' else 'Pcal'
        if src != src_en_cours:
            del jeu; jeu = None
            torch.cuda.empty_cache()
            jeu = Jeu('DEV', NT, avec_q=False, bras=src)
            src_en_cours = src
            y = jeu.y.cpu().numpy(); pat = jeu.pat
            pr_min = float(jeu.prior.min()); pr_plancher = float((jeu.prior <= .1 + 1e-6).float().mean())
            print(f'  jeu DEV source {src} : {jeu.n} origines, prior [{pr_min:.4f} ; '
                  f'{float(jeu.prior.max()):.4f}], part au plancher 0,1 = {100 * pr_plancher:.3f} %')
            jr['reseaux'][f'prior_{src}'] = dict(origines=int(jeu.n), prior_min=round(pr_min, 7),
                                                 prior_max=round(float(jeu.prior.max()), 7),
                                                 part_au_plancher_pct=round(100 * pr_plancher, 5))
        for seed, rd, f in inv[bras]:
            net = creer(bras, NT, W, seed, jeu.c.shape[1])
            net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=DEV, weights_only=True))
            m = metriques(prevoir(jeu, net).cpu().numpy(), y, pat, k)
            store[bras][f'{bras}|{NT}|{W}|{seed}'] = m['MARD']
            for j, h in [*enumerate(H), ('long', '60-90-120')]:
                L.append(dict(bras=bras, nt=NT, w=W, graine=seed, horizon=str(h), sujets=k,
                              origines=int(mt.n.sum()), epoque=f['meilleure_epoque'],
                              DEV_selection=round(f['DEV_long'], 4),
                              **{c: round(float(np.nanmean(v[:, LONG] if j == 'long' else v[:, j])), 9)
                                 for c, v in m.items()}))
            print(f'  {bras:5s} graine {seed:4d} epoque {f["meilleure_epoque"]:2d} '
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
    ref = np.load(D / 'DEV' / 'mard_sujets_persistance.npz')['persistance|0|0|0']
    ecart = float(np.abs(ref - mp['MARD']).max())
    jr['controle_croise']['persistance'] = dict(ecart_max=ecart, accord=bool(ecart < 1e-9))
    print(f'  persistance : MARD 60-90-120 {L[-1]["MARD"]:.4f} | ecart a l etape 5 {ecart:.3e}')

    # ---------------------------------------------------------------- controle croise des 12 repris
    for b in ('D', 'Pcal'):
        Z = np.load(D / 'DEV' / f'mard_sujets_{b}.npz')
        d = {}
        for key in Z.files:
            bb, nt, w, s = key.split('|')
            if (int(nt), int(w)) == (NT, W):
                d[int(s)] = Z[key]
        e = {s: float(np.abs(d[s] - store[b][f'{b}|{NT}|{W}|{s}']).max()) for s in sorted(d)}
        jr['controle_croise'][b] = dict(graines=sorted(e), ecart_max=max(e.values()) if e else None,
                                        accord=bool(e and max(e.values()) < 1e-12), par_graine=e)
        print(f'  controle croise {b} : {len(e)} reseaux de l etape 5, ecart max '
              f'{max(e.values()) if e else float("nan"):.3e}')

    for b, z in store.items():
        np.savez_compressed(P / 'DEV' / f'mard_sujets_{b}.npz', **z)
    T = pd.DataFrame(L)
    T.to_csv(S / 'DEV_COMPLET_6C.csv', index=False, encoding='utf-8-sig')
    ecrire(S / 'EVALUATION_DEV_6C.json', dict(quand=maintenant(), sujets=k, origines=int(mt.n.sum()),
                                              regime=[NT, W], **jr))
    print()
    print(T[T.horizon == '60-90-120'].sort_values('MARD')[
        ['bras', 'graine', 'epoque', 'DEV_selection', 'MARD', 'MAE', 'RMSE']].to_string(index=False))
