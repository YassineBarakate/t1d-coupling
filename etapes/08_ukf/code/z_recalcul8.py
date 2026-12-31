"""Recalcul INDEPENDANT, sujet par sujet, de chaque chiffre de l'etape 8. python z_recalcul8.py

(a) L'UKF REECRIT AUTREMENT. Un second filtre, ecrit ici, boucle origine par origine et pas par pas,
    sans aucune des operations par lot de `ukf8.filtrer` : points sigma formes un par un, covariance
    reconstruite par une double boucle, gain calcule a la main. Les deux etats a l'origine sont
    compares. C'est le controle d'independance, pas de reproductibilite.

(b) LA DYNAMIQUE CONTRE DOP853. Le pas analytique est cense etre l'EDO `official_rhs` integree
    exactement sur l'intervalle, la cascade etant resolue en forme fermee. On le verifie en integrant
    le systeme complet a huit etats par DOP853, rtol 1e-11, atol 1e-12, depuis l'etat du filtre, et en
    comparant la trajectoire de Gp sur 120 minutes.

(c) CONTRASTES_8.csv, chaque ligne, depuis les MARD par sujet.
(d) RESULTATS_UKF_8.csv, chaque MARD, depuis les npz.
(e) TAU_SENSIBILITE_8.csv, chaque tau re-divise.
(f) La part comblee et la lecture, re-derivees sans relire JUGEMENT_DEV_8.json.

TOLERANCE FIXEE A LA DECIMALE D'ECRITURE, comparaison sur la VALEUR BRUTE. Pour une colonne derivee de
colonnes DEJA ARRONDIES, le demi-pas de chaque entree s'ajoute — le piege de 6B, 6C, 6E, 7 et 7B.

Sortie : sorties\\RECALCUL_8.json
"""
from commun8 import *
from dataclasses import replace as dc_replace
from serie8 import Cascade, entrees_par_pas
from e_grille8 import predire, etat_initial
from stat6c import contraste, verifier_identite, NB
import ukf8 as F
import v3_core as core, v5_final as v5
from scipy import stats
from scipy.integrate import solve_ivp

N_IND = 60               # origines rejouees par le filtre independant
N_ODE = 12               # origines verifiees contre DOP853
TOL_ETAT = 1e-9          # ecart admis entre les deux filtres, en mmol/L et en unites d etat
TOL_ODE = 1e-3           # ecart admis contre DOP853, en mmol/L sur Gp a 120 min
# 4A a mesure 1,24e-04 mmol/L pour la quadrature GL5 du prior ; 1e-03 laisse une marge d un facteur 8
# tout en attrapant toute erreur de STRUCTURE : une kinetique ou une conversion d entree fausse donne
# au moins 1e-01 (mesure, voir la note `erreur_de_controle_corrigee` ci-dessous).
L = []


def ctrl(nom, lu, calcule, dec, entrees=0, dec_entrees=None):
    tol = 10. ** -dec / 2 + 1e-12
    if entrees:
        tol += entrees * 10. ** -(dec if dec_entrees is None else dec_entrees) / 2
    e = abs(float(lu) - float(calcule))
    L.append(dict(controle=nom, lu=float(lu), recalcule=float(calcule), ecart=e, tolerance=tol,
                  marge=e / tol if tol else 0., accord=bool(e <= tol)))


