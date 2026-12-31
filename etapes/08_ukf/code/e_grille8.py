"""Le balayage des 50 points, SUR TRAIN SEULEMENT, a W = 144. python e_grille8.py [--etendue]

Les 50 points, le critere, le sous-echantillon et la fenetre sont dans verrous\\REGLAGE_PREVU_8.json,
ecrit avant ce script. Rien n'est choisi ici.

ORGANISATION. Pour un lot d'origines, Y, U, B, C et l'etat initial ne dependent NI de Q NI de R : ils
sont construits une fois, puis les 50 points tournent dessus. C'est 50 fois moins de lecture de
serie.npy que la boucle naturelle.

Le critere est la MARD par sujet sur 60-90-120 : on accumule, par sujet et par point de grille, la
somme des |pred - y| / y et le compte, puis on moyenne dans le sujet avant de moyenner entre sujets —
la convention de 3B/3C/5/6C/7/7B.

Avec --etendue : relance sur la grille ETENDUE d'un cran, apres qu'un point de bord a ete retenu
(ajout 2 du mandant). Les deux grilles sont consignees.

Sortie : REGLAGE_Q_8.json
"""
from commun8 import *
from serie8 import Cascade, entrees_par_pas
import ukf8 as F
import v5_final as v5, v3_core as core
import sys, time

LOT = 20000

# --- CORRECTION APRES VERROU, arbitree par le mandant le 2026-12-28 (voir
# CORRECTIONS_APRES_VERROU_8.json). La regle de bord du verrou etend R a min/8 = 1,411e-04, ce qui
# place le bruit de mesure SOUS la variance de quantification du capteur : R affirmerait alors que la
# mesure est plus precise que le nombre que le capteur ecrit. Deux changements, et deux seulement :
#   (1) l'extension de R est plafonnee au plancher de quantification, jamais plus bas ;
#   (2) elle n'a lieu que si R est MATERIEL, c'est-a-dire si les deux niveaux de R different d'au
#       moins SEUIL_R au couple (sigma_G, sigma_z) retenu. Le seuil vient du verrou : 0,165 point
#       deplace f de 0,10, la demi-bande de la lecture C ; 0,08 garde une marge pour TRAIN -> DEV.
# Les axes sigma_G et sigma_z gardent la regle du verrou mot pour mot : ce sont des axes continus
# balayes en log, pour lesquels elle a ete ecrite. commun8.py n'est pas touche, son hash est intact.
R_PLANCHER = 2.5676e-04     # (1 mg/dL)^2 / 12 avec 1 mmol/L = 18,0156 mg/dL. sorties\CONTROLE_MANDAT_8.json
SEUIL_R = .08               # point de MARD_long. En deca, R est immateriel et ne s'etend pas.
CONTROLE_REPRO = 1e-9       # un point deja mesure est rejoue : il doit revenir a l'identique


def mard_par_R(courbe, sg, sz):
    """MARD_long aux deux niveaux de R, au couple (sigma_G, sigma_z) donne."""
    d = {p['R']: p['MARD_long'] for p in courbe
         if p['sigma_G'] == sg and p['sigma_z'] == sz}
    assert len(d) == len(GRILLE_R), f'{len(d)} niveaux de R au lieu de {len(GRILLE_R)} : {d}'
    return d, round(abs(d[max(d)] - d[min(d)]), 6)


def bords_sur_axes(sg, sz, r, gsg, gsz, gr):
    """bord_de_grille de commun8, mais evalue sur les axes DONNES et non sur ceux du verrou.

    Identique a commun8.bord_de_grille quand on lui passe GRILLE_SG, GRILLE_SZ, GRILLE_R : le
    controle en fin de ce module le verifie. Necessaire pour juger un point de la grille ETENDUE.
    """
    b = []
    if sg == min(gsg): b.append('sigma_G bas')
    if sg == max(gsg): b.append('sigma_G haut')
    if sz == min(gsz): b.append('sigma_z bas')
    if sz == max(gsz): b.append('sigma_z haut')
    if r == min(gr): b.append('R bas')
    if r == max(gr): b.append('R haut')
    return b


