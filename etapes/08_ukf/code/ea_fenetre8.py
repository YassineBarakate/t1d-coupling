"""Le classement de la grille change-t-il a W = 288 ? python ea_fenetre8.py

Controle demande par le mandant en echange du partage « grille a 144, DEV a 288 » : au couple retenu,
verifier sur 20 000 origines de TRAIN que le classement ne change pas a la fenetre de 288 pas.

On rejoue les CINQ meilleurs points de la grille, a W = 144 puis a W = 288, sur le meme
sous-echantillon de 20 000 origines tire dans celui de la grille, et on compare les deux classements.

Sortie : sorties\\CONTROLE_FENETRE_8.json
"""
from commun8 import *
from serie8 import Cascade, entrees_par_pas
from e_grille8 import sous_echantillon, predire, etat_initial, nom_etage, etages_ecrits
import ukf8 as F
import time

N_CTRL = 20000
N_POINTS = 5

if __name__ == '__main__':
    verifier('REGLAGE_PREVU_8'); verrous_bien_places()
    rq = lire(O / 'REGLAGE_Q_8.json')
    cle = nom_etage(etages_ecrits(rq)[-1])          # toujours le DERNIER etage balaye
    courbe = sorted(rq[cle]['courbe'], key=lambda d: d['MARD_long'])[:N_POINTS]
    pts = [(d['sigma_G'], d['sigma_z'], d['R']) for d in courbe]
    print(f'les {N_POINTS} meilleurs points de la {cle} :')
    for d in courbe:
        print(f"    sigma_G={d['sigma_G']:<6} sigma_z={d['sigma_z']:<6} R={d['R']:<10} "
              f"MARD_long={d['MARD_long']:.6f}")

    pc = F.precalcul()
    ser = np.load(D / 'TRAIN' / 'serie.npy', mmap_mode='r')
    cas = Cascade(ser, np.load(D / 'TRAIN' / 'bornes.npy'))
    ret = np.load(D / 'TRAIN' / 'retenu.npy')
    k = np.array(np.load(D / 'TRAIN' / 'k.npy', mmap_mode='r')[ret]).astype(np.int64)
    pat = np.array(np.load(D / 'TRAIN' / 'pat.npy', mmap_mode='r')[ret]).astype(int)
    yv = np.array(np.load(D / 'TRAIN' / 'y.npy', mmap_mode='r')[ret])
    thp = np.asarray(np.load(C3 / 'donnees_privees' / 'TRAIN_CAL' / 'theta_PCAL.npy'), float)
    ech = sous_echantillon(pat, N_SOUS_ECH, GRAINE_8)
    rng = np.random.default_rng(GRAINE_8 + 1)
    sel = np.sort(rng.choice(ech, N_CTRL, replace=False))
    kk, pp, yy, tt = k[sel], pat[sel], yv[sel], thp[pat[sel]]
    nsuj = int(pat.max()) + 1
    print(f'{N_CTRL} origines chez {len(np.unique(pp))} sujets (graine {GRAINE_8 + 1})')

    res = {}
    for W in (W_GRILLE, W_DEV):
        Y, U, B, C, ok = entrees_par_pas(ser, kk, W)
        x0 = etat_initial(cas, ser, pp, kk, W)
        P0 = np.repeat(np.diag(P0_DIAG)[None], N_CTRL, 0)
        res[W] = []
        for sg, sz, r in pts:
            t0 = time.perf_counter()
            xf, Pf, dg = F.filtrer(x0, P0.copy(), Y, U, B, C, tt, pc, r, F.matrice_Q(sg, sz, SS),
                                   alpha=ALPHA, beta=BETA, kappa=KAPPA)
            pr = predire(xf, U[:, -1], tt)
            e = np.abs(pr - yy) / yy
            s = np.zeros((nsuj, 7)); c = np.zeros(nsuj)
            for h in range(7):
                np.add.at(s[:, h], pp, e[:, h])
            np.add.at(c, pp, 1)
            v = c > 0
            m = s[v] / c[v, None] * 100
            res[W].append(dict(sigma_G=sg, sigma_z=sz, R=r,
                               MARD_long=round(float(m[:, LONG].mean(1).mean()), 6),
                               MARD_5=round(float(m[:, 0].mean()), 6),
                               MARD_30=round(float(m[:, 3].mean()), 6),
                               secondes=round(time.perf_counter() - t0, 1)))
            print(f'  W={W:4d} sigma_G={sg:<6} sigma_z={sz:<6} R={r:<10} '
                  f'MARD_long={res[W][-1]["MARD_long"]:.6f}', flush=True)

    cl = {W: [ (d['sigma_G'], d['sigma_z'], d['R']) for d in
               sorted(res[W], key=lambda q: q['MARD_long']) ] for W in res}
    meme_tete = cl[W_GRILLE][0] == cl[W_DEV][0]
    meme_ordre = cl[W_GRILLE] == cl[W_DEV]
    print(f'\nmeilleur a W={W_GRILLE} : {cl[W_GRILLE][0]}')
    print(f'meilleur a W={W_DEV} : {cl[W_DEV][0]}')
    print(f'meme tete de classement : {meme_tete} | meme ordre complet : {meme_ordre}')

    ecrire(S / 'CONTROLE_FENETRE_8.json', dict(
        quand=maintenant(), origines=N_CTRL, graine=GRAINE_8 + 1, points=N_POINTS,
        regle='le mandant a echange « grille a 144, DEV a 288 » contre ce controle',
        resultats={str(W): res[W] for W in res},
        classement={str(W): [list(t) for t in cl[W]] for W in cl},
        meme_tete_de_classement=bool(meme_tete), meme_ordre_complet=bool(meme_ordre),
        verdict='CLASSEMENT STABLE' if meme_tete else 'LA TETE DU CLASSEMENT CHANGE'))
    print('ecrit :', S / 'CONTROLE_FENETRE_8.json')
