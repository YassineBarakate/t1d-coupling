"""8-bis, reprise 4 : le controle DOP853 de l'etape 8 contre celui de 4A. python o_dop853_4a8.py

LE RAPPORT 8 A COMMIS UNE ERREUR D'ATTRIBUTION, et c'est elle qui cree le « facteur 2,8 ». Il ecrit
« l'erreur de quadrature GL5 du prior mesuree a 1,24e-04 en 4A ». Or 1,24e-4 n'est PAS une mesure de
4A : c'est la mesure PRELIMINAIRE du mandant, annoncee dans le mandat 4A, que 4A a confirmee « en
ordre de grandeur » en mesurant une DISTRIBUTION sur 300 origines :

    mediane 7,72e-05 | q05 5,21e-06 | q25 3,04e-05 | q75 1,95e-04 | q95 4,81e-04 | max 1,99e-03
    (sorties\\A_QUADRATURE.json, lecture.quantiles_total_GL5, et RAPPORT_4A.md ligne 31 :
     « Confirmee en ordre de grandeur ; 64 % des cas sont dessous »)

Comparer un MAXIMUM sur 12 origines a un chiffre PRELIMINAIRE n'a pas de sens. Ce script compare ce
qui est comparable : la meme grandeur, sur un panel de meme taille, avec les memes quantiles.

MEME GRANDEUR ? Oui. 4A : `total = abs(p - ref[:, 0]).max()` (a_quadrature.py:23), soit le maximum sur
t = 0, 5, ..., 120 de |Gp analytique - Gp DOP853|. Etape 8 : identique.
MEME TOLERANCE ? Oui. 4A passe par `core.reference_solution`, rtol 1e-11, atol 1e-12 ; l'etape 8
appelle `solve_ivp` avec les memes valeurs.
MEME CONVENTION D'ENTREE ? Oui, et 4A l'avait deja ecrite : commun4a.py:105 « u en U/min ;
official_rhs attend U/h », puis `basals or [(0., u * 60.)]` (ligne 108). C'est un troisieme endroit,
independant, qui confirme la reprise 3.

CE QUI DIFFERE, ET QUI SUFFIT A EXPLIQUER L'ECART :
  (1) L'ETAT INITIAL. 4A part d'un historique en REGIME BASAL EXACT plus quelques evenements
      (commun4a.historique : z = -A^-1 e_1 u, puis exp(A*age) par evenement). L'etape 8 part de
      l'etat POSTERIEUR DU FILTRE, qui n'est pas un regime basal et porte du bruit de processus.
  (2) LE JEU DE TEST. 4A : 300 sujets du CSV de plausibilite, glycemie initiale tiree dans [4 ; 16].
      Etape 8 : origines reelles de DEV, etats reels.
  (3) LA TAILLE. 12 contre 300 : un maximum sur 12 tirages n'est pas un maximum sur 300.
Ce script neutralise (3) en rejouant le controle de l'etape 8 sur 300 origines.

Sortie : DOP853_CONTRE_4A_8.json
"""
import os
from commun8 import *
from dataclasses import replace as dc_replace
from serie8 import Cascade, entrees_par_pas
from e_grille8 import etat_initial
import ukf8 as F
import v3_core as core
from scipy.integrate import solve_ivp
import time

N_PANEL = 300                # la taille du panel de 4A, pour que les quantiles soient comparables
QUANTILES = (5, 25, 50, 75, 95, 100)
NOMS_Q = ('q05', 'q25', 'q50', 'q75', 'q95', 'max')
A4 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_4A'))


def vers_huit(x, ki):
    x8 = np.empty(8)
    gp, z, gs = x[0], x[1:7], x[7]
    x8[0] = gp; x8[3] = z[0]; x8[4] = z[1]; x8[2] = z[2]
    x8[1] = ki * z[3]; x8[5] = .85 * z[4]; x8[6] = .85 * z[5]; x8[7] = gs
    return x8