def cle(sg, sz, r):
    return round(float(sg), 12), round(float(sz), 12), round(float(r), 12)


def sous_echantillon(pat, n_cible, graine):
    """Stratifie par sujet : part proportionnelle, au moins une origine par sujet, ordre stable."""
    rng = np.random.default_rng(graine)
    su = np.unique(pat); tot = len(pat)
    pris = []
    for p in su:
        i = np.flatnonzero(pat == p)
        m = max(1, int(round(n_cible * len(i) / tot)))
        m = min(m, len(i))
        pris.append(rng.choice(i, m, replace=False))
    out = np.sort(np.concatenate(pris))
    if len(out) > n_cible:                      # arrondis : on retire au hasard, jamais par sujet
        out = np.sort(rng.choice(out, n_cible, replace=False))
    return out


def predire(etat, u, th, kin=core.K):
    comp = v5.quadrature_components(etat, u, kin)
    q = v5.coefficients(comp, tuple(th[:, j:j + 1] for j in range(3)), th[:, 3:4])
    return v5.prior_and_sensor(etat, q, kin.tauC)[1][:, HK - 1]


def etat_initial(cas, ser, pat, k, W):
    deb = np.asarray(k, np.int64) - (W - 1)
    g = np.asarray(ser[:, 0])[deb].astype(float); ok = np.asarray(ser[:, 1])[deb] > 0
    g = np.where(ok, g, 8.)
    x0 = np.column_stack((g, np.zeros((len(k), 6)), g))
    for p in np.unique(pat):
        m = pat == p
        x0[m, 1:7] = cas.etats(p, deb[m])
    return x0


def nom_etage(i):
    """1 -> grille_initiale, 2 -> grille_etendue, 3 -> grille_etendue3, ..."""
    return 'grille_initiale' if i == 1 else ('grille_etendue' if i == 2 else f'grille_etendue{i}')


def etages_ecrits(j):
    """Les etages deja dans REGLAGE_Q_8.json, du premier au dernier."""
    out = []
    for i in range(1, 12):
        if nom_etage(i) in j: out.append(i)
        else: break
    return out


