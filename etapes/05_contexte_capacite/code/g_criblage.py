"""Phase 1 : criblage conjoint du contexte et de la capacite, bras D (sans prior).
python g_criblage.py            toutes les cellules du verrou
python g_criblage.py 288 64     une seule cellule

Graines du verrou (149 et 263 au criblage). Selection d'epoque sur le sous-echantillon fixe de DEV ;
l'evaluation sur DEV complet est faite ensuite par i_evaluer.py, une seule fois par reseau.
Reprise par epoque : relancer le script reprend ou il s'est arrete.
"""
from commun5 import *
from modeles5 import *
import sys, time

PROTO = 'PROTOCOLE_5_PHASE1'


def grille():
    p = verifier(PROTO)
    e = p['entrainement']
    return ([(int(c['nt']), int(c['w']), int(c['lot'])) for c in p['grille']],
            e['graines_criblage'], float(e['taux']))


if __name__ == '__main__':
    cells, graines, lr = grille()
    if len(sys.argv) > 2:
        nt0, w0 = int(sys.argv[1]), int(sys.argv[2])
        cells = [c for c in cells if c[0] == nt0 and c[1] == w0]
        assert cells, 'cellule absente du verrou'
    t0 = time.time()
    J = Jeu('TRAIN', 2016, avec_q=False)
    E = Jeu('DEV', 2016, sel=selection_dev())
    print(f'TRAIN {J.n} origines, DEV selection {E.n}, carte {torch.cuda.memory_allocated() / 2**20:.0f} Mio',
          flush=True)
    for nt, w, lot in cells:
        J.set_nt(nt); E.set_nt(nt)
        for seed in graines:
            rd = M / 'D' / f'{nt}_{w}' / str(seed)
            if (rd / 'fini.json').exists():
                print(f'deja fait : nt={nt} w={w} graine={seed}', flush=True); continue
            a = time.time()
            entrainer(J, E, 'D', nt, w, seed, lr, rd, batch=lot)
            f = lire(rd / 'fini.json')
            print(f"nt={nt:5d} w={w:4d} graine={seed} epoque={f['meilleure_epoque']:2d} "
                  f"DEV={f['DEV_long']:.4f} {time.time() - a:.0f} s", flush=True)
    print('total', round(time.time() - t0), 's')
