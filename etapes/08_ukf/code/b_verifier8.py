"""Trois preuves a fournir AVANT de proposer quoi que ce soit. python b_verifier8.py

(1) UN PAS DU FILTRE EST UN PAS DE Phi. On recompose les 24 pas de Phi par 24 appels a `pas_phi` et on
    compare a `v5.prior_and_sensor` sur de vraies origines de DEV. Si ce n'est pas a la precision
    machine, la coupe du §1 n'est pas propre et il ne sert a rien d'aller plus loin.

(2) LES ENTREES PAR PAS SE RECONSTRUISENT DEPUIS serie.npy. Le filtre a besoin du basal, des bolus et
    des glucides a CHAQUE pas de la fenetre, pas seulement a l'origine. Ils sont dans les canaux 3, 4
    et 5 de la serie, en float32 et sous forme log1p. On verifie la convention d'indice en refaisant la
    recursion `cascade5` depuis le debut de la serie et en comparant a `z.npy` aux origines.

(3) LE COUT. Mesure sur 500 origines, puis extrapolation a DEV complet, pour plusieurs longueurs de
    fenetre.

Sortie : sorties\\VERIFICATION_8.json
"""
from commun8 import *
import v3_core as core, v5_final as v5
import ukf8 as F
import time

N_PREUVE = 2000          # origines pour les preuves (1) et (2)
N_COUT = 500             # origines pour la mesure de cout, comme le mandat le demande
FENETRES = (12, 24, 48, 96, 144, 288)


def charge_dev(q):
    garde_validation_8('DEV')
    return np.array(np.load(D / 'DEV' / f'{q}.npy', mmap_mode='r'))


def theta_par_origine(part='DEV'):
    """theta_PCAL de 3C, une ligne par sujet, repete sur les origines du sujet."""
    th = np.load(C3 / 'donnees_privees' / f'{part}_CAL' / 'theta_PCAL.npy')
    pat = charge_dev('pat').astype(int)
    return np.asarray(th, float)[pat], th.shape


def entrees_par_pas(ser, k, W):
    """(Y, U, B, C) sur la fenetre [k-W+1 .. k], reconstruits depuis la serie.

    Convention, etablie en lisant `c_series.canaux` et `cascade5` : le pas qui mene de l'indice j a
    j+1 emploie B[j], C[j], bk[j], et la serie range ces trois-la en position j+1 des canaux 3, 4, 5.
    """
    n = len(k)
    idx = k[:, None] - np.arange(W - 1, -1, -1)[None, :]          # (n, W), finit a k
    g = ser[:, 0][idx]; ok = ser[:, 1][idx] > 0
    Y = np.where(ok, g, np.nan).astype(float)
    # entrees du pas j -> j+1, donc lues en j+1 : pour aboutir a l indice idx, on lit idx
    B = 2. * np.expm1(ser[:, 3][idx].astype(float))
    C = 20. * np.expm1(ser[:, 4][idx].astype(float))
    U = ser[:, 5][idx].astype(float) / 12. / 5.
    return Y, U, np.maximum(B, 0.), np.maximum(C, 0.), ok


def cascade_depuis_serie(ser, bornes, p, k_abs):
    """Refait `cascade5` sur la serie du sujet p et renvoie Z aux positions absolues k_abs."""
    a, b = int(bornes[p]), int(bornes[p + 1])
    s = ser[a:b]
    n = b - a
    B = 2. * np.expm1(s[:, 3].astype(float)); C = 20. * np.expm1(s[:, 4].astype(float))
    bk = s[:, 5].astype(float) / 12.
    # serie[t] porte les evenements de t-1 : B[t] = B0[t-1]. cascade5 emploie B0[j] au pas j -> j+1,
    # donc B0[j] = B[j+1]. On decale.
    B0 = np.r_[B[1:], 0.]; C0 = np.r_[C[1:], 0.]; bk0 = np.r_[bk[1:], 0.]
    Phi, Gam = core.operators(core.K, 5.)
    Z = np.zeros((n + 1, 6)); w = np.zeros(6)
    for j in range(n):
        w[:] = Z[j]; w[0] += B0[j]; w[4] += NU_ * C0[j]
        Z[j + 1] = Phi @ w + Gam * (bk0[j] / 5.)
    return Z[k_abs - a]


NU_ = core.NU

