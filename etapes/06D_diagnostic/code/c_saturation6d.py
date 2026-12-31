"""Test 2 : le reseau a-t-il la place de corriger le prior ? python c_saturation6d.py [DEV|VALIDATION]

EXPLORATOIRE. Aucun seuil n'est preenregistre et rien n'est conclu ici.

Le couplage impose Gp = Gp_prior * exp(1,2 * tanh z), donc un facteur dans [e^-1,2 ; e^1,2] =
[0,30119 ; 3,32012], applique pas par pas aux 24 valeurs de prior[1:] ; prior[0] n'est pas corrige.

2a — SATURATION OBSERVEE. Distribution de |tanh z| a l'indice de chaque horizon : mediane, 90e et 99e
     centiles, part au-dessus de 0,9 et de 0,99. Depend du reseau, donc mesuree sur trois graines.

2b — CORRECTION REQUISE. Trois mesures, et non une, parce que celle que le mandat propose est une
     approximation qu'il faut encadrer :

  (i)   APPROXIMATION DU MANDAT : requis = cible / Gp_prior(horizon). Elle ignore l'operateur capteur :
        la sortie n'est pas Gp a l'horizon mais (gp @ A + g0 * rho), une moyenne ponderee de toute la
        trajectoire. Rapportee telle que demandee, pour comparaison.

  (ii)  FACTEUR UNIFORME EXACT. La sortie etant affine en un facteur alpha applique a tout prior[1:] :
            sortie_j(alpha) = prior[0] * A[0,c] + alpha * (prior[1:] @ A[1:,c]) + g0 * rho[c],  c = HK_j - 1
        donc alpha*_j = (cible_j - prior[0]*A[0,c] - g0*rho[c]) / (prior[1:] @ A[1:,c]) est le facteur
        uniforme qui atteint exactement la cible. Exact, sans approximation.

  (iii) INTERVALLE ATTEIGNABLE EXACT, la mesure decisive. Le reseau applique un facteur DIFFERENT par
        pas : alpha* hors bornes n'interdit donc pas d'atteindre la cible. Mais A >= 0 (verifie par le
        script), donc la sortie croit avec chaque a_i et l'ensemble atteignable est exactement
            [sortie(tous a_i = e^-1,2) ; sortie(tous a_i = e^+1,2)].
        La part des points dont la cible tombe hors de cet intervalle est la part ou la verite etait
        HORS D'ATTEINTE du couplage, quoi qu'ait fait le reseau. Elle ne depend que du prior, pas de la
        graine ni du bras.

Sorties : SATURATION_6D.csv, sorties\\SATURATION_6D_<partition>.json
"""
from commun6d import *
from modeles6c import Jeu, creer, capteur, DEV as CARTE
import torch, sys

LO, HI = float(np.exp(-BORNE)), float(np.exp(BORNE))


@torch.no_grad()
def tanh_z(J, net, pas=4096):
    """|tanh z| aux 24 pas, reduit aux sept indices d'horizon. Reproduit le forward sans le modifier :
    a = exp(1.2 * tanh(dec(cat(enc(x), c)))), donc tanh z = dec(...) passe par tanh."""
    net.eval(); out = []
    idx = torch.as_tensor(HK - 1, dtype=torch.long, device=CARTE)
    for a in range(0, J.n, pas):
        i = torch.arange(a, min(a + pas, J.n), device=CARTE)
        z = net.dec(torch.cat([net.enc(J.x(i)), J.c[i]], 1))
        out.append(torch.tanh(z).abs().index_select(1, idx).cpu())
    return torch.cat(out).numpy()


