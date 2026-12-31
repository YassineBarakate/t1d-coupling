"""(4) Couverture reelle des intervalles a 95 % de 4A(g). python p4_couverture.py

200 sujets tires au hasard parmi les 773 (TRAIN, DEV). Verite theta0 = optimum de 3C. Memes origines, etats et horizons.
Bruit A (principal) : y* = pred(theta0) + w_b (y - pred(theta0)), w_b = +1 ou -1 par bloc de 24 h (wild bootstrap par blocs) ;
   garde l'amplitude, la correlation entre horizons et la correlation dans la journee de chaque sujet.
Bruit B (controle) : gaussien, relatif a la prediction, composantes jour et origine, covariances 7x7 estimees sur les
   200 sujets et mises a l'echelle de chacun.
y* est ecrete a [2,2 ; 22,2], plage du capteur. Repetition 0 = les 200 jeux demandes ; les suivantes reduisent l'erreur de Monte-Carlo.
Un intervalle couvre theta0_j si Cprof(theta0_j) - Cmin <= seuil : meme test que la lecture du profil, sans tracer le profil.
Cible du biais (bruit A, 5 premieres repetitions) : l'esperance du cout sous w_b = +-1 est la moyenne des couts sur
y+ et y-. Son minimum theta* est la valeur vers laquelle l'estimateur tend. Couvrir theta* mais pas theta0 signale un
biais de l'objectif ; ne pas couvrir theta* signale un intervalle trop etroit.
Aucune glycemie n'est ecrite : seuls sortent des indices anonymes et des indicateurs.
"""
from calib4b import *
from g_profils4a import kappa
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import t as student
REP = {'A': 10, 'B': 5}; N = 200


def pred(s, th): return v5.prior_and_sensor(s.x, v5.coefficients(s.comp, th[:3], th[3]), K.tauC)[1][:, HI]


def covariances(a):
    """Residus relatifs du sujet : echelle, puis moments intra et inter jours des residus normalises."""
    s = Sujet(*a); th = s.optimum()[1]; p = pred(s, th); r = (s.y - p) / p; ec = r.std(0); r = (r - r.mean(0)) / ec
    j = np.unique(s.k // 288, return_inverse=True)[1]; W = np.zeros((7, 7)); m = []; nj = np.bincount(j); d = 0
    for g in range(len(nj)):
        q = r[j == g]; m.append(q.mean(0))
        if len(q) > 1: W += (q - q.mean(0)).T @ (q - q.mean(0)); d += len(q) - 1
    W /= d; Bt = np.cov(np.array(m).T) - W * np.mean(1 / nj)
    return th, ec, W, Bt


def cible(s, th0):
    """theta* : minimum exact de l'esperance du cout sous le bruit A."""
    p0 = pred(s, th0); e = s.y - p0; d = object.__new__(Sujet); d.x = np.r_[s.x, s.x]; d.comp = tuple(np.r_[c, c] for c in s.comp)
    d.y = np.clip(np.r_[p0 + e, p0 - e], 2.2, 22.2); return d.optimum(np.vstack([th0, DEPARTS]))[1]


def un(a):
    rang, part, ind, bruit, rep, th0, ec, LW, LB = a
    rng = np.random.default_rng([GRAINE, 40, rang, rep, ord(bruit)]); s = Sujet(part, ind); p0 = pred(s, th0)
    j = np.unique(s.k // 288, return_inverse=True)[1]; G = j.max() + 1
    if bruit == 'A': y = p0 + rng.choice([-1., 1.], G)[j][:, None] * (s.y - p0)
    else: y = p0 * (1 + ec * (rng.normal(size=(G, 7)) @ LB.T)[j] + ec * (rng.normal(size=p0.shape) @ LW.T))
    ts = cible(s, th0) if bruit == 'A' and rep < 5 else None
    ecr = float(((y < 2.2) | (y > 22.2)).mean()); s.y = np.clip(y, 2.2, 22.2)
    c, th, _ = s.optimum(); act0, act = a_la_borne(th0)[0], a_la_borne(th)[0]; L = []
    c0 = s.ajuste(th0)
    if c0[0] < c: c, th = c0[:2]                       # depart a la verite : garantit que Cmin est bien le minimum
    for i, nom in enumerate(NOMS):
        lib = [q for q in range(4) if q != i]; F = []
        for dep in (th0, th):
            d = dep.copy(); d[i] = th0[i]; F.append(s.ajuste(d, lib)[0])
        dc = max(min(F) - c, 0.); kb, ki, nb = kappa(s, th, i)
        ls = np.nan
        if ts is not None:
            F = []
            for dep in (ts, th):
                d = dep.copy(); d[i] = ts[i]; F.append(s.ajuste(d, lib)[0])
            ls = 2 * max(min(F) - c, 0.) / kb
        L.append(dict(lr_cible=ls, biais_cible=np.nan if ts is None else float(np.log(ts[i] / th0[i])), cible_borne=None if ts is None else bool(a_la_borne(ts)[0, i]), rang=rang, partition=part, indice=ind, bruit=bruit, rep=rep, parametre=nom, verite_borne=bool(act0[i]), estime_borne=bool(act[i]),
                      autre_verite_borne=bool(np.delete(act0, i).any()), lr_blocs=2 * dc / kb, lr_iid=2 * dc / ki, q=student.ppf(.975, nb - 1) ** 2, blocs=nb,
                      signe=int(np.sign(np.log(th[i] / th0[i])) if abs(np.log(th[i] / th0[i])) > 1e-6 else 0), ecart_log=float(np.log(th[i] / th0[i])), ecretage=ecr))
    return L


if __name__ == '__main__':
    import time; t0 = time.time(); d = sujets(); d = d[d.partition != 'VALIDATION'].reset_index(drop=True); assert len(d) == 773
    ix = np.random.default_rng(GRAINE + 40).choice(773, N, replace=False); S_ = [(d.partition[i], int(d.indice[i])) for i in ix]
    with ProcessPoolExecutor(18) as ex:
        V = list(ex.map(covariances, S_, chunksize=4))
        def racine(M): w, U = np.linalg.eigh((M + M.T) / 2); return U * np.sqrt(np.maximum(w, 0))
        LW, LB = racine(np.mean([v[2] for v in V], 0)), racine(np.mean([v[3] for v in V], 0))
        T = [(r, *S_[r], b, q, V[r][0], V[r][1], LW, LB) for b in REP for q in range(REP[b]) for r in range(N)]
        D = pd.DataFrame([x for L in ex.map(un, T, chunksize=8) for x in L])
    D['couvre'] = D.lr_blocs <= D.q; D['couvre_iid'] = D.lr_iid <= 3.8415; D['couvre_chi2_blocs'] = D.lr_blocs <= 3.8415; D['ratio'] = D.lr_blocs / D.q; D['ratio_cible'] = D.lr_cible / D.q
    D.to_csv(S / 'P4_COUVERTURE.csv', index=False)
    print('s', round(time.time() - t0), 'part inter-jours de la variance, 7 horizons :', np.round(np.diag(LB @ LB.T) / (np.diag(LB @ LB.T) + np.diag(LW @ LW.T)), 2))
    ecrire('P4_BRUIT.json', dict(part_inter_jours=np.diag(LB @ LB.T) / (np.diag(LB @ LB.T) + np.diag(LW @ LW.T)), correlation_30_120=float((LW @ LW.T)[3, 6] / np.sqrt((LW @ LW.T)[3, 3] * (LW @ LW.T)[6, 6])),
                                 ecretage=D.groupby('bruit').ecretage.mean().to_dict(), ecart_type_relatif_median=np.median([v[1] for v in V], 0)))
