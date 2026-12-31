"""(2) Plancher 1e-20 de ode_prior : domaine d'activation, effet, correctif, non-regression."""
from calib4b import *
from prior_corrige import ode_prior_recurrence as rec, ode_prior_log as logp
SEUIL = -np.log(1e-20)


def aire(k, age, T=120.):
    """Integrale de x(t)/kappa_I sur [age ; age+T] pour 1 U injectee a t=0, cascades vides : exacte par exponentielle augmentee."""
    Ac = core.cascade_matrix(k); M = np.zeros((7, 7)); M[:6, :6] = Ac; M[6, 3] = 1.
    z = np.r_[expm(Ac * age) @ np.r_[1., np.zeros(5)], 0.]; return float((expm(M * T) @ z)[6])


if __name__ == '__main__':
    out = dict(seuil_somme=SEUIL); d = sujets(); ages = np.arange(0, 241, 1.)
    ar = np.array([aire(K, a) for a in ages]); a0, amax, agm = ar[0], ar.max(), float(ages[ar.argmax()])
    ub = float(d.basal_median_U_par_min.max()); L = []
    for nom, kI in (('mediane du CSV', d.kappa_I.median()), ('95e centile du CSV', d.kappa_I.quantile(.95)), ('maximum du CSV', d.kappa_I.max()), ('0,3', .3), ('borne haute de P5', 1.)):
        for sg in (.002, .04):
            reste = SEUIL - 120 * sg
            L.append(dict(kappa_I=float(kI), nom=nom, SG=sg, dose_a_t0=reste / (kI * a0), dose_au_pire_moment=reste / (kI * amax),
                          basal_seul_U_h=reste / 120 * K.ke / kI * 60, taux_moyen_requis=SEUIL / 120))
    out.update(aire_1U_t0=a0, aire_1U_max=amax, age_du_max=agm, domaine=L)
    # part de la marge consommee par les origines reelles de calibration (TRAIN_CAL, DEV_CAL ; VALIDATION fermee)
    M = []
    for r in d[d.partition != 'VALIDATION'].itertuples():
        s = Sujet(r.partition, int(r.indice)); q = v5.coefficients(s.comp, np.array([r.kappa_I, r.kappa_M, r.Gref]), r.SG)
        so = q[..., :2].sum(2).sum(1); pr = ode_prior64(s.x[:, 0], q)
        M.append((so.max(), len(so), abs(pr - rec(s.x[:, 0], q, float)).max(), abs(pr - logp(s.x[:, 0], q, float)).max(),
                  int((ode_prior(s.x[:, 0], q) != rec(s.x[:, 0], q)).sum()), pr.size))
    M = np.array(M)
    out['origines_reelles'] = dict(sujets=len(M), origines=int(M[:, 1].sum()), somme_max=M[:, 0].max(), somme_max_q50_q99=np.percentile(M[:, 0], [50, 99]),
                                   ecart_recurrence=M[:, 2].max(), ecart_log=M[:, 3].max(), float32_differents=int(M[:, 4].sum()), valeurs=int(M[:, 5].sum()))
    # non-regression et effet : tirages de 4A(e), dans l'enveloppe du CSV et dans toute la boite P5
    rng = np.random.default_rng(GRAINE + 30); EN = np.array([[d[c].min(), d[c].max()] for c in NOMS]); H_ = []
    for dom, bb in (('enveloppe_CSV', EN), ('boite_P5', B)):
        r = dict(etats=0, actifs=0, inactif_ecart_rec=0., inactif_ecart_log=0., inactif_f32_differents=0, inactif_f32_valeurs=0, inactif_f32_ecart_rel=0.,
                 actif_ecart_max=0., avant_activation_ecart=0., rec_contre_log=0.)
        for _ in range(400):
            th = np.exp(rng.uniform(*np.log(bb).T)); k = replace(K, SG=th[3])
            z = rng.uniform(0, 1, (1000, 6)) * np.array([20, 20, 5, 3, 1000, 1000.]); u = rng.uniform(0, .1, 1000); g0 = rng.uniform(.1, 30, 1000)
            q = factors(z, u, k, th[:3], 24, 5); o = ode_prior64(g0, q); a, b = rec(g0, q, float), logp(g0, q, float)
            cs = np.cumsum(q[:, :, :2].sum(2), 1); act = cs[:, -1] > SEUIL; i = ~act; e = abs(o - a)
            r['etats'] += 1000; r['actifs'] += int(act.sum()); r['rec_contre_log'] = max(r['rec_contre_log'], abs(a - b).max())
            if i.any():
                f, g = ode_prior(g0[i], q[i]), rec(g0[i], q[i])
                r['inactif_ecart_rec'] = max(r['inactif_ecart_rec'], e[i].max()); r['inactif_ecart_log'] = max(r['inactif_ecart_log'], abs(o - b)[i].max())
                r['inactif_f32_differents'] += int((f != g).sum()); r['inactif_f32_valeurs'] += f.size; r['inactif_f32_ecart_rel'] = max(r['inactif_f32_ecart_rel'], float(abs(f / g - 1).max()))
            if act.any():
                r['actif_ecart_max'] = max(r['actif_ecart_max'], e[act].max()); m = np.c_[np.ones(len(cs), bool), cs <= SEUIL][act]
                r['avant_activation_ecart'] = max(r['avant_activation_ecart'], e[act][m].max())
                if len(H_) < 4000: H_ += list(zip(cs[act][::25, -1], e[act].max(1)[::25]))
        out[dom] = r
    # la ou le plancher agit : original et correctif contre DOP853
    ex = []; T = np.arange(0, 125, 5.); trace = None
    for kI, dose in ((.117, 60.), (.3, 20.), (.3, 40.), (1., 8.), (1., 15.), (1., 30.)):
        k = replace(K, SG=.01); th = np.array([kI, .03, 8.]); z = historique(k, .015, [(60., dose, 60.)]); u = np.array([.015])
        R = reference(T, 9., z, .015, th, k)[:, 0]; q = factors(z[None], u, k, th, 24, 5); cs = np.cumsum(q[0, :, :2].sum(1))
        o, c = ode_prior64(np.array([9.]), q)[0], rec(np.array([9.]), q, float)[0]; j = np.flatnonzero(cs > SEUIL)
        ex.append(dict(kappa_I=kI, dose=dose, somme=cs[-1], activation_min=float(5 * (j[0] + 1)) if len(j) else None, original=abs(o - R).max(), corrige=abs(c - R).max(), Gp_120_ref=R[-1], Gp_120_original=o[-1], Gp_120_corrige=c[-1]))
        if (kI, dose) == (1., 15.): trace = (R, o, c)
    out['contre_DOP853'] = ex
    # usage homogene (bras.py des etapes 1-2 : ancre 1, source 0)
    q = np.zeros((1, 24, 3)); q[0, :, 0] = q[0, :, 1] = 1.5
    out['usage_homogene'] = dict(original=float(ode_prior64(np.ones(1), q)[0, -1]), corrige=float(rec(np.ones(1), q, float)[0, -1]), exact=float(np.exp(-72.)), log=float(logp(np.ones(1), q, float)[0, -1]))
    ecrire('P2_PLANCHER.json', out); print(json.dumps(out, indent=1, default=lambda o: o.tolist()))
    plt = style(); fig, ax = plt.subplots(1, 2, figsize=(8.4, 3.3)); H_ = np.array(H_)
    ax[0].semilogy(H_[:, 0], H_[:, 1], '.', ms=2.5, alpha=.4); ax[0].axvline(SEUIL, color='k', ls='--', lw=.9); ax[0].set_xlabel('somme des a + b sur 120 min'); ax[0].set_ylabel("écart d'ode_prior au correctif (mmol/L)"); ax[0].set_title('États où le plancher agit')
    for y, l, m in zip(trace, ('DOP853', 'ode_prior', 'correctif'), ('k-', 'o--', 'x')): ax[1].plot(T, y, m, ms=5, lw=1.2, label=l)
    ax[1].set_xlabel('temps (min)'); ax[1].set_ylabel('Gp (mmol/L)'); ax[1].legend(fontsize=7, frameon=False); ax[1].set_title('kappa_I = 1, 15 U injectées à -60 min'); fig.tight_layout(); fig.savefig(FIG / 'p2_plancher.png')
