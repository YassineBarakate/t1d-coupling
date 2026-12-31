"""Le filtre : UKF a huit etats, dynamique IDENTIQUE a celle du prior Phi. Module, pas de script.

POURQUOI LA DYNAMIQUE EST ANALYTIQUE, ET POURQUOI C'EST LA COUPE PROPRE

Phi ne resout pas l'EDO par un integrateur generique. Il fait, pour chacun des 24 pas de 5 minutes
(`v5.prior_and_sensor`) :

    rate_j = q[j,0] + q[j,1]        src_j = q[j,2]
    Gp_{j+1} = exp(-rate_j) Gp_j - expm1(-rate_j) src_j / rate_j

ou q vient de `v5.coefficients` applique a `v5.quadrature_components`, c'est-a-dire a une quadrature de
Gauss-Legendre a 5 points de X et de Q2 sur l'intervalle, la cascade etant propagee exactement par
l'exponentielle de matrice. Les repas et bolus futurs y sont NULS.

Ce module refait ce calcul pour UN SEUL pas, et rien d'autre. Comme la quadrature est lineaire en
l'etat de cascade z et en le basal u, les six coefficients se reduisent a trois produits scalaires :

    left  = z @ A_L + u b_L        right = z @ A_R + u b_R        meal = z @ A_M + u b_M
    rate  = 5 sg + ki (left + right)              src = 5 sg Gref + km meal

Les vecteurs A_* et les scalaires b_* sont precalcules une fois par `precalcul()` a partir des MEMES
appels a `v5.operators` que `quadrature_components`. Un pas du filtre est donc la restriction exacte
d'un pas de Phi, et non une approximation. `verifier_un_pas()` le prouve en recomposant les 24 pas de
Phi par 24 appels au pas du filtre et en comparant a `v5.prior_and_sensor` a la precision machine.

Le capteur est celui de `v5.sensor_matrix`, lu comme une recurrence a un pas :
    Gs_{j+1} = rho Gs_j + (1 - rho - c) Gp_j + c Gp_{j+1},   rho = exp(-5/tauC),
    c = 1 - tauC (1 - exp(-5/tauC)) / 5.
C'est l'operateur deja employe, relu, non reinvente.

FORME NUMERIQUE : Joseph, avec symetrisation et plancher spectral sur P. Jamais P = P - K S K'.
POSITIVITE : les sept concentrations et Gp sont ecretees a >= 0 sur les points sigma apres propagation.
"""
import numpy as np
import v3_core as core
import v5_final as v5

NU = core.NU
AG = .85
N_ETATS = 8
N_SIGMA = 2 * N_ETATS + 1
IZ = slice(1, 7)          # les six etats de cascade dans x = (Gp, z, Gs)
PLANCHER_RATE = 1e-12     # rate > 0 par construction (sg > 0) ; garde de division, comptee


def precalcul(kin=core.K, pas=5.):
    """A_L, b_L, A_R, b_R, A_M, b_M, Phi5, Gam5, rho, c — tout ce qu'un pas demande.

    Repris trait pour trait de `v5.quadrature_components` : memes noeuds, memes poids, memes appels a
    `v5.operators(kin, point)`, meme mise a l'echelle (noeuds + 1) * 2.5 et poids * 2.5.
    """
    noeuds, poids = np.polynomial.legendre.leggauss(5)
    AL = np.zeros(6); AR = np.zeros(6); AM = np.zeros(6)
    bL = bR = bM = 0.
    for point, poids_ in zip((noeuds + 1) * pas / 2, poids * pas / 2):
        m, b = v5.physical.operators(kin, point)
        AL += poids_ * (1 - point / pas) * m[3]; bL += poids_ * (1 - point / pas) * b[3]
        AR += poids_ * (point / pas) * m[3];     bR += poids_ * (point / pas) * b[3]
        AM += poids_ * m[5] / kin.tauG;          bM += poids_ * b[5] / kin.tauG
    Phi5, Gam5 = v5.physical.operators(kin, pas)
    rho = float(np.exp(-pas / kin.tauC))
    c = float(1 - kin.tauC * (-np.expm1(-pas / kin.tauC)) / pas)
    return dict(AL=AL, bL=bL, AR=AR, bR=bR, AM=AM, bM=bM, Phi5=Phi5, Gam5=Gam5,
                rho=rho, c=c, pas=pas, tauC=kin.tauC)


