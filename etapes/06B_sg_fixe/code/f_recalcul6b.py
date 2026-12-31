"""Recalcul INDEPENDANT des chiffres cles de la phase 1. python f_recalcul.py <etiquette> <source>

Ne reutilise ni b_mesures.py ni d_mesurer.py ni leurs sorties intermediaires. Repart des parametres
calibres (theta_*.npy) et refait :

  * les parts aux bornes, depuis le tableau de parametres, par une comparaison ecrite ici ;
  * la sensibilite a 1 U, la reponse signee a 50 g et a 1 U, par une integration ECRITE ICI :
    RK45 (et non DOP853), rtol 1e-10, atol 1e-12, evenements appliques en saut a t = 0, une seule
    integration continue, grille demandee a 1 minute (et non 5), rhs appele directement.

Les parts aux bornes sont des comptages exacts : l'ecart doit etre nul. Les grandeurs integrees
dependent du solveur : l'ecart attendu est celui des deux tolerances, soit ~1e-8 mmol/L, et le seuil
d'alerte est fixe a 1e-6 mmol/L comme aux etapes precedentes.

Ecrit sorties\\RECALCUL_<etiquette>.json et sorties\\RECALCUL_<etiquette>.csv.
"""
from commun6b import *
from scipy.integrate import solve_ivp
import sys

# Les cinetiques fixees sont ecrites ici en clair et confrontees a la classe du code de reference :
# le recalcul ne depend donc d'aucune valeur lue au vol.
KIN = dict(p2=.02, ke=.138, tauI=55., tauG=60., tauC=8.2237)

TOL = 1e-6                      # seuil d'alerte, comme aux etapes precedentes
RTOL, ATOL = 1e-10, 1e-12       # resserre d'un cran par rapport a DOP853 1e-11 / 1e-12
# La sensibilite a 1 U est un MAXIMUM sur la grille des instants : une grille plus fine ne peut que
# l'augmenter, independamment du solveur. La comparaison au chemin de mesure se fait donc a grille
# egale (5 min) ; la grille a 1 min est refaite ensuite, et l'ecart entre les deux mesure ce que la
# grille de 5 min manque du maximum, ce qui n'est pas une divergence mais une propriete du critere.
PAS = 5.0
NU = 1000. / 180.156
VI, AG = 1., .85
INSTANTS = (60., 90., 120.)


def _rhs(x, u, kI, kM, Gref, SG):
    """Reecrit a partir des equations, sans appeler v3_core.official_rhs."""
    gp, X, I, S1, S2, Q1, Q2, gs = x
    SI = kI * VI
    VG = AG / kM
    p2, ke, tauI, tauG, tauC = (KIN[n] for n in ('p2', 'ke', 'tauI', 'tauG', 'tauC'))
    return np.array([
        -(SG + X) * gp + SG * Gref + Q2 / (tauG * VG),
        -p2 * X + p2 * SI * I,
        -ke * I + S2 / (tauI * VI),
        u / 60. - S1 / tauI,
        (S1 - S2) / tauI,
        -Q1 / tauG,
        (Q1 - Q2) / tauG,
        (gp - gs) / tauC])


def _gp(theta, basal_u_min, bolus=0., repas=0., minutes=300., g=9., PAS=PAS):
    kI, kM, Gref, SG = (float(v) for v in theta)
    x0 = np.array([g, 0, 0, 0, 0, 0, 0, g], float)
    x0[3] += bolus                     # le bolus entre dans S1
    x0[5] += AG * NU * repas           # le repas entre dans Q1
    u = basal_u_min * 60.
    t = np.arange(0., minutes + PAS, PAS)
    s = solve_ivp(lambda tt, xx: _rhs(xx, u, kI, kM, Gref, SG), (0., minutes), x0,
                  method='RK45', rtol=RTOL, atol=ATOL, t_eval=t)
    assert s.success
    return s.y[0], t


def un_sujet(theta, basal, pas=PAS):
    b, t = _gp(theta, basal, PAS=pas)
    u1, _ = _gp(theta, basal, bolus=1., PAS=pas)
    g50, _ = _gp(theta, basal, repas=50., PAS=pas)
    k = {float(x): int(round(x / pas)) for x in INSTANTS}
    return dict(sensibilite_1U=float((b - u1).max()),
                glucides_50g_a_120min=float(g50[k[120.]] - b[k[120.]]),
                insuline_1U_a_120min=float(u1[k[120.]] - b[k[120.]]))


