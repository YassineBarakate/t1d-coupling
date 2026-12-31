"""Correctifs proposes pour ode_prior (physics_g3.py) : meme signature, meme sortie, sans plancher.

ode_prior calcule Gp_j = cs_j (g0 + somme d_i/cs_i) avec cs = max(cumprod(exp(-a)), 1e-20). Des que le produit
cumule passe sous 1e-20, cs devient constant : le facteur d'amortissement vaut alors 1 au lieu de exp(-a_j), et
chaque pas AJOUTE d_j sans amortir le passe.
"""
import numpy as np


def ode_prior_recurrence(anchor, q, dtype=np.float32):
    """Correctif recommande : recurrence directe, celle de v5_final.prior_and_sensor."""
    a = q[:, :, :2].sum(2); src = q[:, :, 2]
    out = np.empty((len(a), a.shape[1] + 1)); out[:, 0] = anchor
    for j in range(a.shape[1]):
        out[:, j + 1] = np.exp(-a[:, j]) * out[:, j] - np.expm1(-a[:, j]) * src[:, j] / a[:, j]
    return out.astype(dtype)


def ode_prior_log(anchor, q, dtype=np.float32):
    """Variante en logarithme : log Gp_{j+1} = logaddexp(log Gp_j - a_j, log(1-exp(-a_j)) + log(c_j/a_j))."""
    a = q[:, :, :2].sum(2)
    with np.errstate(divide='ignore'):
        ls = np.log(-np.expm1(-a)) + np.log(q[:, :, 2] / a); l = np.log(np.asarray(anchor, float))
    out = np.empty((len(a), a.shape[1] + 1)); out[:, 0] = anchor
    for j in range(a.shape[1]):
        l = np.logaddexp(l - a[:, j], ls[:, j]); out[:, j + 1] = np.exp(l)
    return out.astype(dtype)