def grille_points(etendue=False):
    """Les points a balayer, plus les trois axes. Renvoie aussi la trace de l'extension de R.

    La regle de bord du verrou s'applique a CHAQUE etage : tant que le point retenu touche un bord
    de grille, on etend d'un cran et on rebalaye. L'extension part des axes de l'etage PRECEDENT,
    non de ceux du verrou, et les deux bornes physiques arretent l'axe concerne :
      - R ne descend jamais sous R_PLANCHER (arbitrage du mandant du 2026-12-28) ;
      - l'axe R ne s'etend qu'une fois, au plancher : « et pas plus bas ».
    """
    sg, sz, r = list(GRILLE_SG), list(GRILLE_SZ), list(GRILLE_R)
    trace, etage = None, 1
    if etendue:
        j = lire(O / 'REGLAGE_Q_8.json')
        faits = etages_ecrits(j)
        depuis = nom_etage(faits[-1]); etage = faits[-1] + 1
        reg = j[f'retenu_{depuis}']
        b = reg['bords']
        if depuis != 'grille_initiale':                 # on part des axes de l etage precedent
            sg, sz, r = list(j[depuis]['sigma_G']), list(j[depuis]['sigma_z']), list(j[depuis]['R'])
        print(f'  etage {etage}, etendu depuis {depuis} (retenu {reg["sigma_G"]}, '
              f'{reg["sigma_z"]}, {reg["R"]:.3e}, bords {b})')
        if 'sigma_G bas' in b: sg = [min(sg) / 2] + sg
        if 'sigma_G haut' in b: sg = sg + [max(sg) * 2]
        if 'sigma_z bas' in b: sz = [min(sz) / 2] + sz
        if 'sigma_z haut' in b: sz = sz + [max(sz) * 2]
        if 'R haut' in b: r = r + [max(r) * 8]
        if 'R bas' in b:
            if abs(min(r) - R_PLANCHER) < 1e-12:
                # deja au plancher de quantification : le mandant a ecrit « et pas plus bas ».
                trace = dict(deja_au_plancher=True, plancher_quantification=R_PLANCHER,
                             regle_du_verrou=min(r) / 8, retenu=None,
                             raison='R est au plancher de quantification du capteur : ce bord est une '
                                    'borne physique, pas un bord de grille. Aucune extension.')
                print(f'  R est deja au plancher {R_PLANCHER:.3e} : borne physique, pas d extension '
                      f'(la regle donnerait {min(r) / 8:.3e})')
            else:
                # la correction : R est-il materiel, et jusqu'ou peut-il descendre
                niveaux, ecart = mard_par_R(j[depuis]['courbe'], reg['sigma_G'], reg['sigma_z'])
                materiel = ecart >= SEUIL_R
                trace = dict(niveaux_MARD_long={str(k_): v for k_, v in sorted(niveaux.items())},
                             ecart_points=ecart, seuil=SEUIL_R, materiel=materiel,
                             regle_du_verrou=min(r) / 8, plancher_quantification=R_PLANCHER,
                             retenu=(R_PLANCHER if materiel else None),
                             raison=('R materiel : un dernier pas tronque par une borne physique'
                                     if materiel else
                                     'R immateriel sous le seuil : deux niveaux suffisent, pas d extension'))
                print(f'  R au couple retenu : MARD_long '
                      f'{" / ".join(f"{k_:.3e} -> {v:.6f}" for k_, v in sorted(niveaux.items()))} '
                      f'| ecart {ecart:.6f} point | seuil {SEUIL_R} -> '
                      f'{"MATERIEL, extension au plancher" if materiel else "IMMATERIEL, pas d extension"}')
                if materiel:
                    assert R_PLANCHER > min(r) / 8, 'le plancher doit tronquer le pas de la regle'
                    r = [R_PLANCHER] + r
    return [(a, b_, c) for c in r for a in sg for b_ in sz], sg, sz, r, trace, etage


