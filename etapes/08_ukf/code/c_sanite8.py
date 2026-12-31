"""Controle de sante du filtre, SUR TRAIN SEULEMENT. python c_sanite8.py

DEV n'est pas touche ici. Le mandat veut la grille de Q declaree avant d'etre lancee, et le controle de
validite du §5 vient apres le reglage ; mesurer la MARD de l'UKF sur DEV maintenant reviendrait a
regarder le jeu de comparaison avant le verrou. Tout ce qui suit est donc sur TRAIN.

(a) CONVERGENCE DE LA TRACE, avec un P0 DIFFUS. Au premier essai P0 etait plus petit que le regime
    permanent, donc la trace MONTAIT vers son plateau au lieu d'en descendre. Avec un P0 diffus elle
    descend, et elle descend vers le MEME plateau : c'est la demonstration que le mandat demande au
    §4(a), et en prime que le plateau ne depend pas de l'initialisation.

(b) SENSIBILITE A LA LONGUEUR DE FENETRE, sur ce qui compte vraiment : l'etat a l'origine, pas la
    covariance. On compare le Gp posterieur obtenu avec W et avec 2W.

(c) MARD DE L'UKF CONTRE Phi SUR TRAIN, a un Q PROVISOIRE, pour montrer que le filtre fait quelque
    chose de sense avant de depenser une grille dessus. Ce n'est PAS le resultat : le couple (sigma_G,
    sigma_z) n'est pas regle, et le chiffre qui comptera sera mesure sur DEV apres le verrou.

Sortie : sorties\\SANITE_8.json
"""
from commun8 import *
import v3_core as core, v5_final as v5
import ukf8 as F
from serie8 import Cascade, entrees_par_pas
import time

N_SANITE = 20000
FENETRES = (12, 24, 48, 96, 144, 288)
SIGMA_G_PROV = .30          # provisoire, en mmol/L par pas de 5 min
SIGMA_Z_PROV = .02          # provisoire, mis a l'echelle par SS
R_PROV = .001129            # sigma_CGM = 0,0336 mmol/L, MAD sur TRAIN (a_controle8)
# P0 diffus : large sur Gp et Gs, large sur la cascade a l'echelle de SS
P0_DIAG = np.r_[25., (2. * SS) ** 2, 25.]


def charge_train(q):
    a = np.load(D / 'TRAIN' / f'{q}.npy', mmap_mode='r')
    return np.array(a[np.load(D / 'TRAIN' / 'retenu.npy')])


def etat_initial(cas, ser, pat, k, W, n):
    """Gp = Gs = la mesure au debut de la fenetre ; cascade exacte par la recursion deterministe."""
    deb = np.asarray(k, np.int64) - (W - 1)
    g = np.asarray(ser[:, 0])[deb].astype(float); ok = np.asarray(ser[:, 1])[deb] > 0
    g = np.where(ok, g, 8.)
    x0 = np.column_stack((g, np.zeros((n, 6)), g))
    for p in np.unique(pat):
        m = pat == p
        x0[m, 1:7] = cas.etats(p, deb[m])
    return x0


def predire(etat, u, th, kin=core.K):
    """La prevision de Phi a partir d'un etat a l'origine : MEME pipeline, etat different."""
    comp = v5.quadrature_components(etat, u, kin)
    q = v5.coefficients(comp, tuple(th[:, j:j + 1] for j in range(3)), th[:, 3:4])
    return v5.prior_and_sensor(etat, q, kin.tauC)[1][:, HK - 1]


def mard_par_sujet(pr, y, pat, k):
    e = np.abs((pr - y).astype(float)); yy = y.astype(float)
    out = np.full((k, 7), np.nan)
    for s in range(k):
        m = pat == s
        if m.any():
            out[s] = 100 * (e[m] / yy[m]).mean(0)
    return out