def ukf_independant(x0, P0, Y, U, B, C, th, pc, R, Qd):
    """UNE origine, boucles explicites. Aucun einsum, aucun lot, aucune operation de ukf8."""
    n = 8; W = len(Y)
    lam = ALPHA ** 2 * (n + KAPPA) - n
    wm = [lam / (n + lam)] + [1. / (2 * (n + lam))] * (2 * n)
    wc = list(wm); wc[0] = wm[0] + (1 - ALPHA ** 2 + BETA)
    x = [float(v) for v in x0]; P = [[float(P0[i][j]) for j in range(n)] for i in range(n)]
    for t in range(W):
        Pn = [[(P[i][j] + P[j][i]) / 2 * (n + lam) for j in range(n)] for i in range(n)]
        Lc = np.linalg.cholesky(np.array(Pn)).tolist()
        Xs = [list(x)]
        for c in range(n):
            col = [Lc[i][c] for i in range(n)]
            Xs.append([max(x[i] + col[i], 0.) for i in range(n)])
        for c in range(n):
            col = [Lc[i][c] for i in range(n)]
            Xs.append([max(x[i] - col[i], 0.) for i in range(n)])
        Xs[0] = [max(v, 0.) for v in Xs[0]]
        Xp = []
        for s in Xs:
            z = list(s[1:7]); z[0] += B[t]; z[4] += core.NU * C[t]
            ki, km, ref, sg = th
            lf = sum(z[q] * pc['AL'][q] for q in range(6)) + U[t] * pc['bL']
            rt = sum(z[q] * pc['AR'][q] for q in range(6)) + U[t] * pc['bR']
            ml = sum(z[q] * pc['AM'][q] for q in range(6)) + U[t] * pc['bM']
            rate = 5. * sg + ki * (lf + rt); src = 5. * sg * ref + km * ml
            rate = rate if abs(rate) >= F.PLANCHER_RATE else F.PLANCHER_RATE
            gp2 = np.exp(-rate) * s[0] - np.expm1(-rate) * src / rate
            z2 = [sum(pc['Phi5'][i][q] * z[q] for q in range(6)) + U[t] * pc['Gam5'][i]
                  for i in range(6)]
            gs2 = pc['rho'] * s[7] + (1 - pc['rho'] - pc['c']) * s[0] + pc['c'] * gp2
            Xp.append([max(v, 0.) for v in [gp2, *z2, gs2]])
        xm = [sum(wm[s] * Xp[s][i] for s in range(2 * n + 1)) for i in range(n)]
        P = [[sum(wc[s] * (Xp[s][i] - xm[i]) * (Xp[s][j] - xm[j]) for s in range(2 * n + 1))
              + (Qd[i] if i == j else 0.) for j in range(n)] for i in range(n)]
        x = list(xm)
        if np.isfinite(Y[t]):
            zm = sum(wm[s] * Xp[s][7] for s in range(2 * n + 1))
            Pzz = sum(wc[s] * (Xp[s][7] - zm) ** 2 for s in range(2 * n + 1)) + R
            Pxz = [sum(wc[s] * (Xp[s][i] - xm[i]) * (Xp[s][7] - zm) for s in range(2 * n + 1))
                   for i in range(n)]
            K = [Pxz[i] / Pzz for i in range(n)]
            x = [x[i] + K[i] * (Y[t] - zm) for i in range(n)]
            IK = [[(1. if i == j else 0.) - (K[i] if j == 7 else 0.) for j in range(n)]
                  for i in range(n)]
            Pj = [[sum(sum(IK[i][a] * P[a][b_] for a in range(n)) * IK[j][b_] for b_ in range(n))
                   + R * K[i] * K[j] for j in range(n)] for i in range(n)]
            P = Pj
        x = [max(v, 0.) for v in x]
    return x


def rhs_officiel(t, y, u, k, ki, km, ref):
    return core.official_rhs(t, y, u, k, ki, km, ref)


