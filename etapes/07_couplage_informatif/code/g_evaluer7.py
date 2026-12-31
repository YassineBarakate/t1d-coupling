"""Evaluation des 36 reseaux de l'etape 7 sur DEV COMPLET, plus la persistance. python g_evaluer7.py

Trois bras, douze graines chacun. Les 24 reseaux de D et Pcal sont ceux de 6C, repris TELS QUELS
(leurs empreintes sont verifiees contre VERROU_6C.json) ; les 12 de Pin ont ete entraines ici.

Le jeu DEV est construit deux fois, non pas par source de prior — les trois bras emploient le meme
theta de 3C — mais par LARGEUR DE CONTEXTE :
  * bras='Pcal' -> 23 colonnes, sert a Pcal et a D qui ignore le prior (forward renvoie g0 * a) ;
  * bras='Pin'  -> 48 colonnes, les 23 memes plus les 25 de couplage informatif.
Les deux constructions partagent y, pat, g0 et prior au bit pres : c'est verifie ici.

Controle croise : 6C a deja evalue D et Pcal sur DEV complet. Leurs MARD par sujet sont relus en
lecture seule et compares SUJET PAR SUJET. Tout ecart non nul invalide la comparaison avec 6C.

Sorties : sorties\\DEV_COMPLET_7.csv, donnees_privees\\DEV\\mard_sujets_{bras}.npz,
          sorties\\EVALUATION_DEV_7.json
"""
from commun7 import *
from modeles7 import *
from stat6c import metriques, verifier_identite
import torch

RACINE = {'D': M6C, 'Pcal': M6C, 'Pin': M}          # ou vivent les reseaux de chaque bras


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
    p = verifier('PROTOCOLE_7'); ident = verifier_identite(verbeux=True)
    gr = lire(V / 'GRAINES_7.json')
    assert sha(V / 'GRAINES_7.json') == p['graines_sha256'], 'les graines ont change'
    attendu = sorted(GRAINES)

    # --- les 24 reseaux repris de 6C doivent etre intacts a leurs empreintes de 6C
    v6c = verifier('VERROU_6C', racine=O6C / 'verrous')
    intacts = 0
    for b in ('D', 'Pcal'):
        for s in attendu:
            cle = f'{b}|{NT}|{W}|{s}'
            att = v6c['reseaux']['sha256'][cle]
            assert sha(M6C / b / f'{NT}_{W}' / str(s) / 'meilleur.pt') == att, f'{cle} modifie'
            intacts += 1
    print(f'  {intacts} reseaux de 6C verifies intacts a leurs empreintes de VERROU_6C')

    inv = {b: reseaux(b) for b in BRAS}
    for b in BRAS:
        assert sorted(s for s, _, _ in inv[b]) == attendu, f'{b} : graines inattendues'
        print(f'{b:5s} {len(inv[b])} reseaux, racine {RACINE[b].name}')

    (P / 'DEV').mkdir(parents=True, exist_ok=True)
    mt = pd.read_pickle(D / 'DEV' / 'patients.pkl'); k = len(mt)
    L = []; store = {b: {} for b in BRAS}
    jr = dict(identite_fonctions=ident, reseaux={}, controle_croise={},
              reseaux_6C_intacts=intacts)

    jeu = None; ctx_en_cours = None; ancre = None
    for bras in BRAS:
        src = 'Pin' if bras == 'Pin' else 'Pcal'           # largeur de contexte, pas source de prior
        if src != ctx_en_cours:
            del jeu; jeu = None
            torch.cuda.empty_cache()
            jeu = Jeu('DEV', NT, avec_q=False, bras=src)
            ctx_en_cours = src
            y = jeu.y.cpu().numpy(); pat = jeu.pat
            nc = int(jeu.c.shape[1])
            pr_min = float(jeu.prior.min()); pr_plancher = float((jeu.prior <= .1 + 1e-6).float().mean())
            print(f'  jeu DEV contexte {src} : {jeu.n} origines, {nc} colonnes, prior '
                  f'[{pr_min:.4f} ; {float(jeu.prior.max()):.4f}], part au plancher 0,1 = '
                  f'{100 * pr_plancher:.3f} %')
            jr['reseaux'][f'contexte_{src}'] = dict(
                origines=int(jeu.n), colonnes=nc, prior_min=round(pr_min, 7),
                prior_max=round(float(jeu.prior.max()), 7),
                part_au_plancher_pct=round(100 * pr_plancher, 5))
            # --- les deux constructions doivent coincider sur tout ce qui n est pas le contexte
            cour = dict(y=y, g0=jeu.g0.cpu().numpy(), pat=pat.copy(),
                        prior=jeu.prior.cpu().numpy())
            if ancre is None:
                ancre = cour
            else:
                e = {q: float(np.abs(ancre[q].astype(float) - cour[q].astype(float)).max())
                     for q in cour}
                jr['reseaux']['coincidence_des_deux_jeux'] = dict(
                    ecarts=e, accord=bool(max(e.values()) == 0.0),
                    colonnes_Pcal=jr['reseaux']['contexte_Pcal']['colonnes'],
                    colonnes_Pin=nc, colonnes_ajoutees=nc - jr['reseaux']['contexte_Pcal']['colonnes'])
                print(f'    coincidence des deux jeux : ecart max '
                      f'{max(e.values()):.3e} sur y, g0, pat et prior')
                assert nc - jr['reseaux']['contexte_Pcal']['colonnes'] == N_PIN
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
    for nom, f in (('etape_5', D / 'DEV' / 'mard_sujets_persistance.npz'),
                   ('6C', P6C / 'DEV' / 'mard_sujets_persistance.npz')):
        if f.exists():
            ref = np.load(f)['persistance|0|0|0']
            ecart = float(np.abs(ref - mp['MARD']).max())
            jr['controle_croise'][f'persistance_{nom}'] = dict(ecart_max=ecart, accord=bool(ecart == 0.0))
            print(f'  persistance : ecart a {nom} {ecart:.3e}')

    # ---------------------------------------------------------------- controle croise des 24 repris
    for b in ('D', 'Pcal'):
        Z = np.load(P6C / 'DEV' / f'mard_sujets_{b}.npz')
        e = {}
        for s in attendu:
            cle = f'{b}|{NT}|{W}|{s}'
            e[s] = float(np.abs(Z[cle] - store[b][cle]).max())
        jr['controle_croise'][b] = dict(graines=sorted(e), ecart_max=max(e.values()),
                                        accord=bool(max(e.values()) == 0.0), par_graine=e,
                                        compare='MARD par sujet, sujet par sujet, contre 6C')
        print(f'  controle croise {b} : {len(e)} reseaux de 6C, ecart max {max(e.values()):.3e}')

    for b, z in store.items():
        np.savez_compressed(P / 'DEV' / f'mard_sujets_{b}.npz', **z)
    T = pd.DataFrame(L)
    T.to_csv(S / 'DEV_COMPLET_7.csv', index=False, encoding='utf-8-sig')
    ecrire(S / 'EVALUATION_DEV_7.json', dict(quand=maintenant(), sujets=k, origines=int(mt.n.sum()),
                                             regime=[NT, W], graines=attendu, **jr))
    print()
    print(T[T.horizon == '60-90-120'].sort_values('MARD')[
        ['bras', 'graine', 'epoque', 'DEV_selection', 'MARD', 'MAE', 'RMSE']].to_string(index=False))
