"""Phase 2 : le prior aide-t-il ? Bras D et Pcal, aux deux regimes, six graines. python l_phase2.py

Regimes : la configuration de 3C (60 min, largeur 24) et la cellule retenue en phase 1, toutes deux
lues dans le verrou PROTOCOLE_5_PHASE2. Les reseaux D deja entraines en phase 1 sont reutilises tels
quels : le script ne reentraine que ce qui manque (presence de fini.json).
D est entraine sur un jeu sans q, comme en phase 1, pour que la reprise soit identique ;
Pcal sur un jeu avec q, que son terme physique utilise.
Reprise par epoque : relancer le script reprend ou il s est arrete.
"""
from commun5 import *
from modeles5 import *
import time

PROTO = 'PROTOCOLE_5_PHASE2'

if __name__ == '__main__':
    p = verifier(PROTO)
    regimes = [(int(r['nt']), int(r['w']), int(r['lot'])) for r in p['regimes']]
    graines = [int(s) for s in p['entrainement']['graines']]
    lr = float(p['entrainement']['taux'])
    print('regimes', regimes, '| graines', graines, flush=True)
    t0 = time.time()
    for bras in ('D', 'Pcal'):
        reste = [(nt, w, lot, s) for nt, w, lot in regimes for s in graines
                 if not (M / bras / f'{nt}_{w}' / str(s) / 'fini.json').exists()]
        print(f'--- bras {bras} : {len(reste)} reseaux a entrainer sur {len(regimes) * len(graines)}',
              flush=True)
        if not reste:
            continue
        q = (bras != 'D')
        J = Jeu('TRAIN', 2016, avec_q=q)
        E = Jeu('DEV', 2016, avec_q=q, sel=selection_dev())
        print(f'TRAIN {J.n} origines, DEV selection {E.n}, carte '
              f'{torch.cuda.memory_allocated() / 2**20:.0f} Mio', flush=True)
        for nt, w, lot, seed in reste:
            J.set_nt(nt); E.set_nt(nt)
            rd = M / bras / f'{nt}_{w}' / str(seed)
            a = time.time()
            entrainer(J, E, bras, nt, w, seed, lr, rd, batch=lot)
            f = lire(rd / 'fini.json')
            print(f"{bras:5s} nt={nt:5d} w={w:4d} graine={seed} epoque={f['meilleure_epoque']:2d} "
                  f"DEV={f['DEV_long']:.4f} {time.time() - a:.0f} s", flush=True)
        del J, E
        torch.cuda.empty_cache()
    print('total', round(time.time() - t0), 's')
