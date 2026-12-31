"""L'UKF au couple retenu, sur DEV COMPLET, a W = 288. python f_ukf_dev8.py

853 279 origines, 77 sujets, la fenetre que voient les reseaux. Le couple (sigma_G, sigma_z, R) est lu
dans REGLAGE_Q_8.json et n'est pas rediscute ici.

QUATRE variantes de l'UKF, pour deux choix d'implementation croises.

  ancrage du capteur   : le Gs DU FILTRE (choix du mandant) ou la variante ancree sur g0 ;
  positivite des etats : points sigma ecretes a zero, ou filtre LIBRE sans contrainte.

L'ecretage n'est pas un detail : sur TRAIN il touche 14,70 % des points sigma et vaut 0,088 point de
MARD_long, soit 4,6 fois l'effet que l'etape mesure. Le mandant, le 2026-12-28 : « le resultat
principal n'est PAS decide d'avance. C'est celle des deux variantes qui a le MARD_long le plus BAS
sur DEV, contrainte ou non. La revendication est une borne superieure sur ce qu'un filtre peut faire :
elle se calcule avec le meilleur concurrent, pas avec celui qui nous arrange. » Ce script designe donc
le principal par la mesure, et non par le code.

Le filtre tourne DEUX fois par lot (contraint, libre) ; les quatre predictions en decoulent.

Phi est recalcule sur les MEMES origines et avec les MEMES theta, a pleine precision : les valeurs
publiees du prior nu (TABLEAU_HORIZONS) ne portent que quatre decimales, ce qui ne suffit pas pour un
denominateur de tau. L'ecart entre les deux est rapporte.

DIAGNOSTIC (§5 du mandat et ajout 1) : divergences, pertes de positivite, reinitialisations, ecretage
des points sigma par etat, et convergence de la trace.

Sorties : RESULTATS_UKF_8.csv, DIAGNOSTIC_FILTRE_8.json,
          donnees_privees\\DEV\\mard_sujets_{UKF,UKF_g0,Phi}.npz
"""
from commun8 import *
from serie8 import Cascade, entrees_par_pas
from e_grille8 import predire, etat_initial, nom_etage, etages_ecrits, R_PLANCHER
import ukf8 as F
import time

LOT = 20000
GP_MAX = 50.          # au-dela, on parle de divergence et non d'estimation

