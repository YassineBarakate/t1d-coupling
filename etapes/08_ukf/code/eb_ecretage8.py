"""Diagnostic de l'ecretage des points sigma. python eb_ecretage8.py

L'ajout 1 du mandant demande de dire QUELS etats sont concernes, et de prevenir si c'est au-dessus de
quelques pour cent. Ce script repond a trois questions :

  (1) quels etats sont ecretes, avant et apres propagation, et dans quelle proportion ;
  (2) comment la part varie avec sigma_z, c'est-a-dire si le haut de grille est la cause ;
  (3) ce que l'ecretage change REELLEMENT : meme filtre avec bornes_min = -inf, donc sans
      contrainte de positivite, et comparaison des etats a l'origine et de la MARD.

(3) est la mesure qui tranche. Un ecretage frequent mais sans effet sur l'etat reconstruit est une
remarque ; un ecretage qui deplace l'etat est un filtre different de celui qu'on decrit.

LE POINT RETENU EST LU, PAS ECRIT EN DUR. Une premiere version de ce script visait (0.15, 0.08,
1.129e-03), le point retenu sur la grille INITIALE ; les etages 2 et 3 ont deplace le point retenu a
(0.15, 0.16, 2.5676e-04). Les chiffres de l'ancien point sont donc recalcules a part, pour que
l'ecart entre les deux diagnostics soit visible et non tu.

Sortie : ECRETAGE_8.json
"""
from commun8 import *
from serie8 import Cascade, entrees_par_pas
from e_grille8 import sous_echantillon, predire, etat_initial
import ukf8 as F
import time

N_DIAG = 3000
GRAINE_DIAG = GRAINE_8 + 2
ANCIEN = (.15, .08, 1.129e-03)       # le point retenu sur la grille INITIALE, garde pour continuite


