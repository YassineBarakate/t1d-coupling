"""Sauvegarde les PREVISIONS BRUTES de chaque reseau sur DEV complet. python z_predictions.py [D|Pcal]

Sert de base au recalcul independant (z_recalcul.py) : aucune metrique n est calculee ici, seulement
les previsions (n_origines, 7) en float32, plus une fois pour toutes les cibles et l index de sujet.
Ecrit donnees_privees\\previsions\\<bras>_<nt>_<w>_<graine>.npy ; ces fichiers restent dans le dossier
prive et ne font partie d aucun livrable (ils contiennent des valeurs de glucose).
"""
from commun5 import *
from modeles5 import *
import sys

if __name__ == '__main__':
    bras = sys.argv[1] if len(sys.argv) > 1 else 'D'
    rep = D / 'previsions'; rep.mkdir(exist_ok=True)
    E = Jeu('DEV', 2016, avec_q=(bras != 'D'))
    np.save(rep / 'cibles.npy', E.y.cpu().numpy().astype(np.float32))
    np.save(rep / 'sujets.npy', E.pat.astype(np.int32))
    for rd in sorted((M / bras).glob('*/*/fini.json')):
        f = lire(rd); nt, w, seed = f['nt'], f['w'], f['seed']
        out = rep / f'{bras}_{nt}_{w}_{seed}.npy'
        if out.exists():
            print('deja fait :', out.name, flush=True); continue
        E.set_nt(nt)
        net = creer(bras, nt, w, seed, E.c.shape[1])
        net.load_state_dict(torch.load(rd.parent / 'meilleur.pt', map_location=DEV, weights_only=True))
        assert sha(rd.parent / 'meilleur.pt') == f['sha_meilleur'], f'empreinte changee : {rd}'
        pr = prevoir(E, net).cpu().numpy().astype(np.float32)
        np.save(out, pr)
        print(out.name, pr.shape, flush=True)
        del net
    print('previsions ecrites dans', rep)