if __name__ == '__main__':
    verifier('REGLAGE_PREVU_8'); verifier('PROTOCOLE_8'); verrous_bien_places()
    rq = lire(O / 'REGLAGE_Q_8.json')
    sg, sz, Rm = rq['retenu']['sigma_G'], rq['retenu']['sigma_z'], rq['retenu']['R']
    # --- la regle de bord doit etre EPUISEE avant DEV. Un bord n'est acceptable que s'il est une
    # borne PHYSIQUE, et la seule arbitree l'est : R au plancher de quantification du capteur
    # (mandant du 2026-12-28, « et pas plus bas »). Tout autre bord est un vrai bord de grille : la
    # regle demande un etage de plus, et ce script s'arrete plutot que de l'ignorer en silence.
    dernier = nom_etage(etages_ecrits(rq)[-1])
    bords = list(rq['retenu']['bords'])
    non_justifies = [b for b in bords
                     if not (b == 'R bas' and abs(min(rq[dernier]['R']) - R_PLANCHER) < 1e-12)]
    print(f'grille : {dernier}, {rq[dernier]["points"]} points | bords du point retenu '
          f'{bords or "aucun"} | non justifies {non_justifies or "aucun"}')
    assert not non_justifies, (
        f'le point retenu touche {non_justifies} sur {dernier}, et ce ne sont pas des bornes '
        f'physiques. La regle de bord du verrou demande un etage de plus (e_grille8.py --etendue) '
        f'avant toute mesure sur DEV. Rien n est calcule.')
    print(f'couple retenu : sigma_G = {sg}, sigma_z = {sz}, R = {Rm} | fenetre DEV = {W_DEV}')
    Qd = F.matrice_Q(sg, sz, SS)
    print('diagonale de Q : ' + ' '.join(f'{n}={v:.4g}' for n, v in zip(NOMS_X, Qd)))

    pc = F.precalcul()
    garde_validation_8('DEV')
    ser = np.load(D / 'DEV' / 'serie.npy', mmap_mode='r')
    cas = Cascade(ser, np.load(D / 'DEV' / 'bornes.npy'))
    k = np.array(np.load(D / 'DEV' / 'k.npy', mmap_mode='r')).astype(np.int64)
    pat = np.array(np.load(D / 'DEV' / 'pat.npy', mmap_mode='r')).astype(int)
    yv = np.array(np.load(D / 'DEV' / 'y.npy', mmap_mode='r'))
    gp0 = np.array(np.load(D / 'DEV' / 'gp0.npy', mmap_mode='r'))
    g0 = np.array(np.load(D / 'DEV' / 'g0.npy', mmap_mode='r'))
    zz = np.array(np.load(D / 'DEV' / 'z.npy', mmap_mode='r'))
    uu = np.array(np.load(D / 'DEV' / 'u.npy', mmap_mode='r'))
    thp = np.asarray(np.load(C3 / 'donnees_privees' / 'DEV_CAL' / 'theta_PCAL.npy'), float)
    n = len(k); nsuj = int(pat.max()) + 1
    print(f'DEV : {n} origines, {nsuj} sujets')

    noms = ('UKF', 'UKF_g0', 'UKF_libre', 'UKF_libre_g0', 'Phi')
    UKF_CONTRAINTS = ('UKF', 'UKF_g0'); UKF_LIBRES = ('UKF_libre', 'UKF_libre_g0')
    LIBRE = np.full(F.N_ETATS, -np.inf)       # aucune contrainte de positivite
    somme = {q: np.zeros((nsuj, 7)) for q in noms}; compte = np.zeros(nsuj)
    dg_tot = dict(sigma_vus=0, ecretes_avant=0, ecretes_apres=0, origines_touchees=0,
                  jitter=0, eigh=0, nonfini=0, rate_plancher=0, maj=0, sautees=0,
                  par_etat_avant=np.zeros(8, np.int64), par_etat_apres=np.zeros(8, np.int64))
    dl_tot = dict(jitter=0, eigh=0, nonfini=0, negatifs=0, gp_negatifs=0)
    ecart_etat = np.zeros(8); ecart_etat_max = np.zeros(8)
    diverge = 0; gp_hors = 0; traces = []; deplacement = []
    t0 = time.time()
    for d0 in range(0, n, LOT):
        sl = slice(d0, min(d0 + LOT, n))
        kk, pp, yy, tt = k[sl], pat[sl], yv[sl], thp[pat[sl]]
        Y, U, B, C, ok = entrees_par_pas(ser, kk, W_DEV)
        x0 = etat_initial(cas, ser, pp, kk, W_DEV)
        P0 = np.repeat(np.diag(P0_DIAG)[None], len(kk), 0)
        xf, Pf, dg = F.filtrer(x0, P0.copy(), Y, U, B, C, tt, pc, Rm, Qd,
                               alpha=ALPHA, beta=BETA, kappa=KAPPA)
        xl, Pl, dl = F.filtrer(x0, P0.copy(), Y, U, B, C, tt, pc, Rm, Qd,
                               alpha=ALPHA, beta=BETA, kappa=KAPPA, bornes_min=LIBRE)
        pr = predire(xf, U[:, -1], tt)
        xg = xf.copy(); xg[:, 7] = g0[sl]
        prg = predire(xg, U[:, -1], tt)
        prl = predire(xl, U[:, -1], tt)
        xlg = xl.copy(); xlg[:, 7] = g0[sl]
        prlg = predire(xlg, U[:, -1], tt)
        etat_phi = np.column_stack((gp0[sl], zz[sl], g0[sl])).astype(float)
        prp = predire(etat_phi, np.asarray(uu[sl], float), tt)
        for q_ in ('jitter', 'eigh', 'nonfini'):
            dl_tot[q_] += dl[q_]
        dl_tot['negatifs'] += int((xl < 0).any(1).sum())
        dl_tot['gp_negatifs'] += int((xl[:, 0] < 0).sum())
        ea = np.abs(xf - xl)
        ecart_etat += ea.sum(0)
        ecart_etat_max = np.maximum(ecart_etat_max, ea.max(0))
        for q, p_ in (('UKF', pr), ('UKF_g0', prg), ('UKF_libre', prl),
                      ('UKF_libre_g0', prlg), ('Phi', prp)):
            e = np.abs(p_ - yy) / yy
            for h in range(7):
                np.add.at(somme[q][:, h], pp, e[:, h])
        np.add.at(compte, pp, 1)
        mauvais = (~np.isfinite(xf).all(1))
        hors = (xf[:, 0] <= 0) | (xf[:, 0] > GP_MAX)
        diverge += int(mauvais.sum()); gp_hors += int(hors.sum())
        deplacement.append(np.abs(xf[:, 0] - gp0[sl]))
        for q in ('sigma_vus', 'jitter', 'eigh', 'nonfini', 'rate_plancher', 'maj', 'sautees'):
            dg_tot[q] += dg[q]
        dg_tot['ecretes_avant'] += dg['sigma_ecretes_avant']
        dg_tot['ecretes_apres'] += dg['sigma_ecretes_apres']
        dg_tot['origines_touchees'] += dg['origines_touchees']
        dg_tot['par_etat_avant'] += np.array(dg['ecretes_par_etat_avant'])
        dg_tot['par_etat_apres'] += np.array(dg['ecretes_par_etat_apres'])
        traces.append(dg['trace'])
        print(f'  {sl.stop:7d} / {n} | {(time.time() - t0) / 60:6.1f} min | '
              f'ecretees {dg["origines_touchees"]} | jitter {dg["jitter"]} | '
              f'non fini {dg["nonfini"]}', flush=True)

    vus = compte > 0
    M = {q: somme[q] / np.maximum(compte, 1)[:, None] * 100 for q in noms}
    for q in noms:
        M[q][~vus] = np.nan
    (P / 'DEV').mkdir(parents=True, exist_ok=True)
    for q in noms:
        np.savez_compressed(P / 'DEV' / f'mard_sujets_{q}.npz', **{f'{q}|0|0|0': M[q]})

    # --- QUI EST LE PRINCIPAL. Decide par la mesure : le MARD_long le plus bas entre contraint et
    # libre, a ancrage egal (le Gs du filtre, arbitre 8.1 du mandant). Pas par le code.
    long_de = {q: float(np.nanmean(M[q][:, LONG].mean(1))) for q in noms}
    principal = min(('UKF', 'UKF_libre'), key=lambda q: long_de[q])
    autre = 'UKF_libre' if principal == 'UKF' else 'UKF'
    ecart_variantes = round(long_de[autre] - long_de[principal], 6)
    print(f'\n=== VARIANTE PRINCIPALE : {principal} | MARD_long contraint {long_de["UKF"]:.6f} '
          f'contre libre {long_de["UKF_libre"]:.6f} -> {principal} l emporte de '
          f'{ecart_variantes:.6f} point')

    # --- le controle de validite du §5, AVANT tout verdict long
    seuils = verifier('REGLAGE_PREVU_8')['controle_de_validite']['seuils_DEV']
    ctrl_v = {}
    for q in (*UKF_CONTRAINTS, *UKF_LIBRES):
        a = float(np.nanmean(M[q][:, 0])); b = float(np.nanmean(M[q][:, 1]))
        ctrl_v[q] = dict(MARD_5=round(a, 6), MARD_10=round(b, 6),
                         passe=bool(a < seuils['h5'] and b < seuils['h10']))
    v5min = ctrl_v[principal]['MARD_5']; v10 = ctrl_v[principal]['MARD_10']
    passe = ctrl_v[principal]['passe']
    print(f'=== CONTROLE DE VALIDITE (§5), seuils Phi {seuils["h5"]} a 5 min et '
          f'{seuils["h10"]} a 10 min :')
    for q, v in ctrl_v.items():
        print(f'    {q:14s} {v["MARD_5"]:.4f} / {v["MARD_10"]:.4f} -> '
              f'{"passe" if v["passe"] else "ECHEC"}{"   <- principal" if q == principal else ""}')
    print(f'    verdict sur le principal -> {"PASSE" if passe else "ECHEC — ARRET"}')

    L = []
    for q in noms:
        for j, h in [*enumerate(H), ('long', '60-90-120')]:
            L.append(dict(predicteur=q, partition='DEV', horizon=str(h), sujets=int(vus.sum()),
                          origines=int(compte.sum()), fenetre=W_DEV,
                          MARD=round(float(np.nanmean(M[q][:, LONG].mean(1) if j == 'long'
                                                      else M[q][:, j])), 9)))
    T = pd.DataFrame(L)
    T.to_csv(O / 'RESULTATS_UKF_8.csv', index=False, encoding='utf-8-sig')

    dep = np.concatenate(deplacement)
    tr = np.mean(traces, 0)
    ecrire(O / 'DIAGNOSTIC_FILTRE_8.json', dict(
        quand=maintenant(), partition='DEV', origines=n, sujets=int(vus.sum()), fenetre=W_DEV,
        couple=dict(sigma_G=sg, sigma_z=sz, R=Rm), Q_diagonale=Qd.tolist(),
        divergence=dict(
            etats_non_finis=int(diverge),
            part=round(diverge / n, 9),
            Gp_hors_de_0_a_50=int(gp_hors), part_Gp_hors=round(gp_hors / n, 9),
            definition=f'non fini, ou Gp posterieur hors de ]0 ; {GP_MAX}] mmol/L'),
        positivite=dict(
            jitter_cholesky=dg_tot['jitter'], repli_spectral=dg_tot['eigh'],
            part_pas_avec_jitter=round(dg_tot['jitter'] / max(n * W_DEV, 1), 9),
            lecture='0 signifie que P est restee definie positive a chaque pas ; avec alpha = 1 tous '
                    'les poids de covariance sont positifs, donc c est attendu'),
        reinitialisations=dict(
            nombre=0,
            note='AUCUN mecanisme de reinitialisation n existe dans ce filtre : il n y a donc rien a '
                 'compter. Si la covariance perdait sa positivite, le repli serait le plancher '
                 'spectral, compte ci-dessus, et non une reinitialisation.'),
        ecretage=dict(
            points_sigma_vus=int(dg_tot['sigma_vus']),
            points_ecretes_avant_propagation=int(dg_tot['ecretes_avant']),
            points_ecretes_apres_propagation=int(dg_tot['ecretes_apres']),
            part_points_ecretes=round((dg_tot['ecretes_avant'] + dg_tot['ecretes_apres'])
                                      / max(dg_tot['sigma_vus'], 1), 9),
            origines_touchees=int(dg_tot['origines_touchees']),
            part_origines_touchees=round(dg_tot['origines_touchees'] / n, 9),
            par_etat_avant=dict(zip(NOMS_X, dg_tot['par_etat_avant'].tolist())),
            par_etat_apres=dict(zip(NOMS_X, dg_tot['par_etat_apres'].tolist())),
            part_par_etat_avant={n_: round(float(v) / max(dg_tot['sigma_vus'], 1), 9)
                                 for n_, v in zip(NOMS_X, dg_tot['par_etat_avant'].tolist())},
            part_par_etat_apres={n_: round(float(v) / max(dg_tot['sigma_vus'], 1), 9)
                                 for n_, v in zip(NOMS_X, dg_tot['par_etat_apres'].tolist())},
            consigne='ajout 1 du mandant : au-dessus de quelques pour cent d origines touchees, '
                     'prevenir avant de rapporter le verdict',
            prevenu_le='2026-12-28, sur la mesure TRAIN (ECRETAGE_8.json) : 14,70 % des points '
                       'sigma au point retenu. Arbitrage du mandant : rapporter les deux variantes '
                       'sur DEV, principal = le MARD_long le plus bas, et donner la repartition '
                       'par etat SANS l interpreter.'),
        variantes=dict(
            principal=principal, autre=autre,
            MARD_long={q: round(long_de[q], 6) for q in noms},
            ecart_principal_moins_autre=ecart_variantes,
            ancrage='Gs du filtre pour UKF et UKF_libre ; g0 pour les deux variantes _g0',
            sans_contrainte=dict(
                etats_negatifs=int(dl_tot['negatifs']),
                part_etats_negatifs=round(dl_tot['negatifs'] / n, 9),
                Gp_negatif=int(dl_tot['gp_negatifs']),
                jitter_cholesky=int(dl_tot['jitter']), repli_spectral=int(dl_tot['eigh']),
                etats_non_finis=int(dl_tot['nonfini']),
                ecart_etat_moyen={n_: round(float(v) / n, 9)
                                  for n_, v in zip(NOMS_X, ecart_etat.tolist())},
                ecart_etat_max={n_: round(float(v), 9)
                                for n_, v in zip(NOMS_X, ecart_etat_max.tolist())},
                quoi='|etat contraint - etat libre| a l origine, en unites de chaque etat'),
            controle_de_validite_par_variante=ctrl_v),
        mesures=dict(mises_a_jour=int(dg_tot['maj']), pas_sans_mesure=int(dg_tot['sautees']),
                     part_pas_sans_mesure=round(dg_tot['sautees'] / max(dg_tot['maj']
                                                                        + dg_tot['sautees'], 1), 6)),
        rate_plancher=int(dg_tot['rate_plancher']),
        trace=dict(initiale=round(float(tr[0]), 6), finale=round(float(tr[-1]), 6),
                   a_mi_fenetre=round(float(tr[len(tr) // 2]), 6),
                   decroissance=round(float(tr[0] / max(tr[-1], 1e-12)), 2),
                   derniers_dix=[round(float(v), 6) for v in tr[-10:]],
                   courbe=[round(float(v), 6) for v in tr]),
        deplacement_de_Gp=dict(moyen=round(float(dep.mean()), 6),
                               median=round(float(np.median(dep)), 6),
                               p99=round(float(np.percentile(dep, 99)), 6),
                               max=round(float(dep.max()), 6),
                               quoi='|Gp posterieur - gp0 de Phi|, en mmol/L'),
        controle_de_validite=dict(MARD_5=round(v5min, 6), seuil_5=seuils['h5'],
                                  MARD_10=round(v10, 6), seuil_10=seuils['h10'],
                                  passe=passe)))

    print()
    print(T[T.horizon.isin(['5', '10', '15', '30', '60', '90', '120', '60-90-120'])]
          .pivot_table(index='horizon', columns='predicteur', values='MARD', aggfunc='first')
          .reindex([*map(str, H), '60-90-120']).to_string())
    print(f'\necretage : {dg_tot["origines_touchees"]} origines touchees sur {n} '
          f'({100 * dg_tot["origines_touchees"] / n:.3f} %) | '
          f'{dg_tot["ecretes_avant"] + dg_tot["ecretes_apres"]} points sigma sur '
          f'{dg_tot["sigma_vus"]} ({100 * (dg_tot["ecretes_avant"] + dg_tot["ecretes_apres"]) / max(dg_tot["sigma_vus"], 1):.4f} %)')
    print(f'divergence : {diverge} etats non finis, {gp_hors} Gp hors de ]0 ; {GP_MAX}]')
    print(f'trace : {tr[0]:.3f} -> {tr[-1]:.3f} | deplacement de Gp : moyen {dep.mean():.4f} mmol/L')
    print(f'{(time.time() - t0) / 60:.1f} min')
    if not passe:
        # §5 du mandat : « ce n'est pas un resultat : c'est le signe que le filtre est mal
        # implemente ou mal regle. ARRETE, et dis-le-moi avant de rapporter quoi que ce soit aux
        # horizons longs. » Les mesures sont ecrites, mais la chaine s'arrete ici.
        print('\n*** ECHEC DU CONTROLE DE VALIDITE : aucun verdict aux horizons longs. ***')
        raise SystemExit(2)