if __name__ == '__main__':
    verrous_bien_places()
    pc = F.precalcul()
    rng = np.random.default_rng(GRAINE_8)
    R = {}

    print('=== (1) un pas du filtre est un pas de Phi')
    z = charge_dev('z'); u = charge_dev('u'); gp0 = charge_dev('gp0'); g0 = charge_dev('g0')
    th, forme = theta_par_origine()
    ech = rng.choice(len(z), N_PREUVE, replace=False)
    etat = np.column_stack((gp0[ech], z[ech], g0[ech])).astype(float)
    e = F.verifier_un_pas(etat, np.asarray(u[ech], float), th[ech], pc)
    print(f'    {N_PREUVE} origines | ecart max sur les 25 Gp : {e["ecart_Gp"]:.3e} '
          f'(relatif {e["ecart_Gp_relatif"]:.3e}) | sur les 24 Gs : {e["ecart_Gs"]:.3e}')
    print(f'    Gp max {e["Gp_max"]:.4f} mmol/L, Gs max {e["Gs_max"]:.4f} mmol/L')
    R['preuve_1_un_pas_est_phi'] = dict(origines=N_PREUVE, **e,
                                        verdict='IDENTIQUE' if e['ecart_Gp'] < 1e-9 else 'ECART')

    print('\n=== (2) les entrees par pas se reconstruisent depuis serie.npy')
    ser = np.load(D / 'DEV' / 'serie.npy', mmap_mode='r')
    bornes = np.load(D / 'DEV' / 'bornes.npy')
    k = charge_dev('k').astype(np.int64); pat = charge_dev('pat').astype(int)
    sujets = rng.choice(np.unique(pat), 6, replace=False)
    ecarts = []
    for p in sujets:
        i = np.flatnonzero(pat == p)
        i = i[rng.choice(len(i), min(200, len(i)), replace=False)]
        Zr = cascade_depuis_serie(ser, bornes, int(p), k[i])
        Zv = np.asarray(z[i], float)
        ecarts.append(np.abs(Zr - Zv).max(0))                      # par etat
        print(f'    sujet {int(p):3d} : {len(i)} origines, ecart par etat '
              + ' '.join(f'{v:.2e}' for v in ecarts[-1]), flush=True)
    par_etat = np.max(ecarts, 0)
    amp_etat = np.abs(np.asarray(z, float)).max(0)
    rel_etat = par_etat / np.maximum(amp_etat, 1e-12)
    ech_max = float(rel_etat.max())
    print('    ecart RELATIF par etat : '
          + ' '.join(f'{n}={v:.2e}' for n, v in zip(NOMS_Z, rel_etat)))
    R['preuve_2_entrees'] = dict(sujets=len(sujets),
                                 ecart_absolu_par_etat=dict(zip(NOMS_Z, par_etat.tolist())),
                                 amplitude_par_etat=dict(zip(NOMS_Z, amp_etat.tolist())),
                                 ecart_relatif_par_etat=dict(zip(NOMS_Z, rel_etat.tolist())),
                                 ecart_relatif=ech_max,
                                 cause='la serie range log1p(B/2) et log1p(C/20) en float32 ; la '
                                       'reconstruction repasse par expm1, donc l ecart est celui de '
                                       'la precision de stockage, pas une erreur de convention',
                                 verdict='CONVENTION JUSTE' if ech_max < 1e-5 else 'A REVOIR')

    print('\n=== (3) le cout, mesure sur 500 origines')
    ech = rng.choice(len(z), N_COUT, replace=False)
    thc = th[ech]; kc = k[ech]
    Qd = F.matrice_Q(.30, .05, SS)
    R_mes = 0.001129                                   # provisoire : la MAD de a_controle8
    cout = {}
    for W in FENETRES:
        Y, U, B, C, ok = entrees_par_pas(ser, kc, W)
        x0 = np.column_stack((np.where(np.isfinite(Y[:, 0]), Y[:, 0], 8.),
                              np.zeros((N_COUT, 6)),
                              np.where(np.isfinite(Y[:, 0]), Y[:, 0], 8.)))
        # cascade exacte au debut de la fenetre, par sujet
        for p in np.unique(pat[ech]):
            m = pat[ech] == p
            x0[m, 1:7] = cascade_depuis_serie(ser, bornes, int(p), kc[m] - (W - 1))
        P0 = np.repeat((np.diag([4., .25, .25, .25, .25, 4., 4., 1.]) ** 1)[None], N_COUT, 0)
        t0 = time.perf_counter()
        xf, Pf, dg = F.filtrer(x0, P0, Y, U, B, C, thc, pc, R_mes, Qd)
        dt = time.perf_counter() - t0
        tot = dt / N_COUT * 853279 / 3600
        cout[W] = dict(secondes_500=round(dt, 3), us_par_origine=round(1e6 * dt / N_COUT, 1),
                       heures_DEV_complet=round(tot, 3), trace_finale=dg['trace'][-1],
                       trace_initiale=dg['trace'][0],
                       decroissance=round(dg['trace'][0] / max(dg['trace'][-1], 1e-12), 2),
                       jitter=dg['jitter'], eigh=dg['eigh'], nonfini=dg['nonfini'],
                       majs=dg['maj'], sautees=dg['sautees'],
                       trace=[round(v, 6) for v in dg['trace']])
        print(f'    W = {W:4d} pas ({W * 5:5d} min) : {dt:6.2f} s pour 500 origines '
              f'-> {tot:6.3f} h sur DEV complet | trace {dg["trace"][0]:.4f} -> '
              f'{dg["trace"][-1]:.4f} | jitter {dg["jitter"]}, eigh {dg["eigh"]}, '
              f'non fini {dg["nonfini"]}', flush=True)
    R['preuve_3_cout'] = dict(origines=N_COUT, origines_DEV=853279, fenetres=cout,
                              Q_essai=dict(sigma_G=.30, sigma_z=.05), R_essai=R_mes)

    ecrire(S / 'VERIFICATION_8.json', dict(quand=maintenant(), **R))
    print('\necrit :', S / 'VERIFICATION_8.json')