if __name__ == '__main__':
    verifier('REGLAGE_PREVU_8'); verifier('PROTOCOLE_8')
    reg = lire(O / 'REGLAGE_Q_8.json')['retenu']
    RETENU = (reg['sigma_G'], reg['sigma_z'])
    R_RETENU = reg['R']
    # l'axe sigma_z est balaye AUTOUR du sigma_z retenu, bornes de grille comprises
    POINTS = [(.15, .005, R_RETENU), (.15, .02, R_RETENU), (.15, .08, R_RETENU),
              (.15, .16, R_RETENU), (.15, .32, R_RETENU),
              (.30, RETENU[1], R_RETENU), (1.20, RETENU[1], R_RETENU), ANCIEN]
    print(f'point retenu : sigma_G = {RETENU[0]}, sigma_z = {RETENU[1]}, R = {R_RETENU:.6e}')
    print(f'ancien point (grille initiale) recalcule a part : {ANCIEN}')
    pc = F.precalcul()

    ser = np.load(D / 'TRAIN' / 'serie.npy', mmap_mode='r')
    bornes = np.load(D / 'TRAIN' / 'bornes.npy')
    cas = Cascade(ser, bornes)
    ret = np.load(D / 'TRAIN' / 'retenu.npy')
    k = np.array(np.load(D / 'TRAIN' / 'k.npy', mmap_mode='r')[ret]).astype(np.int64)
    pat = np.array(np.load(D / 'TRAIN' / 'pat.npy', mmap_mode='r')[ret]).astype(int)
    yv = np.array(np.load(D / 'TRAIN' / 'y.npy', mmap_mode='r')[ret])
    thp = np.asarray(np.load(C3 / 'donnees_privees' / 'TRAIN_CAL' / 'theta_PCAL.npy'), float)

    ech = sous_echantillon(pat, N_DIAG, GRAINE_DIAG)
    kk, pp, yy = k[ech], pat[ech], yv[ech]
    tt = thp[pp]
    print(f'{len(ech)} origines chez {len(np.unique(pp))} sujets, graine {GRAINE_DIAG}')

    Y, U, B, C, ok = entrees_par_pas(ser, kk, W_GRILLE)
    x0 = etat_initial(cas, ser, pp, kk, W_GRILLE)
    P0 = np.repeat(np.diag(P0_DIAG)[None], len(kk), 0)
    t0 = time.time()

    # --- (1) et (2) : par etat, et en fonction de sigma_z
    par_point = []
    for sg, sz, Rp in POINTS:
        Qd = F.matrice_Q(sg, sz, SS)
        xf, Pf, dg = F.filtrer(x0, P0.copy(), Y, U, B, C, tt, pc, Rp, Qd,
                               alpha=ALPHA, beta=BETA, kappa=KAPPA)
        vus = dg['sigma_vus']
        av = np.array(dg['ecretes_par_etat_avant'], float)
        ap = np.array(dg['ecretes_par_etat_apres'], float)
        pr = predire(xf, U[:, -1], tt)
        e = np.abs(pr - yy) / yy * 100
        par_point.append(dict(
            sigma_G=sg, sigma_z=sz, R=Rp,
            retenu=bool((sg, sz, Rp) == (RETENU[0], RETENU[1], R_RETENU)),
            ancien_point_retenu=bool((sg, sz, Rp) == ANCIEN),
            part_origines_touchees=round(dg['origines_touchees'] / len(ech), 6),
            part_sigma_ecretes=round((dg['sigma_ecretes_avant'] + dg['sigma_ecretes_apres']) / vus, 8),
            part_par_etat_avant={n: round(float(a) / vus, 8) for n, a in zip(NOMS_X, av)},
            part_par_etat_apres={n: round(float(a) / vus, 8) for n, a in zip(NOMS_X, ap)},
            MARD_long=round(float(e[:, LONG].mean(1).mean()), 6),
            MARD_5=round(float(e[:, 0].mean()), 6)))
        d = par_point[-1]
        pire = max(NOMS_X, key=lambda n: d['part_par_etat_avant'][n] + d['part_par_etat_apres'][n])
        marque = ' <- RETENU' if d['retenu'] else (' <- ancien' if d['ancien_point_retenu'] else '')
        print(f'  sigma_G {sg:5.3f} sigma_z {sz:5.3f} R {Rp:.3e} | sigma ecretes '
              f'{100 * d["part_sigma_ecretes"]:6.2f} % | pire etat {pire} | '
              f'MARD_long {d["MARD_long"]:.4f}{marque}', flush=True)

    # --- (3) la mesure qui tranche : le meme filtre SANS contrainte de positivite.
    # Faite au point retenu ET a l'ancien, pour que l'ecart entre les deux diagnostics soit lisible.
    libre = np.full(F.N_ETATS, -np.inf)

    def contraint_contre_libre(sg, sz, Rp):
        Qd = F.matrice_Q(sg, sz, SS)
        xl, Pl, dl = F.filtrer(x0, P0.copy(), Y, U, B, C, tt, pc, Rp, Qd,
                               alpha=ALPHA, beta=BETA, kappa=KAPPA, bornes_min=libre)
        xe, Pe, de = F.filtrer(x0, P0.copy(), Y, U, B, C, tt, pc, Rp, Qd,
                               alpha=ALPHA, beta=BETA, kappa=KAPPA)
        pl = predire(xl, U[:, -1], tt); pe = predire(xe, U[:, -1], tt)
        el = np.abs(pl - yy) / yy * 100; ee = np.abs(pe - yy) / yy * 100
        ecart = np.abs(xe - xl)
        c = dict(
            point=dict(sigma_G=sg, sigma_z=sz, R=Rp), origines=int(len(ech)),
            ecart_etat_moyen={n: round(float(ecart[:, i].mean()), 9) for i, n in enumerate(NOMS_X)},
            ecart_etat_max={n: round(float(ecart[:, i].max()), 9) for i, n in enumerate(NOMS_X)},
            gp_ecrete_moins_libre_moyen=round(float((xe[:, 0] - xl[:, 0]).mean()), 9),
            gp_ecrete_moins_libre_median=round(float(np.median(xe[:, 0] - xl[:, 0])), 9),
            part_gp_plus_haut_si_ecrete=round(float((xe[:, 0] > xl[:, 0]).mean()), 6),
            MARD_long_ecrete=round(float(ee[:, LONG].mean(1).mean()), 6),
            MARD_long_libre=round(float(el[:, LONG].mean(1).mean()), 6),
            MARD_5_ecrete=round(float(ee[:, 0].mean()), 6),
            MARD_5_libre=round(float(el[:, 0].mean()), 6),
            etats_negatifs_sans_contrainte=int((xl < 0).any(1).sum()),
            part_etats_negatifs_sans_contrainte=round(float((xl < 0).any(1).mean()), 6),
            gp_negatif_sans_contrainte=int((xl[:, 0] < 0).sum()),
            nonfini_libre=int(dl['nonfini']), jitter_libre=int(dl['jitter']),
            eigh_libre=int(dl['eigh']))
        c['contrainte_vaut_points'] = round(c['MARD_long_libre'] - c['MARD_long_ecrete'], 6)
        print(f'  ({sg}, {sz}, {Rp:.3e}) : MARD_long libre {c["MARD_long_libre"]:.6f} contre '
              f'{c["MARD_long_ecrete"]:.6f} contraint -> la contrainte vaut '
              f'{c["contrainte_vaut_points"]:+.6f} point | '
              f'{c["part_etats_negatifs_sans_contrainte"] * 100:.2f} % d etats negatifs | '
              f'Gp deplace de {c["gp_ecrete_moins_libre_moyen"]:+.6f} mmol/L', flush=True)
        return c

    print('\ncontraint contre libre :')
    comparaison = contraint_contre_libre(RETENU[0], RETENU[1], R_RETENU)
    comparaison_ancien = contraint_contre_libre(*ANCIEN)

    ecrire(O / 'ECRETAGE_8.json', dict(
        quand=maintenant(), etape='8', origines=int(len(ech)), graine=GRAINE_DIAG,
        fenetre=W_GRILLE, note=('part_* sont des FRACTIONS de sigma_vus = origines x 17 points '
                                'sigma x 144 pas ; avant et apres propagation sont comptes '
                                'separement sur le meme denominateur'),
        point_retenu=dict(sigma_G=RETENU[0], sigma_z=RETENU[1], R=R_RETENU),
        ancien_point_retenu=dict(zip(('sigma_G', 'sigma_z', 'R'), ANCIEN),
                                 note=('le point retenu sur la grille INITIALE, avant les etages 2 '
                                       'et 3 ; recalcule a part pour que l ecart soit visible')),
        par_point=par_point, sans_contrainte=comparaison,
        sans_contrainte_ancien_point=comparaison_ancien))
    print(f'\necrit : {O / "ECRETAGE_8.json"} | {(time.time() - t0) / 60:.1f} min')