if __name__ == '__main__':
    etendue = '--etendue' in sys.argv
    rg = verifier('REGLAGE_PREVU_8'); verifier('PROTOCOLE_8'); verrous_bien_places()
    pc = F.precalcul()
    pts, gsg, gsz, gr, trace_R, etage = grille_points(etendue)
    print(f'grille {"ETENDUE etage " + str(etage) if etendue else "initiale"} : {len(pts)} points | '
          f'sigma_G {gsg} | sigma_z {gsz} | R {gr}')
    assert etendue or len(pts) == N_GRILLE, f'{len(pts)} points au lieu de {N_GRILLE}'
    # bords_sur_axes doit reproduire commun8.bord_de_grille sur les axes du verrou
    for a in GRILLE_SG:
        for b_ in GRILLE_SZ:
            for c_ in GRILLE_R:
                assert bords_sur_axes(a, b_, c_, GRILLE_SG, GRILLE_SZ, GRILLE_R) == \
                       bord_de_grille(a, b_, c_), (a, b_, c_)

    # --- les points deja mesures sont repris tels quels : meme sous-echantillon (graine fixe), meme
    # decoupage en lots, meme code, donc meme resultat au bit pres. Un point deja mesure est rejoue
    # comme CONTROLE : s'il ne revient pas a l'identique, la reprise n'est pas legitime et on s'arrete.
    anciens, controle = {}, None
    if etendue:
        j0 = lire(O / 'REGLAGE_Q_8.json')
        for i in etages_ecrits(j0):                 # tous les etages deja mesures, pas seulement le 1er
            for p in j0[nom_etage(i)]['courbe']:
                anciens[cle(p['sigma_G'], p['sigma_z'], p['R'])] = p
        reg = j0[f'retenu_{nom_etage(etage - 1)}']
        controle = cle(reg['sigma_G'], reg['sigma_z'], reg['R'])
        pts_calc = [p for p in pts if cle(*p) not in anciens or cle(*p) == controle]
        print(f'  reprise : {len(pts) - len(pts_calc)} points deja mesures repris, '
              f'{len(pts_calc)} calcules dont 1 de controle {controle}')
    else:
        pts_calc = list(pts)

    ser = np.load(D / 'TRAIN' / 'serie.npy', mmap_mode='r')
    bornes = np.load(D / 'TRAIN' / 'bornes.npy')
    cas = Cascade(ser, bornes)
    ret = np.load(D / 'TRAIN' / 'retenu.npy')
    k = np.array(np.load(D / 'TRAIN' / 'k.npy', mmap_mode='r')[ret]).astype(np.int64)
    pat = np.array(np.load(D / 'TRAIN' / 'pat.npy', mmap_mode='r')[ret]).astype(int)
    yv = np.array(np.load(D / 'TRAIN' / 'y.npy', mmap_mode='r')[ret])
    thp = np.asarray(np.load(C3 / 'donnees_privees' / 'TRAIN_CAL' / 'theta_PCAL.npy'), float)

    ech = sous_echantillon(pat, N_SOUS_ECH, GRAINE_8)
    ke, pe, ye, the = k[ech], pat[ech], yv[ech], thp[pat[ech]]
    nsuj = int(pat.max()) + 1
    print(f'sous-echantillon : {len(ech)} origines chez {len(np.unique(pe))} sujets '
          f'({len(ech) / len(np.unique(pe)):.1f} par sujet), graine {GRAINE_8}')

    somme = np.zeros((len(pts_calc), nsuj, 7)); compte = np.zeros(nsuj)
    diag = [dict(sigma_vus=0, ecretes_avant=0, ecretes_apres=0, origines_touchees=0,
                 jitter=0, eigh=0, nonfini=0, rate_plancher=0) for _ in pts_calc]
    t0 = time.time()
    for d0 in range(0, len(ech), LOT):
        sl = slice(d0, min(d0 + LOT, len(ech)))
        kk, pp, yy, tt = ke[sl], pe[sl], ye[sl], the[sl]
        Y, U, B, C, ok = entrees_par_pas(ser, kk, W_GRILLE)
        x0 = etat_initial(cas, ser, pp, kk, W_GRILLE)
        P0 = np.repeat(np.diag(P0_DIAG)[None], len(kk), 0)
        np.add.at(compte, pp, 1)
        for j, (sg, sz, r) in enumerate(pts_calc):
            Qd = F.matrice_Q(sg, sz, SS)
            xf, Pf, dg = F.filtrer(x0, P0.copy(), Y, U, B, C, tt, pc, r, Qd,
                                   alpha=ALPHA, beta=BETA, kappa=KAPPA)
            pr = predire(xf, U[:, -1], tt)
            e = np.abs(pr - yy) / yy
            for h in range(7):
                np.add.at(somme[j, :, h], pp, e[:, h])
            diag[j]['sigma_vus'] += dg['sigma_vus']
            diag[j]['ecretes_avant'] += dg['sigma_ecretes_avant']
            diag[j]['ecretes_apres'] += dg['sigma_ecretes_apres']
            diag[j]['origines_touchees'] += dg['origines_touchees']
            for q in ('jitter', 'eigh', 'nonfini', 'rate_plancher'):
                diag[j][q] += dg[q]
        fait = sl.stop
        print(f'  {fait:6d} / {len(ech)} origines, {len(pts_calc)} points | '
              f'{(time.time() - t0) / 60:.1f} min ecoulees', flush=True)

    vus = compte > 0
    L = []
    for j, (sg, sz, r) in enumerate(pts_calc):
        m = somme[j, vus] / compte[vus, None] * 100
        L.append(dict(sigma_G=sg, sigma_z=sz, R=r,
                      **{f'MARD_{h}': round(float(m[:, q].mean()), 6) for q, h in enumerate(H)},
                      MARD_long=round(float(m[:, LONG].mean(1).mean()), 6),
                      sujets=int(vus.sum()), origines=int(compte.sum()),
                      part_origines_ecretees=round(diag[j]['origines_touchees'] / len(ech), 6),
                      part_sigma_ecretes=round((diag[j]['ecretes_avant'] + diag[j]['ecretes_apres'])
                                               / max(diag[j]['sigma_vus'], 1), 8),
                      jitter=diag[j]['jitter'], eigh=diag[j]['eigh'], nonfini=diag[j]['nonfini'],
                      rate_plancher=diag[j]['rate_plancher']))

    # --- controle de reprise : le point rejoue doit revenir a l'identique, sinon la fusion ment
    repro = None
    if etendue:
        neuf = {cle(p['sigma_G'], p['sigma_z'], p['R']): p for p in L}[controle]
        vieux = anciens[controle]
        ecarts = {c_: abs(neuf[c_] - vieux[c_]) for c_ in
                  [f'MARD_{h}' for h in H] + ['MARD_long', 'part_sigma_ecretes']}
        pire = max(ecarts.values())
        repro = dict(point=list(controle), ecarts={k_: round(v, 12) for k_, v in ecarts.items()},
                     ecart_max=pire, tolerance=CONTROLE_REPRO, accord=bool(pire <= CONTROLE_REPRO))
        print(f'\ncontrole de reprise au point {controle} : ecart max {pire:.3e} '
              f'(tolerance {CONTROLE_REPRO:.0e}) -> {"ACCORD" if repro["accord"] else "DESACCORD"}')
        assert repro['accord'], (f'le point rejoue ne revient pas a l identique : {ecarts}. '
                                 'La reprise des 50 points n est pas legitime, rien n est ecrit.')
        L = L + [p for k_, p in anciens.items() if k_ != controle]
        assert len(L) == len(pts), f'{len(L)} enregistrements pour {len(pts)} points'

    T = pd.DataFrame(L).sort_values('MARD_long').reset_index(drop=True)
    best = T.iloc[0]
    bords = bords_sur_axes(float(best.sigma_G), float(best.sigma_z), float(best.R), gsg, gsz, gr)
    print()
    print(T.head(12)[['sigma_G', 'sigma_z', 'R', 'MARD_5', 'MARD_30', 'MARD_long',
                      'part_sigma_ecretes', 'nonfini']].to_string(index=False))
    print(f'\nretenu : sigma_G = {best.sigma_G}, sigma_z = {best.sigma_z}, R = {best.R} '
          f'-> MARD_long = {best.MARD_long}')
    print(f'bords touches : {bords or "aucun — optimum interieur"}')

    f = O / 'REGLAGE_Q_8.json'
    out = lire(f) if f.exists() else dict(quand=maintenant(), etape='8')
    cle_json = nom_etage(etage)
    out[cle_json] = dict(points=len(pts), points_calcules=len(pts_calc),
                         points_repris=len(pts) - len(pts_calc),
                         sigma_G=gsg, sigma_z=gsz, R=gr,
                         fenetre=W_GRILLE, origines=int(len(ech)), sujets=int(vus.sum()),
                         critere='MARD par sujet sur 60-90-120, TRAIN seulement',
                         extension_R=trace_R, controle_de_reprise=repro,
                         courbe=T.to_dict('records'))
    out[f'retenu_{cle_json}'] = dict(sigma_G=float(best.sigma_G), sigma_z=float(best.sigma_z),
                                     R=float(best.R), MARD_long=float(best.MARD_long), bords=bords,
                                     interieur=bool(not bords))
    out['retenu'] = out[f'retenu_{cle_json}']
    ecrire(f, out)
    print(f'\necrit : {f} | {(time.time() - t0) / 60:.1f} min')
