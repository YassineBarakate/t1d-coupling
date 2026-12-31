"""Phase 0e : cout d'une epoque pour chaque cellule du balayage, AVANT toute campagne.

Mesure, bras D (le criblage de la phase 1 est sans prior) :
  - temps d'un lot d'entrainement, apres chauffe, puis extrapolation a une epoque ;
  - temps d'evaluation sur DEV, qui a lieu a CHAQUE epoque et peut dominer ;
  - pointe de memoire de la carte.
Si la carte refuse, le lot est divise par deux avant toute reduction de largeur, comme le mandat l'exige.
"""
from commun5 import *
import torch, time
from modeles5 import *

N_CHAUFFE, N_MESURE = 3, 12
EVAL_ECHANT = 60000           # origines chronometrees, puis extrapolation a tout le jeu d'evaluation
PLAFOND_MIO = FRACTION * 8188 * .97      # au-dela, on considere la cellule saturee et on divise le lot


def mesure(J, E, nt, w, batch):
    """(s/lot, s/epoque entrainement, s/evaluation DEV, Mio) ou None si la carte refuse."""
    J.set_nt(nt); E.set_nt(nt)
    torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
    try:
        net = creer('D', nt, w, 149, J.c.shape[1])
        opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-4)
        o = torch.as_tensor(np.random.default_rng(0).permutation(J.n)[:batch * (N_CHAUFFE + N_MESURE)], device=DEV)
        net.train()
        for b in range(N_CHAUFFE + N_MESURE):
            if b == N_CHAUFFE:
                torch.cuda.synchronize(); t0 = time.perf_counter()
            i = o[b * batch:(b + 1) * batch]
            opt.zero_grad(set_to_none=True)
            ob, _ = perte(J, net, i, 0.)
            ob.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 5.)
            opt.step()
        torch.cuda.synchronize(); par_lot = (time.perf_counter() - t0) / N_MESURE
        ne = min(EVAL_ECHANT, E.n)
        net.eval(); torch.cuda.synchronize(); t1 = time.perf_counter()
        with torch.no_grad():
            for a in range(0, ne, 4096):
                i = torch.arange(a, min(a + 4096, ne), device=DEV)
                net(E.x(i), E.c[i], E.base('D', i), E.g0[i])
        torch.cuda.synchronize(); t_eval = (time.perf_counter() - t1) * E.n / ne
        mio = torch.cuda.max_memory_allocated() / 2 ** 20
        del net, opt
        if mio > PLAFOND_MIO:
            torch.cuda.empty_cache()
            return None
        return par_lot, par_lot * (J.n / batch), t_eval, mio
    except torch.cuda.OutOfMemoryError:
        torch.cuda.empty_cache()
        return None


if __name__ == '__main__':
    J = Jeu('TRAIN', 2016, avec_q=False)
    E = Jeu('DEV', 2016, sel=selection_dev())
    base = torch.cuda.memory_allocated() / 2 ** 20
    print(f'donnees sur la carte : {base:.0f} Mio ; TRAIN {J.n} origines, DEV {E.n}', flush=True)
    L = []
    for nt in CONTEXTES:
        for w in LARGEURS:
            batch = BATCH; r = None
            while batch >= 64 and r is None:
                r = mesure(J, E, nt, w, batch)
                if r is None:
                    print(f'  carte saturee a nt={nt} w={w} lot={batch}, on divise par deux', flush=True)
                    batch //= 2
            if r is None:
                L.append(dict(nt=nt, w=w, patch=PATCH[nt], jetons=jetons(nt), lot=0, echec=True)); continue
            pl, ep, ev, mio = r
            L.append(dict(nt=nt, w=w, patch=PATCH[nt], jetons=jetons(nt), lot=batch,
                          parametres_D=nb_parametres('D', nt, w), parametres_Pcal=nb_parametres('Pcal', nt, w),
                          s_par_lot=round(pl, 4), s_entrainement=round(ep, 1), s_evaluation=round(ev, 1),
                          s_epoque=round(ep + ev, 1), Mio=round(mio, 0), echec=False))
            print(f"nt={nt:5d} w={w:4d} lot={batch:5d} epoque={ep + ev:7.1f} s "
                  f"(train {ep:6.1f} + eval {ev:5.1f}) {mio:6.0f} Mio", flush=True)
    T = pd.DataFrame(L); T.to_csv(O / 'GRILLE_CAPACITE.csv', index=False, encoding='utf-8-sig')
    ok = T[~T.echec]
    h = lambda q: round(float(q.sum()) * EPOCHS * 2 / 3600, 2)        # 2 graines au criblage
    out = dict(origines_TRAIN=J.n, origines_DEV=E.n, donnees_Mio=round(base, 0), epoques=EPOCHS,
               graines_criblage=2, total_h_grille_complete=h(ok.s_epoque),
               total_h_sans_largeur_128=h(ok[ok.w != 128].s_epoque),
               total_h_sans_128_ni_64=h(ok[ok.w == 24].s_epoque),
               cellule_la_plus_couteuse=ok.loc[ok.s_epoque.idxmax(), ['nt', 'w', 's_epoque']].to_dict(),
               part_evaluation=round(float(ok.s_evaluation.sum() / ok.s_epoque.sum()), 3))
    ecrire(S / 'COUT.json', out)
    print(json.dumps(out, indent=1, ensure_ascii=False))
