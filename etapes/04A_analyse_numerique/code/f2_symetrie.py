"""(f, complement) Symetrie d'echange ke <-> p2, direction nulle analytique, rang numerique d'une trajectoire.

De l'entree d'insuline vers X : kappa_I p2 (1/tauI^2) / [(s+1/tauI)^2 (s+ke)(s+p2)].
Invariante par (kappa_I, ke, p2) -> (kappa_I p2/ke, p2, ke). A premier ordre en frequence, seuls comptent le gain
kappa_I/ke et le temps de transit moyen 2 tauI + 1/ke + 1/p2.
"""
from f_sensibilite import *

if __name__ == '__main__':
    pop = pd.read_csv(CSV, encoding='utf-8-sig').query("partition=='population_3B'").iloc[0]
    kin = [K.ke, K.p2, K.tauI, K.tauG, K.tauC]; out = {}
    for nom, p, u in (('population_3B', np.array([*pop[list(NOMS)], *kin], float), float(pop.basal_median_U_par_min)),
                      ('reactif', np.array([.037, .034, 8., .01, *kin]), .0133)):
        q = p.copy(); q[0], q[4], q[5] = p[0] * p[5] / p[4], p[5], p[4]
        e = {x: float(abs(sortie(p, u, x) - sortie(q, u, x)).max()) for x in EXP}
        temoin = p.copy(); temoin[4], temoin[5] = p[5], p[4]
        et = max(float(abs(sortie(p, u, x) - sortie(temoin, u, x)).max()) for x in EXP)
        # direction conservant gain kappa_I/ke et transit moyen, la plus proche de v9
        ke, p2, tI = p[4:7]
        C = np.zeros((2, 9)); C[0, 0], C[0, 4] = 1, -1; C[1, 4], C[1, 5], C[1, 6] = -1 / ke, -1 / p2, 2 * tI
        J = np.vstack([jac((nom, p, u, x, CHOIX, False))[4] for x in EXP]); s, V = svd(J); v9 = V[8]
        res = C @ v9 / np.linalg.norm(C, axis=1)
        sv = {h: np.linalg.svd(jac((nom, p, u, 'repas_bolus', h, False))[4], compute_uv=False).tolist() for h in (1e-2, 3e-3, 1e-3, 3e-4)}
        out[nom] = dict(symetrie_ecart_max=max(e.values()), symetrie_par_experience=e, temoin_sans_ajuster_kappa_I=et,
                        kappa_I_image=q[0], v9_residu_gain_transit=res.tolist(), sv_trajectoire_seule_par_pas=sv)
    ecrire('F2_SYMETRIE.json', out); print(json.dumps(out, indent=1))