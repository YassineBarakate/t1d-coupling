"""8-bis, reprise 2 : pourquoi la contrainte vaut 0,2832 sur TRAIN et 0,0666 sur DEV.
python m_fenetre_ecretage8.py

LA PREMISSE DU MANDAT EST INEXACTE SUR UN POINT, et il faut le dire avant de mesurer. Le §2 de 8-bis
parle des « memes 100 000 origines » du diagnostic TRAIN. Le diagnostic d'ecretage d'ECRETAGE_8.json
porte en realite sur **3 000** origines (`eb_ecretage8.N_DIAG = 3000`, graine GRAINE_8 + 2) ; ce sont
les 100 000 origines de la GRILLE (`e_grille8`, graine GRAINE_8) qui ont servi au reglage. La
troisieme difference listee par le mandat est donc « 3 000 contre 853 279 » et non « 100 000 contre
853 279 ».

CE QUE FAIT CE SCRIPT. Il decompose l'ecart en mesurant quatre configurations, chacune avec les deux
variantes (contrainte active, sans contrainte), toutes au point retenu DEFINITIF :

  A. 3 000 origines, graine GRAINE_8+2, W = 144 -> REPRODUIT ECRETAGE_8.json, c'est le controle
     de reprise : il doit redonner 0,283200 point exactement.
  B. 3 000 origines, graine GRAINE_8+2, W = 288 -> ISOLE LA FENETRE, toutes choses egales par ailleurs.
  C. 100 000 origines, graine GRAINE_8, W = 144 -> ISOLE LE NOMBRE D'ORIGINES (avec A).
  D. 100 000 origines, graine GRAINE_8, W = 288 -> la configuration que le mandat demande, et qui ne
     differe de DEV que par la POPULATION.

Le reste de l'ecart jusqu'a DEV (0,066609) est alors attribuable a la population, et a elle seule.

Sortie : FENETRE_ECRETAGE_8.json
"""
from commun8 import *
from serie8 import Cascade, entrees_par_pas
from e_grille8 import sous_echantillon, predire, etat_initial
import ukf8 as F
import time

LOT = 20000
LIBRE = np.full(F.N_ETATS, -np.inf)
TOL_REPRISE = 1e-9

CONFIGS = (
    ('A', 3_000, GRAINE_8 + 2, W_GRILLE, 'reproduit ECRETAGE_8.json : controle de reprise'),
    ('B', 3_000, GRAINE_8 + 2, W_DEV, 'isole la FENETRE, toutes choses egales par ailleurs'),
    ('C', 100_000, GRAINE_8, W_GRILLE, 'isole le NOMBRE D ORIGINES, avec A'),
    ('D', 100_000, GRAINE_8, W_DEV, 'la configuration demandee par 8-bis ; ne differe de DEV que '
                                    'par la POPULATION'),
)


def mesure(ser, cas, k, pat, yv, thp, ech, W, sg, sz, Rp, pc, libre):
    """MARD_long et part d ecretage sur un sous-echantillon, par lots."""
    bornes_min = LIBRE if libre else None
    s_e = 0.; s_n = 0; vus = 0; ecr = 0; neg = 0; gpneg = 0
    somme = np.zeros(7); compte = 0
    for d0 in range(0, len(ech), LOT):
        sl = ech[d0:min(d0 + LOT, len(ech))]
        kk, pp, yy, tt = k[sl], pat[sl], yv[sl], thp[pat[sl]]
        Y, U, B, C, ok = entrees_par_pas(ser, kk, W)
        x0 = etat_initial(cas, ser, pp, kk, W)
        P0 = np.repeat(np.diag(P0_DIAG)[None], len(kk), 0)
        Qd = F.matrice_Q(sg, sz, SS)
        xf, Pf, dg = F.filtrer(x0, P0, Y, U, B, C, tt, pc, Rp, Qd,
                               alpha=ALPHA, beta=BETA, kappa=KAPPA, bornes_min=bornes_min)
        pr = predire(xf, U[:, -1], tt)
        e = np.abs(pr - yy) / yy * 100
        somme += e.sum(0); compte += len(kk)
        vus += dg['sigma_vus']; ecr += dg['sigma_ecretes_avant'] + dg['sigma_ecretes_apres']
        neg += int((xf < 0).any(1).sum()); gpneg += int((xf[:, 0] < 0).sum())
        s_n += int(dg['nonfini'])
        del Y, U, B, C, x0, P0, xf, Pf, pr, e
    moy = somme / compte
    return dict(MARD_par_horizon=[round(float(v), 6) for v in moy],
                MARD_long=round(float(moy[4:7].mean()), 6), MARD_5=round(float(moy[0]), 6),
                part_sigma_ecretes=round(ecr / vus, 8) if vus else 0.,
                origines=int(compte), etats_negatifs=neg, Gp_negatif=gpneg, nonfini=s_n)