def pas_phi(x, u, th, pc, bolus=None, repas=None):
    """UN pas de 5 minutes de la dynamique de Phi, vectorise.

    x : (..., 8) = (Gp, z0..z5, Gs). u : (...) basal deja divise par 5, convention de `c_series`.
    th : (..., 4) = (kappa_I, kappa_M, Gref, SG). bolus, repas : (...) declares A CE PAS, ou None.

    L'ordre des operations est celui de `cascade5` : injection d'abord, propagation ensuite.
    """
    x = np.asarray(x, float)
    z = x[..., IZ].copy()
    if bolus is not None:
        z[..., 0] = z[..., 0] + bolus
    if repas is not None:
        z[..., 4] = z[..., 4] + NU * repas
    ki, km, ref, sg = (th[..., j] for j in range(4))
    left = z @ pc['AL'] + u * pc['bL']
    right = z @ pc['AR'] + u * pc['bR']
    repas_m = z @ pc['AM'] + u * pc['bM']
    rate = 5. * sg + ki * (left + right)
    src = 5. * sg * ref + km * repas_m
    petit = np.abs(rate) < PLANCHER_RATE
    rate_s = np.where(petit, PLANCHER_RATE, rate)
    gp = x[..., 0]
    gp2 = np.exp(-rate_s) * gp - np.expm1(-rate_s) * src / rate_s
    z2 = z @ pc['Phi5'].T + u[..., None] * pc['Gam5']
    gs2 = pc['rho'] * x[..., 7] + (1 - pc['rho'] - pc['c']) * gp + pc['c'] * gp2
    out = np.empty_like(x)
    out[..., 0] = gp2; out[..., IZ] = z2; out[..., 7] = gs2
    return out, int(petit.sum())


def trajectoire_phi(x0, u, th, pc, n=24):
    """Les n+1 Gp et les n Gs, par n appels a `pas_phi`. Sert a prouver l'identite avec Phi."""
    x = np.asarray(x0, float).copy()
    GP = [x[..., 0].copy()]; GS = []
    for _ in range(n):
        x, _ = pas_phi(x, u, th, pc)
        GP.append(x[..., 0].copy()); GS.append(x[..., 7].copy())
    return np.stack(GP, -1), np.stack(GS, -1)


def verifier_un_pas(etat, u, th, pc, kin=core.K):
    """Recompose Phi par 24 pas du filtre et compare a `v5.prior_and_sensor`. Renvoie les ecarts max.

    etat : (n, 8) au format de `v5.initial_states` — (gp0, z, g0).
    """
    etat = np.asarray(etat, float); u = np.asarray(u, float)
    comp = v5.quadrature_components(etat, u, kin)
    q = v5.coefficients(comp, tuple(th[:, j:j + 1] for j in range(3)), th[:, 3:4])
    prior, gs = v5.prior_and_sensor(etat, q, kin.tauC)
    GP, GS = trajectoire_phi(etat, u, th, pc, 24)
    return dict(ecart_Gp=float(np.abs(GP - prior).max()),
                ecart_Gp_relatif=float((np.abs(GP - prior) / np.maximum(np.abs(prior), 1e-12)).max()),
                ecart_Gs=float(np.abs(GS - gs).max()),
                Gp_max=float(np.abs(prior).max()), Gs_max=float(np.abs(gs).max()))


# ---------------------------------------------------------------------------------------------
# L'UKF proprement dit
# ---------------------------------------------------------------------------------------------
def poids_sigma(n=N_ETATS, alpha=1., beta=2., kappa=0.):
    """Ponderation de Julier-Uhlmann.

    alpha = 1, beta = 2, kappa = 0 : alors lambda = 0, donc n + lambda = n, wm[0] = 0 et TOUS les
    poids de covariance sont POSITIFS. P est alors une somme de termes semi-definis positifs plus Q,
    donc semi-definie positive par construction — la propriete qu'il faut sur 853 279 origines qu'on
    ne surveillera pas une par une.

    Le choix alpha = 1e-3, celui de la litterature « scaled UKF », donne wm[0] = -1e6 et rend la
    reconstruction de P indefinie : essaye le 2026-12-28, il fait echouer la factorisation de Cholesky
    des le premier lot, meme avec plancher spectral. C'est consigne, pas tu.

    Les trois constantes sont declarees au verrou, pas ajustees.
    """
    lam = alpha ** 2 * (n + kappa) - n
    wm = np.full(2 * n + 1, 1. / (2 * (n + lam))); wc = wm.copy()
    wm[0] = lam / (n + lam); wc[0] = wm[0] + (1 - alpha ** 2 + beta)
    return wm, wc, n + lam