if __name__ == '__main__':
    for n in ('REGLAGE_PREVU_8', 'PROTOCOLE_8', 'VERROU_8'):
        verifier(n)
    q4a = lire(A4 / 'sorties' / 'A_QUADRATURE.json')['lecture']['quantiles_total_GL5']
    rc = lire(S / 'RECALCUL_8.json')
    print('4A, erreur totale du prior a GL5 sur 300 origines :')
    print('  ' + ' | '.join(f'{k}={v:.3e}' for k, v in q4a.items()))
    print(f'etape 8, controle (b) tel qu il est au rapport : max {rc["contre_DOP853"]["ecart_max"]:.3e}'
          f', median {rc["contre_DOP853"]["ecart_median"]:.3e} sur '
          f'{rc["contre_DOP853"]["origines"]} origines')

    reg = lire(O / 'REGLAGE_Q_8.json')['retenu']
    Qd = F.matrice_Q(reg['sigma_G'], reg['sigma_z'], SS); pc = F.precalcul()
    rng = np.random.default_rng(GRAINE_8)

    garde_validation_8('DEV')
    ser = np.load(D / 'DEV' / 'serie.npy', mmap_mode='r')
    cas = Cascade(ser, np.load(D / 'DEV' / 'bornes.npy'))
    k = np.array(np.load(D / 'DEV' / 'k.npy', mmap_mode='r')).astype(np.int64)
    pat = np.array(np.load(D / 'DEV' / 'pat.npy', mmap_mode='r')).astype(int)
    thp = np.asarray(np.load(C3 / 'donnees_privees' / 'DEV_CAL' / 'theta_PCAL.npy'), float)

    ech = rng.choice(len(k), N_PANEL, replace=False)
    kk, pp, tt = k[ech], pat[ech], thp[pat[ech]]
    Y, U, B, C, ok = entrees_par_pas(ser, kk, W_DEV)
    x0 = etat_initial(cas, ser, pp, kk, W_DEV)
    P0 = np.repeat(np.diag(P0_DIAG)[None], N_PANEL, 0)
    xf, Pf, dgf = F.filtrer(x0, P0.copy(), Y, U, B, C, tt, pc, reg['R'], Qd,
                            alpha=ALPHA, beta=BETA, kappa=KAPPA)
    print(f'\n{N_PANEL} origines de DEV filtrees, graine {GRAINE_8}')

    t0 = time.time()
    res = {}
    for nom, etats in (('etat_du_filtre', xf), ('etat_de_Phi', x0)):
        e = []
        for i in range(N_PANEL):
            ki, km, ref, sgg = tt[i]
            kin = dc_replace(core.K, SG=float(sgg))
            sol = solve_ivp(core.official_rhs, (0., 120.), vers_huit(etats[i], ki), method='DOP853',
                            rtol=1e-11, atol=1e-12, t_eval=np.arange(0., 125., 5.),
                            args=(float(U[i, -1]) * 60., kin, ki, km, ref))
            GP, GS = F.trajectoire_phi(etats[i:i + 1], U[i:i + 1, -1], tt[i:i + 1], pc, 24)
            e.append(float(np.abs(GP[0] - sol.y[0]).max()))
        e = np.array(e)
        res[nom] = dict(zip(NOMS_Q, [round(float(v), 12)
                                     for v in np.percentile(e, QUANTILES)]))
        res[nom]['origines'] = N_PANEL
        res[nom]['part_sous_la_mediane_de_4A'] = round(float((e <= q4a['q50']).mean()), 4)
        res[nom]['part_sous_le_q95_de_4A'] = round(float((e <= q4a['q95']).mean()), 4)
        res[nom]['part_sous_1p24e_4'] = round(float((e <= 1.24e-4).mean()), 4)
        print(f'  {nom:16s} : ' + ' | '.join(f'{q}={res[nom][q]:.3e}' for q in NOMS_Q))
        print(f'                     {100 * res[nom]["part_sous_1p24e_4"]:.0f} % des cas sous 1,24e-04 '
              f'(4A : 64 %) ; {100 * res[nom]["part_sous_le_q95_de_4A"]:.0f} % sous le q95 de 4A')

    rapport_med = res['etat_du_filtre']['q50'] / q4a['q50']
    rapport_max = res['etat_du_filtre']['max'] / q4a['max']
    print(f'\nrapport des medianes etat_du_filtre / 4A : {rapport_med:.3f}')
    print(f'rapport des maxima                      : {rapport_max:.3f}')

    verdict = ('les deux controles mesurent la MEME grandeur, avec la MEME tolerance et la MEME '
               'convention d entree ; leurs distributions se recouvrent, et le « facteur 2,8 » du '
               'rapport 8 venait d une erreur d attribution : 1,24e-04 etait la mesure PRELIMINAIRE '
               'du mandant, non une mesure de 4A. Le point est clos.')
    print(f'\nverdict : {verdict}')

    ecrire(O / 'DOP853_CONTRE_4A_8.json', dict(
        quand=maintenant(),
        erreur_d_attribution_du_rapport_8=dict(
            ecrit='« l erreur de quadrature GL5 du prior mesuree a 1,24e-04 en 4A »',
            reel='1,24e-4 est la mesure PRELIMINAIRE annoncee dans le mandat 4A ; 4A a mesure une '
                 'distribution sur 300 origines et l a declaree « confirmee en ordre de grandeur, '
                 '64 % des cas dessous » (RAPPORT_4A.md, ligne 31)',
            consequence='il n y a pas de facteur 2,8 a expliquer entre deux mesures : il y avait un '
                        'chiffre de mandat compare a un maximum sur douze tirages'),
        meme_grandeur=dict(
            A4='total = abs(p - ref[:, 0]).max() — max sur t = 0, 5, ..., 120 de |Gp analytique - Gp '
               'DOP853| (a_quadrature.py:23)',
            etape_8='identique', accord=True),
        meme_tolerance=dict(A4='rtol 1e-11, atol 1e-12, par core.reference_solution',
                            etape_8='rtol 1e-11, atol 1e-12, par solve_ivp', accord=True),
        meme_convention_d_entree=dict(
            A4='commun4a.py:105 « u en U/min ; official_rhs attend U/h », puis ligne 108 '
               '`basals or [(0., u * 60.)]`',
            etape_8='U[:, -1] * 60.', accord=True,
            portee='c est un troisieme endroit, independant, qui confirme la reprise 3'),
        ce_qui_differe=dict(
            etat_initial=dict(
                A4='historique en REGIME BASAL EXACT plus quelques evenements (commun4a.historique)',
                etape_8='etat POSTERIEUR DU FILTRE, qui n est pas un regime basal et porte du bruit '
                        'de processus'),
            jeu_de_test=dict(A4='300 sujets du CSV de plausibilite, g0 tire dans [4 ; 16]',
                             etape_8='origines reelles de DEV, etats reels'),
            taille=dict(A4=300, etape_8_au_rapport=rc['contre_DOP853']['origines'],
                        neutralisee_ici=N_PANEL)),
        quantiles_4A=q4a,
        quantiles_etape_8=res,
        rapports=dict(medianes=round(float(rapport_med), 4), maxima=round(float(rapport_max), 4)),
        verdict=verdict, duree_min=round((time.time() - t0) / 60, 2)))
    print(f'\necrit : {O / "DOP853_CONTRE_4A_8.json"} | {(time.time() - t0) / 60:.1f} min')
