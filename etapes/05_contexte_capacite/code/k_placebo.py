"""Phase 1d-1e : contraste placebo entre graines, separabilite des cellules, choix de la cellule.

Entrees : sorties\\DEV_COMPLET.csv et donnees\\DEV\\mard_sujets_D.npz (MARD par sujet et horizon,
ecrits par i_evaluer.py), plus le verrou PROTOCOLE_5_PHASE1 pour les couts et les tailles.
Sorties : GRILLE_CAPACITE.csv, PLACEBO_GRAINES_5.csv, sorties\\SEPARABILITE.csv, sorties\\CHOIX_CELLULE.json

Le contraste placebo d une cellule est l ecart de MARD 60/90/120 entre deux graines du MEME
entrainement, avec IC 95 % par bootstrap apparie par sujet (5000 tirages, graine fixe). C est le
plancher de bruit : si la moitie de l ecart entre deux cellules ne le depasse pas, les deux cellules
sont declarees NON SEPARABLES.
"""
from commun5 import *
from itertools import combinations

PROTO = 'PROTOCOLE_5_PHASE1'
B = 5000
MARGE = 0.3
RETENUE = (288, 64)     # 24 h de contexte, largeur 64
MOTIF = ("La regle 1.e ne departage pas : 23 paires sur 28 sont NON SEPARABLES, et ses deux lectures "
         "designent des cellules differentes (48/24 par la moyenne des cellules, 2016/24 par le meilleur "
         "MARD toutes graines ou en se limitant aux cellules confirmees). La cellule 288/64 est retenue "
         "sur trois motifs, declares comme tels et non comme une superiorite demontree : la meilleure "
         "moyenne (20,354), une etendue entre graines de 0,198 point contre 0,570 pour 2016/24, et trois "
         "graines confirmees. Decision de l utilisateur, apres lui avoir soumis les deux lectures.")


def long(v):
    """MARD 60/90/120 par sujet : moyenne des trois derniers horizons."""
    return np.nanmean(v[:, 4:7], 1)


def boot(d, k, rng):
    """IC 95 % d un contraste apparie par sujet ; d est le vecteur des differences par sujet."""
    idx = rng.integers(0, k, (B, k))
    t = np.nanmean(d[idx], 1)
    return float(np.nanmean(d)), float(np.percentile(t, 2.5)), float(np.percentile(t, 97.5))


