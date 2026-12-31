"""Entrainement des 12 reseaux de 3C, un seul a la fois sur GPU, avec reprise.
Aucun reglage : le taux vient de 3B. Verifie le verrou et les SHA du code avant de commencer."""
from modeles3c import *
import time

if __name__ == '__main__':
    L = verifier('PROTOCOLE_3C_LOCK')
    for n, h in L['code_sha256'].items():
        assert sha(O / 'code' / n) == h, 'code modifie : ' + n
    lr = L['entrainement']['taux']
    t0 = time.perf_counter()
    for prior, bras in (('calibre', ('D2', 'Pcal', 'Pcal0')), ('M', ('M',))):
        J = Jeu('TRAIN', prior, avec_q=('Pcal' in bras))
        E = Jeu('DEV', prior, False)
        for b in bras:
            for s in SEEDS:
                rd = M / b / str(s)
                if (rd / 'fini.json').exists():
                    print('DEJA', b, s, flush=True)
                    continue
                entrainer(J, E, b, s, lr, rd)
                k = lire(rd / 'fini.json')
                print('FINI', b, s, round(k['DEV_long'], 4), 'epoque', k['meilleure_epoque'],
                      round(k['secondes']), flush=True)
        del J, E
        torch.cuda.empty_cache()
    print('TERMINE', round(time.perf_counter() - t0), 's')
