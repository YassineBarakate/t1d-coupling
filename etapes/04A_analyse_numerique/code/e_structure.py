"""(e) Positivite, ancrage, encadrement : 400 jeux de parametres x 1000 etats, graine fixe.

Domaine 1 : parametres dans l'enveloppe des 910 sujets du CSV. Domaine 2 : toute la boite des bornes de P5.
On releve aussi si le plancher 1e-20 de ode_prior est atteint, et l'effet sur la solution (comparaison a la
recurrence directe de v5_final.prior_and_sensor, algebriquement identique et sans plancher).
"""
from commun4a import *
import torch
import v5_final as v5

if __name__ == '__main__':
    d = sujets(); rng = np.random.default_rng(GRAINE + 5); out = {}
    BO = np.array([[1e-4, 1], [1e-4, .3], [2., 60.], [.002, .04]])
    EN = np.array([[d[c].min(), d[c].max()] for c in NOMS])
    M = 1000
    for dom, bb in (('enveloppe_CSV', EN), ('boite_P5', BO)):
        r = dict(tirages=0, gp_min=np.inf, gp_non_positifs=0, gp_non_finis=0, ancrage_inexact_f64=0, ancrage_inexact_f32=0,
                 gs_min=np.inf, corr_non_positifs=0, plancher_atteint=0, somme_a_max=0., ecart_recurrence_max=0.,
                 ecart_recurrence_hors_plancher=0., coef_a_min=np.inf, coef_c_min=np.inf)
        for _ in range(400):
            th = np.exp(rng.uniform(*np.log(bb).T)); k = replace(K, SG=th[3], tauC=rng.uniform(5, 20))
            z = rng.uniform(0, 1, (M, 6)) * np.array([20, 20, 5, 3, 1000, 1000.]); u = rng.uniform(0, .1, M)
            g0 = rng.uniform(.1, 30, M)
            q = factors(z, u, k, th[:3], 24, 5); p = ode_prior64(g0, q); p32 = ode_prior(g0, q)
            rec = v5.prior_and_sensor(np.column_stack((g0, z, g0)), q, k.tauC)[0]
            sa = q[:, :, :2].sum(2).sum(1); pl = np.exp(-sa) < 1e-20
            w = rng.normal(0, 3, (M, 24)); fac = np.exp(1.2 * np.tanh(w))
            gp = np.c_[p[:, 0], p[:, 1:] * fac]; A, rho = sensor_matrix(k, 24); gs = gp @ A + g0[:, None] * rho
            e = abs(p - rec).max(1)
            r['tirages'] += M; r['gp_min'] = min(r['gp_min'], p.min(), p32.min()); r['gp_non_positifs'] += int((p <= 0).sum() + (p32 <= 0).sum())
            r['gp_non_finis'] += int((~np.isfinite(p)).sum()); r['ancrage_inexact_f64'] += int((p[:, 0] != g0).sum())
            r['ancrage_inexact_f32'] += int((p32[:, 0] != g0.astype(np.float32)).sum())
            r['gs_min'] = min(r['gs_min'], gs.min()); r['corr_non_positifs'] += int((gp <= 0).sum())
            r['plancher_atteint'] += int(pl.sum()); r['somme_a_max'] = max(r['somme_a_max'], sa.max())
            r['ecart_recurrence_max'] = max(r['ecart_recurrence_max'], e.max())
            if (~pl).any(): r['ecart_recurrence_hors_plancher'] = max(r['ecart_recurrence_hors_plancher'], e[~pl].max())
            r['coef_a_min'] = min(r['coef_a_min'], q[..., :2].min()); r['coef_c_min'] = min(r['coef_c_min'], q[..., 2].min())
        out[dom] = r
    # plancher sur etats plausibles : panel de 300 sujets, historiques realistes
    pa = panel(300)
    sm = [factors(s['z'][None], np.array([s['u']]), s['k'], s['theta'])[0, :, :2].sum() for s in pa]
    out['panel_realiste'] = dict(somme_a_max=float(max(sm)), seuil_plancher=float(-np.log(1e-20)))
    # encadrement
    z = np.r_[rng.normal(0, 5, 4_000_000), np.linspace(-60, 60, 1_000_001), [0, 1e300, -1e300]]
    lo, hi = np.exp(-1.2), np.exp(1.2); v = np.exp(1.2 * np.tanh(z))
    t = torch.exp(1.2 * torch.tanh(torch.as_tensor(z, dtype=torch.float32)))
    l32, h32 = (float(torch.exp(torch.tensor(q, dtype=torch.float32))) for q in (-1.2, 1.2))
    out['encadrement'] = dict(n=len(z), bornes=[lo, hi], f64=dict(min=v.min(), max=v.max(), hors=int(((v < lo) | (v > hi)).sum()),
                              egalites=int(((v == lo) | (v == hi)).sum())),
                              f32=dict(min=float(t.min()), max=float(t.max()), bornes=[l32, h32], hors=int(((t < l32) | (t > h32)).sum()),
                                       depassement_bornes_reelles=[float(lo - float(t.min())), float(float(t.max()) - hi)],
                                       egalites=int(((t == l32) | (t == h32)).sum())), valeur_en_0=float(np.exp(1.2 * np.tanh(0.))))
    ecrire('E_STRUCTURE.json', out); print(json.dumps(out, indent=1, default=float))