if __name__ == '__main__':
    for n in ('REGLAGE_PREVU_8', 'PROTOCOLE_8', 'VERROU_8'):
        verifier(n)
    verrous_bien_places()
    reg = lire(O / 'REGLAGE_Q_8.json')['retenu']
    sg, sz, Rp = reg['sigma_G'], reg['sigma_z'], reg['R']
    ec8 = lire(O / 'ECRETAGE_8.json'); jd = lire(S / 'JUGEMENT_DEV_8.json')
    attendu_A = ec8['sans_contrainte']['contrainte_vaut_points']
    sur_DEV = jd['variante_principale']['ecart']
    print(f'point retenu : sigma_G {sg}, sigma_z {sz}, R {Rp:.6e}')
    print(f'la contrainte vaut {attendu_A:+.6f} point sur TRAIN (ECRETAGE_8, 3 000 origines, W=144) '
          f'et {sur_DEV:+.6f} sur DEV (853 279 origines, W=288), soit un facteur '
          f'{attendu_A / sur_DEV:.2f}')

    pc = F.precalcul()
    ser = np.load(D / 'TRAIN' / 'serie.npy', mmap_mode='r')
    cas = Cascade(ser, np.load(D / 'TRAIN' / 'bornes.npy'))
    ret = np.load(D / 'TRAIN' / 'retenu.npy')
    k = np.array(np.load(D / 'TRAIN' / 'k.npy', mmap_mode='r')[ret]).astype(np.int64)
    pat = np.array(np.load(D / 'TRAIN' / 'pat.npy', mmap_mode='r')[ret]).astype(int)
    yv = np.array(np.load(D / 'TRAIN' / 'y.npy', mmap_mode='r')[ret])
    thp = np.asarray(np.load(C3 / 'donnees_privees' / 'TRAIN_CAL' / 'theta_PCAL.npy'), float)

    out = {}
    t00 = time.time()
    for nom, n_ech, graine, W, quoi in CONFIGS:
        t0 = time.time()
        ech = sous_echantillon(pat, n_ech, graine)
        c = mesure(ser, cas, k, pat, yv, thp, ech, W, sg, sz, Rp, pc, libre=False)
        l_ = mesure(ser, cas, k, pat, yv, thp, ech, W, sg, sz, Rp, pc, libre=True)
        vaut = round(l_['MARD_long'] - c['MARD_long'], 6)
        out[nom] = dict(quoi=quoi, origines=c['origines'], graine=graine, fenetre=W,
                        sujets=int(len(np.unique(pat[ech]))),
                        contraint=c, libre=l_, contrainte_vaut_points=vaut,
                        duree_min=round((time.time() - t0) / 60, 2))
        print(f'  {nom} | {c["origines"]:6d} origines, W={W:3d} | contraint '
              f'{c["MARD_long"]:.6f} contre libre {l_["MARD_long"]:.6f} -> la contrainte vaut '
              f'{vaut:+.6f} point | ecretage {100 * c["part_sigma_ecretes"]:.2f} % | '
              f'{out[nom]["duree_min"]:.2f} min', flush=True)

    # --- le controle de reprise : A doit redonner ECRETAGE_8 a la decimale d ecriture
    ecart_A = abs(out['A']['contrainte_vaut_points'] - attendu_A)
    reprise = dict(attendu=attendu_A, obtenu=out['A']['contrainte_vaut_points'],
                   ecart=round(ecart_A, 9), tolerance=1e-6,
                   accord=bool(ecart_A <= 1e-6),
                   quoi='A rejoue exactement ECRETAGE_8.json : meme point, memes 3 000 origines, '
                        'meme graine, meme fenetre. S il ne le redonne pas, la decomposition qui '
                        'suit ne vaut rien.')
    print(f'\ncontrole de reprise (A contre ECRETAGE_8) : {out["A"]["contrainte_vaut_points"]:+.6f} '
          f'contre {attendu_A:+.6f} attendu, ecart {ecart_A:.2e} -> '
          f'{"accord" if reprise["accord"] else "ECART"}')
    assert reprise['accord'], 'A ne reproduit pas ECRETAGE_8 : la decomposition est invalide'

    # --- la decomposition
    dec = dict(
        depart_TRAIN_3000_W144=out['A']['contrainte_vaut_points'],
        effet_de_la_fenetre=round(out['B']['contrainte_vaut_points']
                                  - out['A']['contrainte_vaut_points'], 6),
        effet_du_nombre_d_origines=round(out['C']['contrainte_vaut_points']
                                         - out['A']['contrainte_vaut_points'], 6),
        fenetre_et_origines_ensemble=round(out['D']['contrainte_vaut_points']
                                           - out['A']['contrainte_vaut_points'], 6),
        arrivee_TRAIN_100000_W288=out['D']['contrainte_vaut_points'],
        arrivee_DEV=sur_DEV,
        reste_attribuable_a_la_population=round(sur_DEV - out['D']['contrainte_vaut_points'], 6),
        ecart_total_a_expliquer=round(sur_DEV - out['A']['contrainte_vaut_points'], 6))
    part = {}
    tot = dec['ecart_total_a_expliquer']
    if tot != 0:
        part = dict(fenetre=round(dec['effet_de_la_fenetre'] / tot, 4),
                    origines=round(dec['effet_du_nombre_d_origines'] / tot, 4),
                    population=round(dec['reste_attribuable_a_la_population'] / tot, 4))
    verdict = ('la FENETRE explique l essentiel' if abs(dec['effet_de_la_fenetre']) >= .5 * abs(tot)
               else ('la POPULATION explique l essentiel'
                     if abs(dec['reste_attribuable_a_la_population']) >= .5 * abs(tot)
                     else 'aucun des trois facteurs n explique a lui seul la moitie de l ecart'))
    print(f'\ndecomposition de l ecart {dec["ecart_total_a_expliquer"]:+.6f} point :')
    for kk_, vv in (('fenetre 144 -> 288', dec['effet_de_la_fenetre']),
                    ('origines 3 000 -> 100 000', dec['effet_du_nombre_d_origines']),
                    ('population TRAIN -> DEV', dec['reste_attribuable_a_la_population'])):
        print(f'  {kk_:28s} {vv:+.6f} point'
              + (f'  ({100 * part[list(part)[0]]:.1f} %)' if False else ''))
    print(f'  verdict : {verdict}')

    ecrire(O / 'FENETRE_ECRETAGE_8.json', dict(
        quand=maintenant(), point_retenu=dict(sigma_G=sg, sigma_z=sz, R=Rp),
        premisse_du_mandat=dict(
            ecrit='« memes 100 000 origines » pour le diagnostic TRAIN',
            reel='le diagnostic d ecretage d ECRETAGE_8.json porte sur 3 000 origines '
                 '(eb_ecretage8.N_DIAG), graine GRAINE_8 + 2 ; les 100 000 origines, graine GRAINE_8, '
                 'sont celles de la GRILLE de reglage',
            consequence='la troisieme difference listee par le mandat est « 3 000 contre 853 279 » et '
                        'non « 100 000 contre 853 279 » ; les quatre configurations ci-dessous '
                        'couvrent les deux lectures'),
        configurations=out, controle_de_reprise=reprise,
        decomposition=dec, parts=part, verdict=verdict,
        gouverne_le_rapport='le chiffre DEV (0,066609 point) ; le chiffre TRAIN devient un diagnostic',
        duree_min=round((time.time() - t00) / 60, 2)))
    print(f'\necrit : {O / "FENETRE_ECRETAGE_8.json"} | {(time.time() - t00) / 60:.1f} min')
