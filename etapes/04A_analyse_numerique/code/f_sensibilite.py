"""(f) Identifiabilite structurelle locale : dGs(horizons)/d log p, 9 parametres, differences centrees sur DOP853.

Sept sorties pour neuf parametres : une trajectoire seule laisse au moins deux directions nulles. On etudie donc
 - 'seul'   : le scenario repas + bolus (matrice 7 x 9) ;
 - 'empile' : six experiences (matrice 42 x 9) : derive basse, derive haute, bolus seul, repas seul,
              repas + bolus, evenements passes.
L'etat des cascades a t=0 est recalcule depuis l'historique pour chaque jeu de cinetiques ('historique') ;
variante 'etat_fige' : etat initial tenu constant.
"""
from commun4a import *
from concurrent.futures import ProcessPoolExecutor
PAR = NOMS + CIN
EXP = {'derive_basse': (5., []), 'derive_haute': (14., []), 'bolus': (12., [(0., 4., 0.)]),
       'repas': (7., [(0., 0., 50.)]), 'repas_bolus': (9., [(0., 6., 60.)]),
       'passes': (10., [(60., 5., 40.), (150., 3., 50.)])}
PAS = [1e-1, 3e-2, 1e-2, 3e-3, 1e-3, 3e-4, 1e-4, 1e-5, 1e-6]
CHOIX = 1e-3


def sortie(p, u, exp, fige=None):
    g0, ev = EXP[exp]
    k = core.Kinetics(SG=p[3], p2=p[5], ke=p[4], tauI=p[6], tauG=p[7], tauC=p[8])
    z = historique(k if fige is None else fige, u, ev)
    return reference(np.r_[0., H], g0, z, u, p[:3], k)[1:, 7]


def jac(a):
    nom, p, u, exp, d, fige = a; J = np.empty((7, 9))
    kf = core.Kinetics(SG=p[3], p2=p[5], ke=p[4], tauI=p[6], tauG=p[7], tauC=p[8]) if fige else None
    for i in range(9):
        a_, b_ = p.copy(), p.copy(); a_[i] *= np.exp(d); b_[i] *= np.exp(-d)
        J[:, i] = (sortie(a_, u, exp, kf) - sortie(b_, u, exp, kf)) / (2 * d)
    return nom, exp, d, fige, J


def svd(J):
    U, s, V = np.linalg.svd(J, full_matrices=True)
    s = np.r_[s, np.zeros(9 - len(s))]
    V = V * np.sign(V[np.arange(9), abs(V).argmax(1)])[:, None]
    return s, V