def atteignable(prior, g0, A, rho):
    """(i), (ii) et (iii) : requis approche, facteur uniforme exact, bornes de la sortie."""
    c = HK - 1
    base = prior[:, :1] * A[0, c][None, :] + g0[:, None] * rho[c][None, :]   # part non corrigee
    pente = prior[:, 1:] @ A[1:, c]                                          # coefficient de alpha
    return base, pente


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    A_t, rho_t = capteur()
    A = A_t.cpu().numpy().astype(float); rho = rho_t.cpu().numpy().astype(float)
    assert (A >= -1e-15).all(), 'A doit etre positive pour que la sortie soit monotone en chaque a_i'
    print(f'operateur capteur : A >= 0 verifie, min {A.min():.3e} | bornes du facteur '
          f'[{LO:.5f} ; {HI:.5f}]')

    L = []; sat = {}
    for src in ('Pcal', 'Pord'):
        J = Jeu(part, NT, avec_q=False, bras=src)
        prior = J.prior.cpu().numpy().astype(float)
        g0 = J.g0.cpu().numpy().astype(float); y = J.y.cpu().numpy().astype(float)
        pat = J.pat.astype(int); ns = len(patients(part))
        base, pente = atteignable(prior, g0, A, rho)
        bas = base + LO * pente; haut = base + HI * pente
        alpha = (y - base) / pente                                  # (ii) facteur uniforme exact
        approx = y / prior[:, HK]                                   # (i) approximation du mandat
        hors_bas = y < bas; hors_haut = y > haut                    # (iii) hors d atteinte

        # ---- 2a : saturation observee, trois graines
        bras = src
        for g in GRAINES_DIAG:
            rd = M6C / bras / f'{NT}_{W}' / str(g)
            net = creer(bras, NT, W, g, J.c.shape[1])
            net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=CARTE, weights_only=True))
            t = tanh_z(J, net).astype(float)
            del net
            sat[(bras, g)] = t
            print(f'  {bras:5s} graine {g:4d} : |tanh z| median {np.median(t):.4f}', flush=True)
        T = np.stack([sat[(bras, g)] for g in GRAINES_DIAG])         # graines x points x horizons

        for j, h in enumerate(H):
            q = np.percentile(T[:, :, j], [50, 90, 99], axis=1).mean(1)
            ligne = dict(partition=part, bras=bras, horizon=h, origines=int(J.n),
                         graines=len(GRAINES_DIAG),
                         tanh_median=round(float(q[0]), 5), tanh_q90=round(float(q[1]), 5),
                         tanh_q99=round(float(q[2]), 5),
                         part_tanh_sup_0_9_pct=round(100 * float((T[:, :, j] > .9).mean()), 4),
                         part_tanh_sup_0_99_pct=round(100 * float((T[:, :, j] > .99).mean()), 4),
                         etendue_median_graines=round(float(np.ptp(np.median(T[:, :, j], 1))), 5),
                         requis_mandat_median=round(float(np.median(approx[:, j])), 5),
                         requis_mandat_hors_bornes_pct=round(
                             100 * float(((approx[:, j] < LO) | (approx[:, j] > HI)).mean()), 4),
                         alpha_uniforme_median=round(float(np.median(alpha[:, j])), 5),
                         alpha_uniforme_hors_bornes_pct=round(
                             100 * float(((alpha[:, j] < LO) | (alpha[:, j] > HI)).mean()), 4),
                         hors_atteinte_pct=round(100 * float((hors_bas[:, j] | hors_haut[:, j]).mean()), 4),
                         hors_atteinte_bas_pct=round(100 * float(hors_bas[:, j].mean()), 4),
                         hors_atteinte_haut_pct=round(100 * float(hors_haut[:, j].mean()), 4),
                         largeur_atteignable_mediane=round(float(np.median(haut[:, j] - bas[:, j])), 4),
                         cible_mediane=round(float(np.median(y[:, j])), 4))
            L.append(ligne)
        del J; torch.cuda.empty_cache()

    T2 = pd.DataFrame(L)
    f = O6 / 'SATURATION_6D.csv'
    if f.exists():
        anc = pd.read_csv(f, encoding='utf-8-sig')
        T2 = pd.concat([anc[anc.partition != part], T2], ignore_index=True)
    T2.to_csv(f, index=False, encoding='utf-8-sig')

    ecrire(S6 / f'SATURATION_6D_{part}.json', dict(
        quand=maintenant(), partition=part, statut='EXPLORATOIRE, rien n est preenregistre',
        bornes=dict(bas=round(LO, 6), haut=round(HI, 6), borne_tanh=BORNE),
        trois_mesures=dict(
            i='requis = cible / Gp_prior(horizon), approximation du mandat, ignore l operateur capteur',
            ii='alpha uniforme exact, resolu sur la sortie du capteur',
            iii='intervalle atteignable exact, A >= 0 donc sortie monotone en chaque a_i : mesure '
                'decisive, independante de la graine et du bras'),
        par_bras={b: {str(r.horizon): dict(
            tanh_median=r.tanh_median, part_tanh_sup_0_9_pct=r.part_tanh_sup_0_9_pct,
            requis_mandat_hors_bornes_pct=r.requis_mandat_hors_bornes_pct,
            alpha_uniforme_hors_bornes_pct=r.alpha_uniforme_hors_bornes_pct,
            hors_atteinte_pct=r.hors_atteinte_pct)
            for _, r in T2[(T2.partition == part) & (T2.bras == b)].iterrows()}
            for b in ('Pcal', 'Pord')}))

    print()
    for b in ('Pcal', 'Pord'):
        print(f'--- {b}')
        print(T2[(T2.partition == part) & (T2.bras == b)][
            ['horizon', 'tanh_median', 'tanh_q90', 'tanh_q99', 'part_tanh_sup_0_9_pct',
             'requis_mandat_hors_bornes_pct', 'alpha_uniforme_hors_bornes_pct',
             'hors_atteinte_pct']].to_string(index=False))