def cholesky_sure(P, plancher=1e-12, essais=6):
    """Cholesky avec symetrisation et jitter croissant. Renvoie (L, n_jitter, n_echecs) par lot."""
    P = .5 * (P + np.swapaxes(P, -1, -2))
    d = np.arange(P.shape[-1])
    jit = 0; ech = 0
    for t in range(essais):
        try:
            return np.linalg.cholesky(P), jit, ech
        except np.linalg.LinAlgError:
            pass
        # echec sur au moins un element du lot : on traite element par element
        L = np.empty_like(P); jit = 0; ech = 0
        for i in range(P.shape[0]):
            Q = P[i]
            for e in range(essais):
                try:
                    L[i] = np.linalg.cholesky(Q); break
                except np.linalg.LinAlgError:
                    Q = Q + (plancher * 10. ** e) * np.eye(P.shape[-1]); jit += 1
            else:
                # plancher spectral RELATIF a la trace : un plancher absolu de 1e-12 ne sauve pas une
                # matrice dont la plus grande valeur propre vaut 1e4.
                w, Vv = np.linalg.eigh(.5 * (P[i] + P[i].T))
                sol = max(plancher, float(np.max(np.abs(w))) * 1e-10)
                L[i] = np.linalg.cholesky((Vv * np.maximum(w, sol)) @ Vv.T
                                          + sol * np.eye(P.shape[-1])); ech += 1
        return L, jit, ech
    raise AssertionError('inatteignable')


def matrice_Q(sigma_G, sigma_z, ss, pas=5.):
    """Q diagonale, DEUX scalaires seulement (§3 du mandat).

    sigma_G : ecart-type du bruit de processus sur Gp et Gs, en mmol/L par pas de 5 min.
    sigma_z : ecart-type sur les six etats de cascade, MIS A L'ECHELLE par SS = [1,1,1,.10,50,50].
    """
    d = np.empty(N_ETATS)
    d[0] = sigma_G ** 2
    d[IZ] = (sigma_z * ss) ** 2
    d[7] = sigma_G ** 2
    return d