if __name__ == '__main__':
    verifier('REGLAGE_PREVU_8'); verifier_identite(); verrous_bien_places()
    rq = lire(O / 'REGLAGE_Q_8.json')
    sg, sz, Rm = rq['retenu']['sigma_G'], rq['retenu']['sigma_z'], rq['retenu']['R']
    Qd = F.matrice_Q(sg, sz, SS); pc = F.precalcul()
    rng = np.random.default_rng(GRAINE_8)
    info = dict(couple=dict(sigma_G=sg, sigma_z=sz, R=Rm), fenetre=W_DEV)

    garde_validation_8('DEV')
    ser = np.load(D / 'DEV' / 'serie.npy', mmap_mode='r')
    cas = Cascade(ser, np.load(D / 'DEV' / 'bornes.npy'))
    k = np.array(np.load(D / 'DEV' / 'k.npy', mmap_mode='r')).astype(np.int64)
    pat = np.array(np.load(D / 'DEV' / 'pat.npy', mmap_mode='r')).astype(int)
    thp = np.asarray(np.load(C3 / 'donnees_privees' / 'DEV_CAL' / 'theta_PCAL.npy'), float)

    # ------------------------------------------------------------------ (a) filtre independant
    ech = rng.choice(len(k), N_IND, replace=False)
    kk, pp, tt = k[ech], pat[ech], thp[pat[ech]]
    Y, U, B, C, ok = entrees_par_pas(ser, kk, W_DEV)
    x0 = etat_initial(cas, ser, pp, kk, W_DEV)
    P0 = np.repeat(np.diag(P0_DIAG)[None], N_IND, 0)
    xf, Pf, dg = F.filtrer(x0, P0.copy(), Y, U, B, C, tt, pc, Rm, Qd,
                           alpha=ALPHA, beta=BETA, kappa=KAPPA)
    pires = np.zeros(8)
    for i in range(N_IND):
        xi = ukf_independant(x0[i], np.diag(P0_DIAG), Y[i], U[i], B[i], C[i], tt[i], pc, Rm, Qd)
        pires = np.maximum(pires, np.abs(np.array(xi) - xf[i]))
        if i < 3:
            print(f'  (a) origine {i} : ecart max {np.abs(np.array(xi) - xf[i]).max():.3e}', flush=True)
    for q, nom in enumerate(NOMS_X):
        L.append(dict(controle=f'(a) filtre independant | {nom}', lu=0., recalcule=float(pires[q]),
                      ecart=float(pires[q]), tolerance=TOL_ETAT,
                      marge=float(pires[q]) / TOL_ETAT, accord=bool(pires[q] <= TOL_ETAT)))
    print(f'  (a) {N_IND} origines rejouees par un filtre ecrit autrement : ecart max par etat '
          + ' '.join(f'{n}={v:.2e}' for n, v in zip(NOMS_X, pires)))
    info['filtre_independant'] = dict(origines=N_IND,
                                      ecart_max_par_etat=dict(zip(NOMS_X, pires.tolist())))

    # ------------------------------------------------------------------ (b) contre DOP853
    sousech = rng.choice(N_IND, N_ODE, replace=False)
    eo = []
    for i in sousech:
        ki, km, ref, sgg = tt[i]
        # SG est porte par theta, SUJET PAR SUJET, et non par la classe Kinetics : `official_rhs` lit
        # k.SG, donc il faut lui passer une Kinetics ou SG est celui du sujet. La premiere version de
        # ce controle passait core.K (SG = 0,02) alors que les sujets ont SG entre 0,002 et 0,013 :
        # l'ecart contre DOP853 valait alors 4,4 mmol/L, et il n'avait rien a voir avec le filtre.
        kin_sujet = dc_replace(core.K, SG=float(sgg))
        x8 = np.empty(8)
        gp, z, gs = xf[i, 0], xf[i, 1:7], xf[i, 7]
        x8[0] = gp; x8[3] = z[0]; x8[4] = z[1]; x8[2] = z[2]
        x8[1] = ki * z[3]; x8[5] = .85 * z[4]; x8[6] = .85 * z[5]; x8[7] = gs
        sol = solve_ivp(rhs_officiel, (0., 120.), x8, method='DOP853', rtol=1e-11, atol=1e-12,
                        t_eval=np.arange(0., 125., 5.),
                        # U est le basal en U/min (bk/5, convention de cascade5) ; official_rhs ecrit
                        # dS1/dt = u/60 - S1/tauI, donc il attend u en U/h : il faut x 60.
                        args=(float(U[i, -1]) * 60., kin_sujet, ki, km, ref))
        GP, GS = F.trajectoire_phi(xf[i:i + 1], U[i:i + 1, -1], tt[i:i + 1], pc, 24)
        eo.append(float(np.abs(GP[0] - sol.y[0]).max()))
    L.append(dict(controle='(b) dynamique analytique contre DOP853 | Gp sur 120 min', lu=0.,
                  recalcule=float(max(eo)), ecart=float(max(eo)), tolerance=TOL_ODE,
                  marge=float(max(eo)) / TOL_ODE, accord=bool(max(eo) <= TOL_ODE)))
    info['contre_DOP853'] = dict(
        origines=N_ODE, ecart_max=max(eo), ecart_median=float(np.median(eo)), tolerance=TOL_ODE,
        accord=bool(max(eo) <= TOL_ODE),
        note='DOP853 rtol 1e-11 atol 1e-12 sur official_rhs a huit etats, depuis l etat du filtre, sur '
             '120 min, avec une Kinetics ou SG est celui du sujet. L ecart attendu est celui de la '
             'quadrature GL5 de Phi, mesure a 1,24e-04 mmol/L en 4A.',
        erreur_de_controle_corrigee=dict(
            quoi='la premiere version passait core.K a official_rhs, donc SG = 0,02 au lieu du SG du '
                 'sujet (0,002 a 0,013 sur l echantillon tire)',
            ecart_mesure_avec_l_erreur='4,384 mmol/L au maximum, 0,850 median',
            ecart_apres_correction='2,89e-04 mmol/L au maximum, 2,03e-05 median (echantillon de '
                                   'diagnostic a 8 origines)',
            balayage_de_la_conversion_du_basal='x60 (U/h, convention de official_rhs : u/60) donne '
                                               '2,89e-04 ; x12, x5 et x1 donnent 1,2e-01 a 1,5e-01 ; '
                                               'x300 donne 4,6e-01. Le facteur 60 est donc confirme '
                                               'par la mesure, pas suppose.',
            portee='erreur du SCRIPT DE CONTROLE, pas du filtre ni du prior : aucun chiffre de '
                   'RESULTATS_UKF_8.csv, CONTRASTES_8.csv ou JUGEMENT_DEV_8.json n en depend.'))
    print(f'  (b) contre DOP853 : ecart max sur Gp {max(eo):.3e} mmol/L, median '
          f'{np.median(eo):.3e} (4A mesurait 1,24e-04 pour la quadrature de Phi) '
          f'-> {"accord" if max(eo) <= TOL_ODE else "HORS TOLERANCE"}')

    # ------------------------------------------------------------------ (c) contrastes
    M = {}
    for q in ('UKF', 'UKF_g0', 'UKF_libre', 'UKF_libre_g0', 'Phi'):
        Z = np.load(P / 'DEV' / f'mard_sujets_{q}.npz'); M[q] = Z[Z.files[0]]
    DET = {}
    for b, rac in (('D', E7B), ('Pcal', E7B), ('Pcal0', E7B), ('Pin', E7)):
        Z = np.load(rac / 'donnees_privees' / 'DEV' / f'mard_sujets_{b}.npz')
        DET[b] = {int(c.split('|')[3]): Z[c] for c in Z.files}
        M[b] = np.mean([DET[b][s] for s in sorted(DET[b])], 0)
    Z = np.load(E7B / 'donnees_privees' / 'DEV' / 'mard_sujets_persistance.npz')
    M['persistance'] = Z[Z.files[0]]
    kk_ = len(M['UKF']); ix = np.random.default_rng(G).integers(0, kk_, (NB, kk_))
    fen = dict([('60-90-120', LONG), *[(str(h), slice(j, j + 1)) for j, h in enumerate(H)]])
    CT = pd.read_csv(O / 'CONTRASTES_8.csv', encoding='utf-8-sig')
    for _, r in CT.iterrows():
        a, b = str(r.contraste).split(' contre ')
        sel = fen[str(r.horizon)]
        u, v = M[a][:, sel].mean(1), M[b][:, sel].mean(1)
        vu = np.isfinite(u) & np.isfinite(v)
        tag = f'(c) {r.contraste} | {r.horizon}'
        ctrl(tag + ' | MARD_a', r.MARD_a, np.nanmean(u), 9)
        ctrl(tag + ' | MARD_b', r.MARD_b, np.nanmean(v), 9)
        ctrl(tag + ' | gain', r.gain_relatif_pct, 100 * (1 - np.nanmean(u) / np.nanmean(v)), 5)
        ctrl(tag + ' | ameliores', r.sujets_ameliores_pct, 100 * (u[vu] < v[vu]).mean(), 2)
        t = 100 * (1 - u[ix].mean(1) / v[ix].mean(1))
        lo, hi = np.percentile(t, [2.5, 97.5])
        ctrl(tag + ' | IC bas (reproduction)', r.IC95_bas, lo, 5)
        ctrl(tag + ' | IC haut (reproduction)', r.IC95_haut, hi, 5)
        if b in DET and pd.notna(r.get('t_gain_moyen_pct', np.nan)):
            ga = np.array([100 * (1 - np.nanmean(M[a][:, sel].mean(1))
                                  / np.nanmean(DET[b][s][:, sel].mean(1)))
                           for s in sorted(DET[b])])
            m = float(ga.mean()); sd = float(np.sqrt(((ga - m) ** 2).sum() / (len(ga) - 1)))
            se = sd / np.sqrt(len(ga)); tc = float(stats.t.ppf(.975, len(ga) - 1))
            ctrl(tag + ' | t_gain', r.t_gain_moyen_pct, m, 5)
            ctrl(tag + ' | t_ecart_type', r.t_ecart_type, sd, 5)
            ctrl(tag + ' | t_IC_bas', r.t_IC_bas, m - tc * se, 5)
            ctrl(tag + ' | t_IC_haut', r.t_IC_haut, m + tc * se, 5)
    print(f'  (c) {len(CT)} lignes de contraste recalculees')

    # ------------------------------------------------------------------ (d) RESULTATS_UKF_8
    RU = pd.read_csv(O / 'RESULTATS_UKF_8.csv', encoding='utf-8-sig')
    for _, r in RU.iterrows():
        sel = fen[str(r.horizon)]
        ctrl(f'(d) {r.predicteur} | {r.horizon}', r.MARD,
             float(np.nanmean(M[r.predicteur][:, sel].mean(1))), 9)
    print(f'  (d) {len(RU)} lignes de RESULTATS_UKF_8.csv recalculees')

    # ------------------------------------------------------------------ (e) tau
    TT = pd.read_csv(O / 'TAU_SENSIBILITE_8.csv', encoding='utf-8-sig')
    for _, r in TT.iterrows():
        tag = f'(e) tau {r.reference} | {r.bras} | {r.horizon}'
        ctrl(tag + ' | numerateur', r.numerateur, r.MARD_bras - r.MARD_D, 9, 2)
        ctrl(tag + ' | denominateur', r.denominateur, r.MARD_reference - r.MARD_D, 9, 2)
        ctrl(tag, r.tau, (r.MARD_bras - r.MARD_D) / (r.MARD_reference - r.MARD_D), 6, 2, 9)
    print(f'  (e) {len(TT)} lignes de TAU_SENSIBILITE_8.csv recalculees')

    # ------------------------------------------------------------------ (f) part comblee et lecture
    mp = float(np.nanmean(M['Phi'][:, LONG].mean(1)))
    mu = float(np.nanmean(M['UKF'][:, LONG].mean(1)))
    md = float(np.nanmean(M['D'][:, LONG].mean(1)))
    f = part_comblee(mp, mu, md); lect = lecture_du_resultat(f)
    jd = lire(S / 'JUGEMENT_DEV_8.json')
    ctrl('(f) part comblee', jd['part_comblee']['f'], f, 6)
    info['lecture_re_derivee'] = dict(f=round(f, 6), lecture=lect,
                                      lecture_du_fichier=jd['lecture']['laquelle'],
                                      concorde=bool(lect == jd['lecture']['laquelle']))
    print(f'  (f) part comblee re-derivee {100 * f:.3f} % -> lecture {lect} '
          f'(fichier : {jd["lecture"]["laquelle"]})')

    T = pd.DataFrame(L); mauvais = T[~T.accord]
    ecrire(S / 'RECALCUL_8.json', dict(
        quand=maintenant(), **info, controles=len(T), hors_tolerance=len(mauvais),
        pire_marge=round(float(T.marge.max()), 6),
        regle='tolerance a la decimale d ecriture, valeur BRUTE ; pour une colonne derivee de colonnes '
              'deja arrondies, le demi-pas de chaque entree s ajoute',
        verdict='ACCORD' if mauvais.empty else 'DIVERGENCE',
        divergences=[dict(r) for _, r in mauvais.iterrows()][:50]))
    print(f'\n{len(T)} controles, {len(mauvais)} hors tolerance, pire marge {T.marge.max():.4f}')
    if not mauvais.empty:
        print(mauvais[['controle', 'lu', 'recalcule', 'ecart', 'tolerance']].to_string(index=False))