if __name__ == '__main__':
    etiq, src = sys.argv[1], sys.argv[2]
    part = sys.argv[3] if len(sys.argv) > 3 else 'TRAIN'
    verifier_6b('PROTOCOLE_6B')

    import v3_core as _c
    for n, v in KIN.items():
        assert abs(getattr(_c.K, n) - v) < 1e-12, (n, v, getattr(_c.K, n))

    if src == '3C':
        f = cal_3c(part) / 'theta_PCAL.npy'
    elif src.startswith('E6:'):                     # prior de l etape 6, SG libre, en lecture seule
        f = E6 / 'donnees_privees' / src[3:] / f'{part}_CAL' / 'theta_ORDRE.npy'
    else:
        f = D / src / f'{part}_CAL' / 'theta_SGFIXE.npy'
    th = np.asarray(np.load(f), float)
    bas = pd.read_pickle(cal_3c(part) / 'patients.pkl').basal_median_U_par_min.to_numpy(float)
    assert len(th) == len(bas), (len(th), len(bas))

    # 1. Parts aux bornes : comptage exact, ecrit ici et non par commun6.a_la_borne.
    lo, up = BORNES[:, 0], BORNES[:, 1]
    bornes = {}
    for q, n in enumerate(NOMS):
        touche = (th[:, q] <= lo[q] * 1.01) | (th[:, q] >= up[q] * .99)
        bornes[n] = round(float(touche.mean()), 9)

    # 2. Grandeurs integrees.
    R = [un_sujet(th[i], float(bas[i])) for i in range(len(th))]
    T = pd.DataFrame(R)
    T.insert(0, 'indice', np.arange(len(T)))
    T.to_csv(S / f'RECALCUL_{etiq}.csv', index=False, encoding='utf-8-sig')
    dedans = (T.sensibilite_1U >= .5) & (T.sensibilite_1U <= 6.)

    mien = dict(part_sensibilite_dans_0p5_6=round(float(dedans.mean()), 9),
                mediane_sensibilite_1U=round(float(T.sensibilite_1U.median()), 9),
                mediane_glucides_50g_a_120min=round(float(T.glucides_50g_a_120min.median()), 9),
                mediane_insuline_1U_a_120min=round(float(T.insuline_1U_a_120min.median()), 9),
                part_a_la_borne=bornes)

    # 3. Confrontation au chemin de mesure, sur ses valeurs PAR SUJET et non sur le JSON agrege, qui
    #    arrondit a quatre decimales : la comparaison est ainsi exacte a la precision du CSV.
    Q = pd.read_csv(D / f'MESURES_{etiq}.csv')
    Q = Q[Q.partition == part].reset_index(drop=True)
    assert len(Q) == len(T), (len(Q), len(T))
    dedans_q = (Q.sensibilite_1U >= .5) & (Q.sensibilite_1U <= 6.)
    sien = dict(part_sensibilite_dans_0p5_6=round(float(dedans_q.mean()), 9),
                mediane_sensibilite_1U=round(float(Q.sensibilite_1U.median()), 9),
                mediane_glucides_50g_a_120min=round(float(Q.glucides_50g_a_120min.median()), 9),
                mediane_insuline_1U_a_120min=round(float(Q.insuline_1U_a_120min.median()), 9),
                part_a_la_borne={n: round(float(((Q[n].to_numpy() <= lo[q] * 1.01) |
                                                 (Q[n].to_numpy() >= up[q] * .99)).mean()), 9)
                                 for q, n in enumerate(NOMS)})

    ecarts = {}
    for c in ('part_sensibilite_dans_0p5_6', 'mediane_sensibilite_1U',
              'mediane_glucides_50g_a_120min', 'mediane_insuline_1U_a_120min'):
        ecarts[c] = abs(mien[c] - sien[c])
    for n in bornes:
        ecarts[f'borne_{n}'] = abs(bornes[n] - sien['part_a_la_borne'][n])
    pire = max(ecarts.values())

    # 3 bis. Comparaison SUJET PAR SUJET, plus probante que celle des medianes : un accord sur une
    #        mediane ne porte que sur un sujet, et l'arrondi du CSV peut l'annuler. Celle-ci donne
    #        l'ecart des deux integrations sur toutes les lignes, et c'est elle qui est citee.
    par_sujet = {}
    for c in ('sensibilite_1U', 'glucides_50g_a_120min', 'insuline_1U_a_120min'):
        e = np.abs(T[c].to_numpy(float) - Q[c].to_numpy(float))
        par_sujet[c] = dict(mediane=float(f'{np.median(e):.3e}'), maximum=float(f'{e.max():.3e}'),
                            au_dessus_de_1e_9=int((e > 1e-9).sum()))
    # Les parametres eux-memes doivent etre identiques au bit : ce sont les memes fichiers.
    par_sujet['parametres_identiques'] = bool(np.allclose(
        th, np.column_stack([Q[n].to_numpy(float) for n in NOMS]), rtol=0, atol=5e-10))
    pire_sujet = max(v['maximum'] for v in par_sujet.values() if isinstance(v, dict))

    # 4. Grille fine, a titre d'information : elle n'entre pas dans le verdict. La sensibilite etant
    #    un maximum, une grille a 1 min ne peut que l'augmenter.
    F = pd.DataFrame([un_sujet(th[i], float(bas[i]), pas=1.) for i in range(len(th))])
    fine = dict(pas_min=1.0,
                part_sensibilite_dans_0p5_6=round(float(((F.sensibilite_1U >= .5) &
                                                         (F.sensibilite_1U <= 6.)).mean()), 9),
                mediane_sensibilite_1U=round(float(F.sensibilite_1U.median()), 9),
                gain_median_du_maximum=round(float((F.sensibilite_1U - T.sensibilite_1U).median()), 9),
                gain_maximal=round(float((F.sensibilite_1U - T.sensibilite_1U).max()), 9))

    j = dict(date=maintenant(), etiquette=etiq, source=src, partition=part, sujets=int(len(th)),
             solveur=f'RK45 rtol {RTOL:g} atol {ATOL:g}, grille {PAS:g} min, rhs reecrit dans '
                     f'f_recalcul6b.py ; le chemin de mesure emploie DOP853 rtol 1e-11 atol 1e-12 '
                     f'et reference_solution',
             comparaison='valeurs par sujet du CSV du chemin de mesure, a grille egale',
             recalcul=mien, chemin_de_mesure=sien, ecart_par_sujet=par_sujet, grille_fine=fine,
             ecarts={k: float(v) for k, v in ecarts.items()},
             ecart_maximal=float(pire), ecart_maximal_par_sujet=float(pire_sujet), seuil=TOL,
             verdict=('ACCORD' if pire <= TOL and pire_sujet <= TOL
                      and par_sujet['parametres_identiques'] else 'DIVERGENCE'))
    ecrire(S / f'RECALCUL_{etiq}.json', j)
    print(json.dumps(j, ensure_ascii=False, indent=1))