if __name__ == '__main__':
    p = verifier(PROTO)   # le verrou doit etre intact avant toute lecture de resultats
    Z = np.load(D / 'DEV' / 'mard_sujets_D.npz')
    T = pd.read_csv(S / 'DEV_COMPLET.csv', encoding='utf-8-sig')
    T = T[(T.bras == 'D') & (T.horizon == '60-90-120')]
    k = len(long(Z[list(Z.files)[0]]))

    # ---- par cellule : MARD par sujet, moyenne des graines disponibles
    par = {}
    for key in Z.files:
        _, nt, w, seed = key.split('|')
        par.setdefault((int(nt), int(w)), {})[int(seed)] = long(Z[key])

    # ---- GRILLE_CAPACITE.csv : on AJOUTE les resultats aux colonnes de cout de f_cout.py,
    # sans toucher aux colonnes que verrou_phase1.py relit (dont 'echec' et la largeur 128 ecartee).
    L = []
    for (nt, w), g in sorted(par.items()):
        r = T[(T.nt == nt) & (T.w == w)]
        L.append(dict(nt=nt, w=w, graines=len(g), graines_liste='-'.join(str(s) for s in sorted(g)),
                      MARD_moyen=round(float(np.mean([np.nanmean(v) for v in g.values()])), 5),
                      MARD_min=round(float(min(np.nanmean(v) for v in g.values())), 5),
                      MARD_max=round(float(max(np.nanmean(v) for v in g.values())), 5),
                      etendue_graines=round(float(max(np.nanmean(v) for v in g.values())
                                                  - min(np.nanmean(v) for v in g.values())), 5),
                      epoques='-'.join(str(int(e)) for e in sorted(r.epoque.unique()))))
    base = pd.read_csv(O / 'GRILLE_CAPACITE.csv', encoding='utf-8-sig')
    base = base[[c for c in base.columns if c not in
                 ('graines', 'graines_liste', 'MARD_moyen', 'MARD_min', 'MARD_max',
                  'etendue_graines', 'epoques')]]
    GC = base.merge(pd.DataFrame(L), on=['nt', 'w'], how='left')
    GC.to_csv(O / 'GRILLE_CAPACITE.csv', index=False, encoding='utf-8-sig')
    GC = GC.dropna(subset=['MARD_moyen']).rename(columns={'w': 'largeur'}).sort_values('MARD_moyen')

    # ---- PLACEBO_GRAINES_5.csv : contraste entre graines d une meme cellule
    P = []
    for (nt, w), g in sorted(par.items()):
        for a, b in combinations(sorted(g), 2):
            m, lo, hi = boot(g[a] - g[b], k, np.random.default_rng(G + nt * 1000 + w * 10 + a))
            P.append(dict(phase=1, bras='D', nt=nt, largeur=w, graine_a=a, graine_b=b,
                          MARD_a=round(float(np.nanmean(g[a])), 5), MARD_b=round(float(np.nanmean(g[b])), 5),
                          contraste=round(m, 5), abs_contraste=round(abs(m), 5),
                          IC_bas=round(lo, 5), IC_haut=round(hi, 5),
                          nul_dans_IC=bool(lo <= 0 <= hi), sujets=k, tirages=B))
    PL = pd.DataFrame(P)
    PL.to_csv(O / 'PLACEBO_GRAINES_5.csv', index=False, encoding='utf-8-sig')
    # plusieurs paires par cellule des la graine 397 : on garde le plus grand ecart observe
    plancher = PL.groupby(['nt', 'largeur']).abs_contraste.max().to_dict()
    pl_global = float(PL.abs_contraste.max())

    # ---- separabilite deux a deux
    SEP = []
    for (c1, g1), (c2, g2) in combinations(sorted(par.items()), 2):
        m1, m2 = float(np.mean([np.nanmean(v) for v in g1.values()])), float(np.mean([np.nanmean(v) for v in g2.values()]))
        ecart = abs(m1 - m2)
        sol = max(plancher.get(c1, 0.0), plancher.get(c2, 0.0))
        SEP.append(dict(nt_a=c1[0], w_a=c1[1], nt_b=c2[0], w_b=c2[1],
                        MARD_a=round(m1, 5), MARD_b=round(m2, 5), ecart=round(ecart, 5),
                        plancher=round(sol, 5), demi_ecart=round(ecart / 2, 5),
                        verdict='NON SEPARABLES' if sol > ecart / 2 else 'separables'))
    SP = pd.DataFrame(SEP).sort_values('ecart', ascending=False)
    SP.to_csv(S / 'SEPARABILITE.csv', index=False, encoding='utf-8-sig')

    # ---- choix. La regle 1.e du mandat ("la moins couteuse a 0,3 point du meilleur resultat observe")
    # admet deux lectures qui ne designent pas la meme cellule, et surtout elle ne departage presque
    # rien ici : la plupart des paires sont NON SEPARABLES. Les deux lectures sont donc calculees et
    # ecrites, et la cellule retenue est celle que l utilisateur a tranchee, pour les motifs consignes.
    conf = GC[GC.graines == 3]                      # cellules confirmees par la graine 397
    best = float(GC.MARD_moyen.min())               # lecture A : moyenne par cellule
    adm = GC[GC.MARD_moyen <= best + MARGE].copy()
    chA = adm.sort_values(['s_epoque', 'MARD_moyen']).iloc[0]
    bestB = float(GC.MARD_min.min())                # lecture B : meilleur MARD toutes graines
    admB = GC[GC.MARD_moyen <= bestB + MARGE].copy()
    chB = admB.sort_values(['s_epoque', 'MARD_moyen']).iloc[0]
    ch = GC[(GC.nt == RETENUE[0]) & (GC.largeur == RETENUE[1])].iloc[0]
    ecrire(S / 'CHOIX_CELLULE.json', {
        'regle_1e': f'la cellule la moins couteuse parmi celles a {MARGE} point du meilleur MARD '
                    f'60/90/120 sur DEV complet',
        'la_regle_ne_departage_pas': {
            'paires_non_separables': int((SP.verdict == 'NON SEPARABLES').sum()),
            'paires_comparees': int(len(SP)),
            'plancher_de_bruit_max': round(pl_global, 5),
            'consequence': 'le critere de performance ne separe presque rien : le choix ne repose pas '
                           'sur une superiorite demontree, mais sur la meilleure moyenne, la stabilite '
                           'entre graines et le fait d avoir trois graines confirmees'},
        'lecture_A_moyenne_par_cellule': {
            'meilleur_MARD': round(best, 5), 'seuil': round(best + MARGE, 5),
            'admissibles': [dict(nt=int(r.nt), w=int(r.largeur), MARD=float(r.MARD_moyen),
                                 s_epoque=float(r.s_epoque), graines=int(r.graines))
                            for r in adm.sort_values('s_epoque').itertuples()],
            'designerait': dict(nt=int(chA.nt), w=int(chA.largeur), s_epoque=float(chA.s_epoque))},
        'lecture_B_meilleur_MARD_toutes_graines': {
            'meilleur_MARD': round(bestB, 5), 'seuil': round(bestB + MARGE, 5),
            'admissibles': [dict(nt=int(r.nt), w=int(r.largeur), MARD=float(r.MARD_moyen),
                                 s_epoque=float(r.s_epoque), graines=int(r.graines))
                            for r in admB.sort_values('s_epoque').itertuples()],
            'designerait': dict(nt=int(chB.nt), w=int(chB.largeur), s_epoque=float(chB.s_epoque))},
        'cellules_confirmees': [dict(nt=int(r.nt), w=int(r.largeur), graines=int(r.graines),
                                     MARD_moyen=float(r.MARD_moyen), MARD_min=float(r.MARD_min),
                                     MARD_max=float(r.MARD_max),
                                     etendue_graines=float(r.etendue_graines),
                                     s_epoque=float(r.s_epoque))
                                for r in conf.sort_values('etendue_graines').itertuples()],
        'retenue': dict(nt=int(ch.nt), w=int(ch.largeur), patch=int(ch.patch), jetons=int(ch.jetons),
                        lot=int(ch.lot), MARD=float(ch.MARD_moyen), s_epoque=float(ch.s_epoque),
                        etendue_graines=float(ch.etendue_graines), graines=int(ch.graines),
                        parametres_D=int(ch.parametres_D), parametres_Pcal=int(ch.parametres_Pcal)),
        'motif_de_la_retenue': MOTIF,
        'regime_secondaire_documente': {
            'nt': 2016, 'w': 24,
            'motif': 'reglage d une semaine de Karagoz, Breton et El Fathi (arXiv:2505.08821) : documente '
                     'dans le rapport avec ses chiffres de criblage et son instabilite, non reentraine'},
        'meilleur_MARD': round(best, 5), 'seuil': round(best + MARGE, 5),
        'plancher_de_bruit_max': round(pl_global, 5),
        'paires_non_separables': int((SP.verdict == 'NON SEPARABLES').sum()),
        'paires_comparees': int(len(SP))})

    print(GC.to_string(index=False))
    print()
    print(PL.to_string(index=False))
    print()
    print('plancher de bruit maximal', round(pl_global, 5), 'point de MARD')
    print(SP.to_string(index=False))
    print()
    print(f"lecture A (moyenne par cellule) designerait  nt={int(chA.nt)} w={int(chA.largeur)}"
          f"  seuil {best + MARGE:.3f}")
    print(f"lecture B (meilleur MARD toutes graines) designerait  nt={int(chB.nt)} w={int(chB.largeur)}"
          f"  seuil {bestB + MARGE:.3f}")
    print('etendue entre graines des cellules confirmees :')
    print(conf[['nt', 'largeur', 'graines', 'MARD_moyen', 'etendue_graines', 's_epoque']]
          .sort_values('etendue_graines').to_string(index=False))
    print()
    print('cellule retenue : nt =', int(ch.nt), 'largeur =', int(ch.largeur),
          '| MARD', round(float(ch.MARD_moyen), 4), '| etendue', round(float(ch.etendue_graines), 4),
          '| cout', ch.s_epoque, 's/epoque')