if __name__ == '__main__':
    pop = pd.read_csv(CSV, encoding='utf-8-sig').query("partition=='population_3B'").iloc[0]
    kin = [K.ke, K.p2, K.tauI, K.tauG, K.tauC]
    jeux = {'population_3B': (np.array([*pop[list(NOMS)], *kin], float), float(pop.basal_median_U_par_min)),
            'reactif': (np.array([.037, .034, 8., .01, *kin]), .0133)}
    d = sujets(); rng = np.random.default_rng(GRAINE + 6)
    for i in rng.choice(len(d), 60, replace=False):
        r = d.iloc[i]; jeux[f'sujet_{r.partition}_{int(r.indice)}'] = (np.array([*r[list(NOMS)], *kin], float), float(r.basal_median_U_par_min))
    T = [(n, p, u, e, CHOIX, False) for n, (p, u) in jeux.items() for e in EXP]
    T += [(n, *jeux[n], e, CHOIX, True) for n in ('population_3B', 'reactif') for e in EXP]
    T += [(n, *jeux[n], e, h, False) for n in ('population_3B', 'reactif') for e in EXP for h in PAS if h != CHOIX]
    with ProcessPoolExecutor(18) as ex:
        R = {r[:4]: r[4] for r in ex.map(jac, T, chunksize=2)}
    pile = lambda n, h=CHOIX, f=False: np.vstack([R[n, e, h, f] for e in EXP])
    # stabilite du pas : ecart relatif entre pas successifs, par parametre
    stab = []
    for n in ('population_3B', 'reactif'):
        for h1, h2 in zip(PAS[:-1], PAS[1:]):
            A, Bb = pile(n, h1), pile(n, h2); e = np.linalg.norm(A - Bb, axis=0) / np.linalg.norm(Bb, axis=0)
            stab.append(dict(jeu=n, pas=h1, pas_suivant=h2, **dict(zip(PAR, e))))
    stab = pd.DataFrame(stab); stab.to_csv(S / 'F_STABILITE_PAS.csv', index=False)
    bruitJ = {n: float(np.linalg.norm(pile(n, 1e-3) - pile(n, 3e-4), 2)) for n in ('population_3B', 'reactif')}
    L, res = [], dict(pas_retenu=CHOIX, bruit_matrice_norme2=bruitJ)
    for n in jeux:
        for var, J in (('seul_repas_bolus', R[n, 'repas_bolus', CHOIX, False]), ('empile', pile(n)),
                       *((('empile_etat_fige', pile(n, f=True)),) if n in ('population_3B', 'reactif') else ())):
            s, V = svd(J)
            for i in range(9):
                L.append(dict(jeu=n, matrice=var, type='svd', rang=i + 1, valeur_singuliere=s[i], **dict(zip(PAR, V[i]))))
            if n in ('population_3B', 'reactif'):
                J4 = J[:, :4]; s4 = np.linalg.svd(J4, compute_uv=False)
                res[f'{n}|{var}'] = dict(sv=s.tolist(), cond_9=s[0] / s[len(J) - 1 if len(J) < 9 else 8], rang_dim=int(min(J.shape)),
                                         cond_4_estimes=s4[0] / s4[-1], sv_4=s4.tolist(),
                                         vecteurs_faibles={f'v{i + 1}': dict(zip(PAR, V[i].round(3).tolist())) for i in (6, 7, 8)})
        if n in ('population_3B', 'reactif'):
            for e in EXP:
                for i, h in enumerate(H):
                    L.append(dict(jeu=n, matrice=e, type='jacobien', rang=int(h), valeur_singuliere=np.nan, **dict(zip(PAR, R[n, e, CHOIX, False][i]))))
    D = pd.DataFrame(L); D.to_csv(O / 'SENSIBILITE.csv', index=False)
    suj = D[D.jeu.str.startswith('sujet') & (D.type == 'svd')]
    E = suj[suj.matrice == 'empile']; sv = E.pivot(index='jeu', columns='rang', values='valeur_singuliere')
    c = sv[1] / sv[9]; c4 = []
    for n in sv.index:
        s4 = np.linalg.svd(pile(n)[:, :4], compute_uv=False); c4.append(s4[0] / s4[-1])
    Q = lambda v: np.percentile(v, [5, 25, 50, 75, 95]).tolist()
    res['sujets_60'] = dict(sv_medianes=sv.median().tolist(), cond_9_q05_25_50_75_95=Q(c), cond_4_q=Q(c4),
                            sigma_log_v9_pour_0p1=Q(.1 / sv[9]),
                            poids_v9_moyen=dict(zip(PAR, (E[E['rang'] == 9][list(PAR)] ** 2).mean().tolist())),
                            poids_v8_moyen=dict(zip(PAR, (E[E['rang'] == 8][list(PAR)] ** 2).mean().tolist())))
    J = pile('reactif'); cc = np.corrcoef(J.T); cosi = (J / np.linalg.norm(J, axis=0)).T @ (J / np.linalg.norm(J, axis=0))
    res['reactif_cosinus_colonnes'] = {f'{PAR[i]}~{PAR[j]}': float(cosi[i, j]) for i in range(9) for j in range(i) if abs(cosi[i, j]) > .9}
    J = pile('population_3B'); cosi = (J / np.linalg.norm(J, axis=0)).T @ (J / np.linalg.norm(J, axis=0))
    res['population_cosinus_colonnes'] = {f'{PAR[i]}~{PAR[j]}': float(cosi[i, j]) for i in range(9) for j in range(i) if abs(cosi[i, j]) > .9}
    ecrire('F_SENSIBILITE.json', res); print(json.dumps(res, indent=1, default=float)); print(stab.to_string(float_format='%.1e'))
    plt = style(); fig, ax = plt.subplots(1, 2, figsize=(9, 3.4), width_ratios=[1, 1.35])
    for n in ('population_3B', 'reactif'):
        ax[0].semilogy(range(1, 10), res[f'{n}|empile']['sv'], 'o-', ms=4, lw=1.2, label=f'{n}, 6 expériences')
        ax[0].semilogy(range(1, 8), res[f'{n}|seul_repas_bolus']['sv'][:7], 's--', ms=3.5, lw=1, label=f'{n}, 1 trajectoire')
    ax[0].fill_between(sv.columns, sv.quantile(.05), sv.quantile(.95), alpha=.15, color='#5b6470', label='60 sujets, 5 à 95 %')
    ax[0].set_xlabel('rang'); ax[0].set_ylabel('valeur singulière (mmol/L par unité log)'); ax[0].legend(fontsize=6.5, frameon=False)
    ax[0].set_title('Spectre de sensibilité')
    s, V = svd(pile('reactif')); im = ax[1].imshow(V, cmap='RdBu_r', vmin=-1, vmax=1, aspect='auto'); ax[1].grid(False)
    ax[1].set_xticks(range(9), PAR, rotation=45, ha='right'); ax[1].set_yticks(range(9), [f'v{i + 1}  ({q:.1e})' for i, q in enumerate(s)])
    ax[1].set_title('Vecteurs singuliers droits, jeu réactif'); fig.colorbar(im, ax=ax[1], shrink=.85)
    fig.tight_layout(); fig.savefig(FIG / 'f_sensibilite.png')
