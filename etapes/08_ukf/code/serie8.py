"""Lecture de serie.npy : entrees par pas et cascade deterministe, en numba et avec cache.

POURQUOI CE MODULE EXISTE. La premiere version refaisait la recursion `cascade5` en Python pur, une
fois par sujet ET par longueur de fenetre. Sur 690 sujets de TRAIN dont les series font jusqu'a
plusieurs centaines de milliers de pas, cela depassait l'heure pour un seul balayage, alors que le
filtre lui-meme prend quelques secondes. La recursion est ici compilee par numba — le meme `njit` que
`c_series.cascade5` — et le resultat est garde en cache par sujet, puisque toutes les fenetres
demandent la cascade du MEME sujet.

CONVENTION D'INDICE, etablie en lisant `c_series.canaux` et `c_series.cascade5`, et verifiee par
`b_verifier8.preuve (2)` contre `z.npy` aux origines :
  * serie[t] porte les evenements du pas t-1 : canal 3 = log1p(bolus[t-1]/2),
    canal 4 = log1p(glucides[t-1]/20), canal 5 = basal[t-1] x 12 ;
  * `cascade5` emploie bolus[j], glucides[j] et basal[j] au pas j -> j+1, donc il faut DECALER d'un
    pas : bolus[j] = 2 expm1(serie[j+1, 3]), et de meme pour les deux autres ;
  * Z[j] est l'etat APRES traitement du pas j-1, donc Z[k] est bien l'etat a l'origine k.
"""
import numpy as np
from numba import njit
import v3_core as core

NU = core.NU


@njit(cache=False)
def _cascade(B0, C0, u, Phi, Gam, nu):
    n = len(u); Z = np.zeros((n + 1, 6)); w = np.zeros(6)
    for j in range(n):
        for q in range(6):
            w[q] = Z[j, q]
        w[0] += B0[j]; w[4] += nu * C0[j]
        Z[j + 1] = Phi @ w + Gam * u[j]
    return Z


class Cascade:
    """Cascade deterministe par sujet, calculee une fois, gardee en cache."""

    def __init__(s, ser, bornes, kin=core.K, pas=5.):
        s.ser = ser; s.bornes = np.asarray(bornes)
        s.Phi, s.Gam = core.operators(kin, pas)
        s._c = {}

    def entrees(s, p):
        """(B0, C0, u) du sujet p, deja decales d'un pas, dans la convention de `cascade5`."""
        a, b = int(s.bornes[p]), int(s.bornes[p + 1])
        q = np.asarray(s.ser[a:b, 3:6], np.float64)
        B = 2. * np.expm1(q[:, 0]); C = 20. * np.expm1(q[:, 1]); bk = q[:, 2] / 12.
        B0 = np.empty_like(B); B0[:-1] = B[1:]; B0[-1] = 0.
        C0 = np.empty_like(C); C0[:-1] = C[1:]; C0[-1] = 0.
        u = np.empty_like(bk); u[:-1] = bk[1:] / 5.; u[-1] = 0.
        return np.maximum(B0, 0.), np.maximum(C0, 0.), u

    def Z(s, p):
        p = int(p)
        if p not in s._c:
            B0, C0, u = s.entrees(p)
            s._c[p] = _cascade(B0, C0, u, s.Phi, s.Gam, NU)
        return s._c[p]

    def etats(s, p, k_abs):
        """Les six etats de cascade aux positions ABSOLUES k_abs, pour le sujet p."""
        p = int(p); a = int(s.bornes[p])
        return s.Z(p)[np.asarray(k_abs, np.int64) - a]

    def vide(s):
        s._c.clear()


def entrees_par_pas(ser, k, W):
    """(Y, U, B, C, ok) sur la fenetre [k-W+1 .. k], une ligne par origine.

    Le pas qui aboutit a l'indice t emploie les evenements ranges EN t dans la serie : ce sont ceux du
    pas t-1, c'est-a-dire exactement ceux que `cascade5` applique pour aller de t-1 a t.
    """
    idx = np.asarray(k, np.int64)[:, None] - np.arange(W - 1, -1, -1)[None, :]
    g = np.asarray(ser[:, 0])[idx].astype(float)
    ok = np.asarray(ser[:, 1])[idx] > 0
    Y = np.where(ok, g, np.nan)
    q3 = np.asarray(ser[:, 3])[idx].astype(float)
    q4 = np.asarray(ser[:, 4])[idx].astype(float)
    q5 = np.asarray(ser[:, 5])[idx].astype(float)
    return Y, q5 / 12. / 5., np.maximum(2. * np.expm1(q3), 0.), np.maximum(20. * np.expm1(q4), 0.), ok
