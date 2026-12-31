"""Mesure COMPLEMENTAIRE, que le resultat du test 2 appelle. python e_amplitude6d.py [DEV|VALIDATION]

Le mandat ne la demande pas. Elle est ajoutee parce que le test 2 ecarte l'amplitude DISPONIBLE — la
borne du couplage n'est jamais approchee — et conclut que « ce n'est alors pas l'amplitude du prior qui
gene mais sa forme ». Mesurer la forme demande de comparer le MOUVEMENT du prior a celui de la realite,
ce qu'aucun des trois tests ne fait.

Pour chaque origine et chaque horizon :
    mouvement du prior  = Gp_prior(h) - Gp_prior(0)
    mouvement reel      = cible(h) - g0
Le prior et la cible ne vivent pas sur la meme echelle — l'un est le glucose plasmatique, l'autre la
mesure du capteur — donc la comparaison porte sur la SORTIE du prior passee par l'operateur capteur,
`prior @ A + g0 * rho`, qui est exactement ce que le reseau recoit comme point de depart. C'est la
prevision qu'on obtiendrait avec un facteur de correction de 1, c'est-a-dire z = 0 : le prior nu.

Trois grandeurs, par horizon et par bras :
  * l'amplitude mediane du mouvement du prior nu, et celle du mouvement reel ;
  * leur RAPPORT, qui dit si le prior bouge plus que la realite ;
  * la part des origines ou le prior bouge dans le MAUVAIS SENS, c'est-a-dire ou le signe du mouvement
    du prior differe de celui du mouvement reel, et la part ou il bouge de plus du double.
La persistance sert de reference : elle ne bouge pas du tout, et l'etape 6C a mesure qu'elle perd de
9 a 22 % contre les bras entraines.

EXPLORATOIRE. Rien n'est preenregistre ; cette mesure sert a formuler une hypothese, pas a la tester.

Sorties : AMPLITUDE_PRIOR_6D.csv, sorties\\AMPLITUDE_PRIOR_6D_<partition>.json
"""
from commun6d import *
from modeles6c import Jeu, capteur
import torch, sys

PLAT = 0.5        # mmol/L : en deca, on considere que la realite n'a pas bouge


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    A = capteur()[0].cpu().numpy().astype(float); rho = capteur()[1].cpu().numpy().astype(float)
    L = []
    for src in ('Pcal', 'Pord'):
        J = Jeu(part, NT, avec_q=False, bras=src)
        prior = J.prior.cpu().numpy().astype(float)
        g0 = J.g0.cpu().numpy().astype(float); y = J.y.cpu().numpy().astype(float)
        nu = prior @ A + g0[:, None] * rho                 # sortie du prior nu, z = 0
        del J; torch.cuda.empty_cache()
        for j, h in enumerate(H):
            c = HK[j] - 1
            mp = nu[:, c] - g0                              # mouvement du prior nu
            mr = y[:, j] - g0                               # mouvement reel
            plat = np.abs(mr) < PLAT
            with np.errstate(all='ignore'):
                rap = np.abs(mp) / np.maximum(np.abs(mr), 1e-9)
            L.append(dict(
                partition=part, bras=src, horizon=h, origines=int(len(mp)),
                mouvement_prior_median=round(float(np.median(np.abs(mp))), 4),
                mouvement_reel_median=round(float(np.median(np.abs(mr))), 4),
                rapport_median=round(float(np.median(np.abs(mp)) / np.median(np.abs(mr))), 4),
                mauvais_sens_pct=round(100 * float((np.sign(mp) != np.sign(mr)).mean()), 3),
                plus_du_double_pct=round(100 * float((rap > 2).mean()), 3),
                MARD_prior_nu=round(float(100 * np.mean(np.abs(nu[:, c] - y[:, j]) / y[:, j])), 4),
                MARD_persistance=round(float(100 * np.mean(np.abs(g0 - y[:, j]) / y[:, j])), 4),
                # sur les fenetres ou la realite ne bouge presque pas
                plates_pct=round(100 * float(plat.mean()), 3),
                mouvement_prior_median_sur_plates=round(float(np.median(np.abs(mp[plat]))), 4)
                if plat.any() else None,
                MARD_prior_nu_sur_plates=round(
                    float(100 * np.mean(np.abs(nu[plat, c] - y[plat, j]) / y[plat, j])), 4)
                if plat.any() else None,
                MARD_persistance_sur_plates=round(
                    float(100 * np.mean(np.abs(g0[plat] - y[plat, j]) / y[plat, j])), 4)
                if plat.any() else None))
            print(f'  {src:5s} h={h:>3} : prior nu bouge {L[-1]["mouvement_prior_median"]:.3f} '
                  f'mmol/L, realite {L[-1]["mouvement_reel_median"]:.3f}, rapport '
                  f'{L[-1]["rapport_median"]:.2f}', flush=True)
    T = pd.DataFrame(L)
    f = O6 / 'AMPLITUDE_PRIOR_6D.csv'
    if f.exists():
        anc = pd.read_csv(f, encoding='utf-8-sig')
        T = pd.concat([anc[anc.partition != part], T], ignore_index=True)
    T.to_csv(f, index=False, encoding='utf-8-sig')
    ecrire(S6 / f'AMPLITUDE_PRIOR_6D_{part}.json', dict(
        quand=maintenant(), partition=part, statut='COMPLEMENTAIRE et EXPLORATOIRE, hors mandat',
        motif='le test 2 ecarte l amplitude disponible et renvoie a la forme du prior ; cette mesure la '
              'quantifie en comparant le mouvement du prior nu a celui de la realite',
        definition=dict(prior_nu='prior @ A + g0 * rho, soit la prevision a facteur de correction 1',
                        plat=f'|cible - g0| < {PLAT} mmol/L'),
        par_bras={b: {str(r.horizon): dict(
            rapport_median=r.rapport_median, mauvais_sens_pct=r.mauvais_sens_pct,
            plus_du_double_pct=r.plus_du_double_pct, MARD_prior_nu=r.MARD_prior_nu,
            MARD_persistance=r.MARD_persistance)
            for _, r in T[(T.partition == part) & (T.bras == b)].iterrows()}
            for b in ('Pcal', 'Pord')}))
    print()
    print(T[T.partition == part][['bras', 'horizon', 'mouvement_prior_median', 'mouvement_reel_median',
                                  'rapport_median', 'mauvais_sens_pct', 'plus_du_double_pct',
                                  'MARD_prior_nu', 'MARD_persistance']].to_string(index=False))