def filtrer(x0, P0, Y, U, B, C, th, pc, R, Qd, bornes_min=None, alpha=1., beta=2., kappa=0.):
    """UKF sur une fenetre, en lot. Renvoie l'etat et la covariance a l'ORIGINE, plus un diagnostic.

    x0 : (n, 8) etat initial au debut de la fenetre. P0 : (n, 8, 8).
    Y  : (n, W) observations CGM, NaN la ou invalide.  U : (n, W) basal / 5.
    B, C : (n, W) bolus et glucides DECLARES a chaque pas, jamais au-dela de l'origine.
    th : (n, 4). R : variance de mesure. Qd : (8,) diagonale de Q.

    Le pas t propage de t-1 a t puis corrige par Y[:, t]. Y[:, -1] est la mesure A l'origine : elle
    est utilisee, exactement comme Phi utilise g0.
    """
    n, W = Y.shape
    wm, wc, lam_n = poids_sigma(N_ETATS, alpha, beta, kappa)
    if bornes_min is None:
        bornes_min = np.zeros(N_ETATS)
    x = np.asarray(x0, float).copy(); P = np.asarray(P0, float).copy()
    diag = dict(jitter=0, eigh=0, rate_plancher=0, maj=0, sautees=0, trace=[],
                nonfini=0, ecart_max_innovation=0.,
                # --- ecretage des points sigma (§ajout 1 du mandant). L'ecretage a zero biaise la
                # moyenne et la covariance reconstruites : s'il se declenche souvent, le filtre
                # decrit n'est plus celui qui tourne. On compte donc tout.
                sigma_vus=0, sigma_ecretes_avant=0, sigma_ecretes_apres=0,
                ecretes_par_etat_avant=np.zeros(N_ETATS, np.int64),
                ecretes_par_etat_apres=np.zeros(N_ETATS, np.int64))
    touchee = np.zeros(len(np.asarray(x0)), bool)      # origine dont un point sigma a ete ecrete
    for t in range(W):
        # --- points sigma
        L, j_, e_ = cholesky_sure(P * lam_n)
        diag['jitter'] += j_; diag['eigh'] += e_
        Xs = np.empty((n, N_SIGMA, N_ETATS))
        Xs[:, 0] = x
        Xs[:, 1:1 + N_ETATS] = x[:, None, :] + np.swapaxes(L, -1, -2)
        Xs[:, 1 + N_ETATS:] = x[:, None, :] - np.swapaxes(L, -1, -2)
        sous = Xs < bornes_min
        diag['sigma_vus'] += Xs.shape[0] * Xs.shape[1]
        diag['sigma_ecretes_avant'] += int(sous.any(-1).sum())
        diag['ecretes_par_etat_avant'] += sous.sum((0, 1))
        touchee |= sous.any((1, 2))
        np.maximum(Xs, bornes_min, out=Xs)
        # --- propagation d'un pas, dynamique de Phi
        Xp, np_ = pas_phi(Xs, U[:, t][:, None], th[:, None, :], pc,
                          bolus=B[:, t][:, None], repas=C[:, t][:, None])
        diag['rate_plancher'] += np_
        sous = Xp < bornes_min
        diag['sigma_ecretes_apres'] += int(sous.any(-1).sum())
        diag['ecretes_par_etat_apres'] += sous.sum((0, 1))
        touchee |= sous.any((1, 2))
        np.maximum(Xp, bornes_min, out=Xp)
        xm = np.einsum('s,nsi->ni', wm, Xp)
        d = Xp - xm[:, None, :]
        # np.diag(Qd), PAS Qd : ajouter le vecteur diffuserait Q sur toute une LIGNE de P, ce qui
        # brise la symetrie et la positivite. Premiere version du 2026-12-28, la trace passait de
        # 19,5 a 2,6e6 en 288 pas et Cholesky echouait a chaque pas. Consigne, pas tu.
        P = np.einsum('s,nsi,nsj->nij', wc, d, d) + np.diag(Qd)
        x = xm
        # --- correction, seulement la ou la mesure existe
        y = Y[:, t]; obs = np.isfinite(y)
        if obs.any():
            # h(x) = Gs : lineaire, donc la projection des points sigma suffit
            zs = Xp[:, :, 7]
            zm = zs @ wm
            dz = zs - zm[:, None]
            Pzz = np.einsum('s,ns,ns->n', wc, dz, dz) + R
            Pxz = np.einsum('s,nsi,ns->ni', wc, d, dz)
            K = Pxz / Pzz[:, None]
            inno = y - zm
            x = np.where(obs[:, None], x + K * np.where(obs, inno, 0.)[:, None], x)
            # --- JOSEPH : P = (I - K H) P (I - K H)' + K R K', H = e_7'
            IKH = np.repeat(np.eye(N_ETATS)[None], n, 0)
            IKH[:, :, 7] -= K
            Pj = IKH @ P @ np.swapaxes(IKH, -1, -2) + R * K[:, :, None] * K[:, None, :]
            P = np.where(obs[:, None, None], Pj, P)
            diag['maj'] += int(obs.sum())
            diag['sautees'] += int((~obs).sum())
            diag['ecart_max_innovation'] = max(diag['ecart_max_innovation'],
                                               float(np.abs(inno[obs]).max()))
        else:
            diag['sautees'] += n
        np.maximum(x, bornes_min, out=x)
        diag['trace'].append(float(np.mean(np.trace(P, axis1=-2, axis2=-1))))
        diag['nonfini'] += int((~np.isfinite(x)).sum())
    diag['origines_touchees'] = int(touchee.sum())
    diag['touchee'] = touchee
    diag['ecretes_par_etat_avant'] = diag['ecretes_par_etat_avant'].tolist()
    diag['ecretes_par_etat_apres'] = diag['ecretes_par_etat_apres'].tolist()
    return x, P, diag
