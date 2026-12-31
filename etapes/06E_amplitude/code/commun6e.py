"""Chemins et outils de l'etape 6E. L'etape 6E N'ECRIT QUE sous T1D_V6_ETAPE_6E.

Tout le reste est ouvert en LECTURE SEULE : etape 5 (series), 6C (reseaux geles, MARD par sujet),
6B (prior contraint), 6D (mesures de forme), 3A/3B/3C (decoupage, population, calibrations).

VALIDATION a ete ouverte en 6C. Elle sert ici A UNE SEULE CHOSE, declaree : evaluer l'alpha* choisi
sur DEV. Elle ne porte aucun verdict. DEV porte le diagnostic.

Rien de cette etape n'est preenregistre : les deux tests sont EXPLORATOIRES et ne concluent pas.

ORDRE DES ETATS DE CASCADE — a lire avant tout usage de `z`.
Les mandats decrivent l'etat comme x = (Gp, X, I, S1, S2, Q1, Q2, Gs). Ce n'est PAS l'ordre du
vecteur de cascade manipule par le code. `v3_core.cascade_matrix` construit la matrice 6x6 sur
  (S1, S2, I, X, Q1, Q2)
  index 0 : S1, qui recoit le bolus (cascade_scan : Z[i,0] += B[i]) et le basal (operators : M[0,6]=1)
  index 1 : S2    A[1,0]=1/tauI, A[1,1]=-1/tauI
  index 2 : I     A[2,1]=1/tauI, A[2,2]=-ke
  index 3 : X     A[3,2]=p2,     A[3,3]=-p2
  index 4 : Q1, qui recoit les glucides (Z[i,4] += nu*D[i])
  index 5 : Q2    A[5,4]=1/tauG, A[5,5]=-1/tauG
et `v5.quadrature_components` lit bien l'action insulinique en ligne 3 (`m[3]`) et Q2 en ligne 5
(`m[5]`). `c_series.cascade5` (etape 5) ecrit `z` dans ce meme ordre. Donc :
  z[:, 0:4] = (S1, S2, I, X) : les etats D'INSULINE
  z[:, 4:6] = (Q1, Q2)       : les etats de REPAS
et « l'etat X de z » du mandat est z[:, 3], pas z[:, 0].
"""
import os
from commun6c import *                      # chemins de lecture, verrous, H, HK, LONG, BRAS, NT, W...
from commun6c import O as O6C, S as S6C, M as M6C, P as P6C
from commun6d import O6 as O6D, GRAINES_DIAG, patients, serie, bornes, evenements, index

O6 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6E'))
S6 = O6 / 'sorties'
for _d in (O6, S6):
    _d.mkdir(parents=True, exist_ok=True)

# --- indices des etats de cascade dans z, etablis ci-dessus ------------------------------------
# PRECISION D'ECHELLE, etablie par le controle (a) de z_recalcul6e.py contre DOP853 : le vecteur de
# cascade n'est pas l'etat officiel, il en est une version mise a l'echelle,
#     z = (S1, S2, I, X / kappa_I, Q1 / Ag, Q2 / Ag)   avec Ag = 0,85,
# parce que `official_rhs` porte le gain dans l'etat (dX/dt = -p2*X + p2*kappa_I*I) tandis que
# `cascade_matrix` le laisse dehors et que `coefficients` le remet en formant le taux (ki*left).
# Consequence pour la stratification : z[:, 3] est X / kappa_I, et kappa_I varie d'un sujet a
# l'autre. Des terciles GLOBAUX de z[:, 3] melangent donc deux echelles. Des terciles PAR SUJET n'ont
# pas ce defaut : kappa_I est constant dans un sujet, donc les terciles par sujet de z[:, 3] sont
# exactement ceux de l'action insulinique X. C'est la stratification principale du test B.
Z_INSULINE = (0, 1, 2, 3)        # S1, S2, I, X / kappa_I
Z_REPAS = (4, 5)                 # Q1 / Ag, Q2 / Ag
Z_X = 3                          # l'action insulinique, a kappa_I pres

ALPHAS = np.round(np.arange(0., 1.5 + 1e-9, .05), 2)     # grille du mandat : 0 a 1,5 par pas de 0,05
BLOC = 100000                    # taille des blocs de calcul du prior, comme modeles6c.Jeu
HAUSSE = 3.0                     # mmol/L : seuil de « hausse observee » du croisement du test B


def ecrire_csv(T, nom):
    f = O6 / nom
    T.to_csv(f, index=False, encoding='utf-8-sig')
    return f


def variables(part, quoi=('z', 'u', 'gp0', 'y', 'g0', 'pat')):
    """Les variables aux origines RETENUES, en lecture seule, sans GPU et sans toucher a la serie."""
    garde_validation_6c(part)
    ret = np.load(D / part / 'retenu.npy')
    r = {}
    for q in quoi:
        a = np.load(D / part / f'{q}.npy', mmap_mode='r')
        r[q] = np.array(a[ret])
    return r


def prior_nu(z, u, gp0, g0, th, A, rho, physique):
    """Sortie du prior nu aux 7 horizons : (n, 7). Facteur de correction 1, soit z_reseau = 0.

    `physique` est passee en argument pour que ce soit EXACTEMENT modeles6c.physique qui calcule,
    sans copie ni reecriture. A et rho viennent de v5.sensor_matrix(K.tauC).

    DEUX ANCRAGES DIFFERENTS, a ne pas confondre. `physique` construit l'etat
    x = column_stack((gp0, z, gp0)), donc la deuxieme sortie de `v5.prior_and_sensor` ancre le
    capteur sur gp0. Mais le reseau, lui, calcule `(gp @ A + g0 * rho)[:, HK-1]` avec g0 la mesure
    du capteur a l'origine (`Reseau.forward`, modeles6c.py:77), et la mesure complementaire de 6D
    reprend ce meme g0. C'est donc g0 qu'il faut ici : c'est la sortie que le reseau recoit comme
    point de depart. La verification de continuite avec 6D de `b_balayage6e.py` est ce qui a fait
    apparaitre la difference.
    """
    Ah = np.ascontiguousarray(A[:, HK - 1])              # (25, 7)
    rh = rho[HK - 1]                                     # (7,)
    n = len(gp0); out = np.empty((n, 7), float)
    for a in range(0, n, BLOC):
        j = slice(a, a + BLOC)
        _, pr = physique(z[j], u[j], gp0[j], th[j])
        out[j] = pr @ Ah + g0[j][:, None] * rh
    return out


def mard_sujets(ard, pat, ns):
    """MARD en % par sujet, pour un horizon. NaN si le sujet n'a aucune origine dans la strate."""
    som = np.bincount(pat, ard, ns); nb = np.bincount(pat, None, ns)
    with np.errstate(all='ignore'):
        return np.where(nb > 0, 100 * som / np.maximum(nb, 1), np.nan), nb


def mard_moyenne(pred, y, pat, ns):
    """(7,) MARD par sujet moyennee sur les sujets, convention de 6C, et (7,) MARD groupee sur les
    origines, convention de la mesure complementaire de 6D. Les deux sont rapportees."""
    par_sujet = np.empty(7); groupee = np.empty(7)
    for j in range(7):
        ard = np.abs(pred[:, j] - y[:, j]) / y[:, j]
        m, _ = mard_sujets(ard, pat, ns)
        par_sujet[j] = np.nanmean(m); groupee[j] = 100 * ard.mean()
    return par_sujet, groupee