if __name__ == '__main__':
    verrous_bien_places()
    pc = F.precalcul()
    rng = np.random.default_rng(GRAINE_8)
    ser = np.load(D / 'TRAIN' / 'serie.npy', mmap_mode='r')
    bornes = np.load(D / 'TRAIN' / 'bornes.npy')
    cas = Cascade(ser, bornes)
    k = charge_train('k').astype(np.int64); pat = charge_train('pat').astype(int)
    z = charge_train('z'); u = charge_train('u'); gp0 = charge_train('gp0')
    g0 = charge_train('g0'); yv = charge_train('y')
    thp = np.asarray(np.load(C3 / 'donnees_privees' / 'TRAIN_CAL' / 'theta_PCAL.npy'), float)
    th = thp[pat]
    ech = rng.choice(len(k), N_SANITE, replace=False)
    ke, pe, the = k[ech], pat[ech], th[ech]
    npe = len(np.unique(pe))
    print(f'TRAIN : {N_SANITE} origines tirees (graine {GRAINE_8}) chez {npe} sujets')
    print(f'Q provisoire : sigma_G = {SIGMA_G_PROV}, sigma_z = {SIGMA_Z_PROV} | R = {R_PROV}')

    Qd = F.matrice_Q(SIGMA_G_PROV, SIGMA_Z_PROV, SS)
    print(f'diagonale de Q : ' + ' '.join(f'{n}={v:.4g}' for n, v in zip(NOMS_X, Qd)))
    out = dict(quand=maintenant(), origines=N_SANITE, sujets=npe, graine=GRAINE_8,
               Q_provisoire=dict(sigma_G=SIGMA_G_PROV, sigma_z=SIGMA_Z_PROV), R=R_PROV,
               P0_diagonale=P0_DIAG.tolist(), Q_diagonale=Qd.tolist(), fenetres={})

    XF = {}
    for W in FENETRES:
        Y, U, B, C, ok = entrees_par_pas(ser, ke, W)
        x0 = etat_initial(cas, ser, pe, ke, W, N_SANITE)
        P0 = np.repeat(np.diag(P0_DIAG)[None], N_SANITE, 0)
        t0 = time.perf_counter()
        xf, Pf, dg = F.filtrer(x0, P0, Y, U, B, C, the, pc, R_PROV, Qd)
        dt = time.perf_counter() - t0
        XF[W] = xf
        # --- (c) la prevision, ancree sur le Gs du filtre, et la variante ancree sur g0
        pr = predire(xf, U[:, -1], the)
        xg = xf.copy(); xg[:, 7] = g0[ech]
        prg = predire(xg, U[:, -1], the)
        m_f = mard_par_sujet(pr, yv[ech], pe, pat.max() + 1)
        m_g = mard_par_sujet(prg, yv[ech], pe, pat.max() + 1)
        out['fenetres'][W] = dict(
            minutes=W * 5, secondes=round(dt, 2),
            heures_DEV_complet=round(dt / N_SANITE * 853279 / 3600, 3),
            trace_initiale=dg['trace'][0], trace_finale=dg['trace'][-1],
            trace=[round(v, 6) for v in dg['trace']],
            jitter=dg['jitter'], eigh=dg['eigh'], nonfini=dg['nonfini'],
            majs=dg['maj'], sautees=dg['sautees'],
            MARD_ancre_filtre=[round(float(np.nanmean(m_f[:, j])), 4) for j in range(7)],
            MARD_ancre_g0=[round(float(np.nanmean(m_g[:, j])), 4) for j in range(7)],
            Gp_posterieur_moyen=round(float(xf[:, 0].mean()), 4),
            Gp_posterieur_moins_gp0=round(float(np.abs(xf[:, 0] - gp0[ech]).mean()), 4))
        print(f'  W={W:4d} ({W * 5:5d} min) {dt:6.2f} s | trace {dg["trace"][0]:8.3f} -> '
              f'{dg["trace"][-1]:7.3f} | jitter {dg["jitter"]} eigh {dg["eigh"]} '
              f'nonfini {dg["nonfini"]}', flush=True)
        print(f'            MARD UKF (ancre filtre) : '
              + ' '.join(f'{v:7.4f}' for v in out['fenetres'][W]['MARD_ancre_filtre']), flush=True)

    # --- (b) sensibilite a la fenetre : Gp posterieur avec W contre 2W
    sens = {}
    for W in FENETRES:
        if 2 * W in XF:
            d = np.abs(XF[W][:, 0] - XF[2 * W][:, 0])
            sens[f'{W} contre {2 * W}'] = dict(
                ecart_moyen=round(float(d.mean()), 6), ecart_median=round(float(np.median(d)), 6),
                ecart_p99=round(float(np.percentile(d, 99)), 6), ecart_max=round(float(d.max()), 6))
            print(f'  Gp posterieur, W={W} contre W={2 * W} : moyen '
                  f'{d.mean():.5f}, median {np.median(d):.5f}, p99 {np.percentile(d, 99):.5f}, '
                  f'max {d.max():.5f} mmol/L')
    out['sensibilite_fenetre'] = sens

    # --- Phi sur les memes origines, pour comparaison
    etat_phi = np.column_stack((gp0[ech], z[ech], g0[ech])).astype(float)
    pr_phi = predire(etat_phi, np.asarray(u[ech], float), the)
    m_phi = mard_par_sujet(pr_phi, yv[ech], pe, pat.max() + 1)
    out['MARD_Phi_memes_origines'] = [round(float(np.nanmean(m_phi[:, j])), 4) for j in range(7)]
    print('\n  MARD Phi (memes origines)     : '
          + ' '.join(f'{v:7.4f}' for v in out['MARD_Phi_memes_origines']))
    for W in FENETRES:
        print(f'  MARD UKF W={W:4d}               : '
              + ' '.join(f'{v:7.4f}' for v in out['fenetres'][W]['MARD_ancre_filtre']))

    ecrire(S / 'SANITE_8.json', out)
    print('\necrit :', S / 'SANITE_8.json')
