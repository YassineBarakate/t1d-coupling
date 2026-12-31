"""Phase 2 : les 24 entrainements neufs. python g_phase2.py

Un jeu par bras, comme a l'etape 5 : la serie complete et le prior tiennent sur la carte, mais pas
deux priors a la fois. D est entraine sur un jeu sans q, comme a l'etape 5, pour que la reprise soit
identique ; Pcal et Pord sur un jeu avec q, que leur terme physique utilise. Chaque bras lit SON
prior : 3C pour Pcal, 6B r = 100 pour Pord.

Reprise par epoque : relancer le script reprend ou il s'est arrete. Un reseau dont fini.json existe
n'est jamais reentraine, ce qui couvre les douze reseaux repris de l'etape 5.
"""
from commun6c import *
from modeles6c import *
import time

if __name__ == '__main__':
    p = verifier('PROTOCOLE_6C')
    gr = lire(O / 'GRAINES_6C.json')
    assert sha(O / 'GRAINES_6C.json') == p['graines_sha256'], 'les graines ont change'
    lr = taux()
    print('verrou verifie | regime', NT, W, LOT, '| taux', lr, flush=True)

    t0 = time.time(); faits = 0
    for bras in BRAS:
        graines = [int(s) for s in gr['emploi'][bras]['graines']]
        reste = [s for s in graines if not (M / bras / f'{NT}_{W}' / str(s) / 'fini.json').exists()]
        print(f'--- bras {bras} : {len(reste)} a entrainer sur {len(graines)} '
              f'({len(graines) - len(reste)} deja presents)', flush=True)
        if not reste:
            continue
        q = (bras != 'D')
        J = Jeu('TRAIN', NT, avec_q=q, bras=bras)
        E = Jeu('DEV', NT, avec_q=q, sel=selection_dev(), bras=bras)
        print(f'    TRAIN {J.n} origines, DEV selection {E.n}, carte '
              f'{torch.cuda.memory_allocated() / 2**20:.0f} Mio, prior '
              f'[{float(J.prior.min()):.4f} ; {float(J.prior.max()):.4f}]', flush=True)
        for seed in reste:
            rd = M / bras / f'{NT}_{W}' / str(seed)
            a = time.time()
            entrainer(J, E, bras, NT, W, seed, lr, rd, batch=LOT)
            f = lire(rd / 'fini.json')
            faits += 1
            print(f"    {bras:5s} graine={seed:4d} epoque={f['meilleure_epoque']:2d} "
                  f"DEV_long={f['DEV_long']:.4f} {time.time() - a:.0f} s "
                  f"| {faits} faits, {(time.time() - t0) / 3600:.2f} h ecoulees", flush=True)
        del J, E
        torch.cuda.empty_cache()
    print('total', round(time.time() - t0), 's,', faits, 'entrainements neufs', flush=True)
