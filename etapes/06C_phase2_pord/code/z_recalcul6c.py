"""Recalcul INDEPENDANT des chiffres du rapport, sujet par sujet. python z_recalcul6c.py [DEV|VALIDATION]

Deux niveaux, le second etant celui qui controle la chaine entiere.

NIVEAU 1 — les chiffres des tableaux, refaits par un autre chemin. Aucune fonction de stat6c n'est
  appelee : les moyennes par sujet passent par un groupby de pandas et non par np.bincount, les gains
  relatifs sont reecrits, le plancher des 462 coupes est recalcule sans bootstrap (un gain ponctuel
  suffit a son maximum), le test t est refait sans scipy, par la formule, et les intervalles de
  confiance bootstrap sont recalcules avec une autre ecriture. Chaque valeur est comparee a celle du
  CSV publie, ligne a ligne, tolerance 1e-6.

NIVEAU 2 — l'inference elle-meme, sur un echantillon de reseaux : les previsions sont refaites, puis les
  MARD par sujet reconstruits par groupby et compares au npz qui a servi aux tableaux. Ce niveau est le
  seul qui controle le chargement des poids, le prior et le passage du reseau.

Si un recalcul diverge, il est signale et rien n'est regenere.

Sorties : sorties\\RECALCUL_6C_<partition>.csv, sorties\\RECALCUL_6C_<partition>.json
"""
from commun6c import *
from t_placebo6c import mard, coupes
from itertools import combinations
import sys, math

TOL = 1e-6
ECHANTILLON = (397, 101)        # une graine de l'etape 5 et une neuve, pour chaque bras

# Chaque colonne des CSV publies est ecrite arrondie. Comparer un recalcul a pleine precision contre une
# valeur arrondie a d decimales ne peut pas donner mieux qu'un DEMI-ULP de cette decimale : la tolerance
# est donc max(1e-6, 5 * 10^-(d+1)), et non 1e-6 partout. Un premier passage, conserve dans le rapport,
# appliquait 1e-6 a toutes les colonnes et concluait a tort a une divergence : l'ecart maximal valait
# 4,805e-3 sur une part de sujets ecrite a deux decimales, soit exactement la precision d'ecriture.
DECIMALES = {'MARD par bras, graine et horizon': 9, 'MARD du bras contraste': 9,
             'MARD de la reference': 9, 'gain relatif': 5, 'IC95 bas': 5, 'IC95 haut': 5,
             'part de sujets ameliores': 2, 'test t : gain moyen par graine': 5,
             'test t : ecart-type': 5, 'test t : statistique': 4, 'test t : graines negatives': 9,
             'plancher paires': 5, 'plancher apparie_6c6': 5,
             'MARD par sujet, inference refaite': 9}


def tolerance(quoi):
    d = DECIMALES.get(quoi, 9)
    return max(TOL, 5 * 10.0 ** -(d + 1))


def par_sujet(v, s, k, masque=None):
    """Moyenne de v par sujet, par groupby pandas. NaN si aucune origine."""
    d = pd.DataFrame({'s': s, 'v': v})
    if masque is not None:
        d = d[masque]
    g = d.groupby('s').v.mean() if len(d) else pd.Series(dtype=float)
    return g.reindex(range(k)).to_numpy(dtype=float)


def gain(a, b):
    """Gain relatif en %, reecrit : 100 * (moyenne de b - moyenne de a) / moyenne de b."""
    ma = float(np.mean(a)); mb = float(np.mean(b))
    return 100.0 * (mb - ma) / mb


def t_apparie(x):
    """Test t apparie, sans scipy : t, IC 95 % par une table de Student tabulee a 11 ddl."""
    n = len(x); m = float(np.mean(x))
    v = float(sum((xi - m) ** 2 for xi in x) / (n - 1))
    se = math.sqrt(v / n)
    return m, math.sqrt(v), m / se if se else float('inf'), se


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    det = mard(part)
    pf = P / part / 'mard_sujets_persistance.npz'
    if pf.exists():
        Z = np.load(pf); det['persistance'] = {0: Z[Z.files[0]]}
    Mo = {b: np.mean([g[s] for s in sorted(g)], 0) for b, g in det.items()}
    graines = sorted(det['D'])
    k = len(Mo['D'])
    L = []

    def note(quoi, cle, rec, rap):
        t = tolerance(quoi)
        L.append(dict(partition=part, niveau=1, quoi=quoi, cle=cle, recalcul=float(rec),
                      rapport=float(rap), ecart=abs(float(rec) - float(rap)), tolerance=t,
                      accord=bool(abs(float(rec) - float(rap)) <= t)))

    # ---------------------------------------------------------------- niveau 1a : MARD des tableaux
    fc = S / f'{part}_COMPLET_6C.csv'
    T = pd.read_csv(fc, encoding='utf-8-sig')
    for _, r in T.iterrows():
        b = r['bras']; s = int(r['graine'])
        v = det[b][s]
        sel = LONG if r['horizon'] == '60-90-120' else slice(H.index(int(r['horizon'])),
                                                             H.index(int(r['horizon'])) + 1)
        note('MARD par bras, graine et horizon', f'{b}|{s}|{r["horizon"]}',
             float(np.nanmean(v[:, sel])), float(r['MARD']))

    # ---------------------------------------------------------------- niveau 1b : contrastes
    C = pd.read_csv(O / 'CONTRASTES_6C.csv', encoding='utf-8-sig')
    C = C[C.partition == part]
    ix = np.random.default_rng(G).integers(0, k, (5000, k))
    for _, r in C.iterrows():
        a, b = str(r['contraste']).split(' contre ')
        sel = LONG if r['horizon'] == '60-90-120' else slice(H.index(int(r['horizon'])),
                                                             H.index(int(r['horizon'])) + 1)
        u = Mo[a][:, sel].mean(1); v = Mo[b][:, sel].mean(1)
        cle = f'{a}|{b}|{r["horizon"]}'
        note('MARD du bras contraste', cle + '|a', float(np.mean(u)), float(r['MARD_a']))
        note('MARD de la reference', cle + '|b', float(np.mean(v)), float(r['MARD_b']))
        note('gain relatif', cle, gain(u, v), float(r['gain_relatif_pct']))
        note('part de sujets ameliores', cle,
             100.0 * float(np.count_nonzero(u < v)) / k, float(r['sujets_ameliores_pct']))
        t = 100.0 * (1.0 - u[ix].mean(1) / v[ix].mean(1))
        note('IC95 bas', cle, float(np.quantile(t, .025)), float(r['IC95_bas']))
        note('IC95 haut', cle, float(np.quantile(t, .975)), float(r['IC95_haut']))
        if b != 'persistance':
            ga = [gain(det[a][s][:, sel].mean(1), det[b][s][:, sel].mean(1)) for s in graines]
            m, sd, tt, se = t_apparie(ga)
            note('test t : gain moyen par graine', cle, m, float(r['t_gain_moyen_pct']))
            note('test t : ecart-type', cle, sd, float(r['t_ecart_type']))
            note('test t : statistique', cle, tt, float(r['t_statistique']))
            note('test t : graines negatives', cle, float(sum(1 for x in ga if x < 0)),
                 float(r['t_graines_negatives']))

    # ---------------------------------------------------------------- niveau 1c : plancher placebo
    PL = pd.read_csv(O / 'PLACEBO_APPARIE_6C.csv', encoding='utf-8-sig')
    PL = PL[PL.partition == part]
    for bras in sorted(det):
        if bras == 'persistance':
            continue
        for tem, taille in (('paires', 1), ('apparie_6c6', len(graines) // 2)):
            pire = 0.0
            for A, B in coupes(graines, taille):
                u = np.mean([det[bras][s] for s in A], 0)[:, LONG].mean(1)
                v = np.mean([det[bras][s] for s in B], 0)[:, LONG].mean(1)
                pire = max(pire, abs(gain(u, v)))
            ref = PL[(PL.temoin == tem) & (PL.bras == bras)].abs_gain_pct.max()
            note(f'plancher {tem}', bras, pire, float(ref))

    R = pd.DataFrame(L)

    # ---------------------------------------------------------------- niveau 2 : l inference
    N2 = []
    if '--sans-inference' not in sys.argv:
        from modeles6c import Jeu, creer, prevoir, DEV as CARTE
        import torch
        jeu = None; src_en_cours = None
        for bras in BRAS:
            src = 'Pord' if bras == 'Pord' else 'Pcal'
            if src != src_en_cours:
                del jeu; jeu = None; torch.cuda.empty_cache()
                jeu = Jeu(part, NT, avec_q=False, bras=src); src_en_cours = src
                y = jeu.y.cpu().numpy(); pat = jeu.pat
            for s in ECHANTILLON:
                rd = M / bras / f'{NT}_{W}' / str(s)
                net = creer(bras, NT, W, s, jeu.c.shape[1])
                net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=CARTE, weights_only=True))
                pr = prevoir(jeu, net).cpu().numpy()
                del net
                m = np.full((k, 7), np.nan)
                for j in range(7):
                    m[:, j] = 100 * par_sujet(np.abs(pr[:, j].astype(float) - y[:, j].astype(float))
                                              / y[:, j].astype(float), pat, k)
                e = float(np.nanmax(np.abs(m - det[bras][s])))
                N2.append(dict(partition=part, niveau=2, quoi='MARD par sujet, inference refaite',
                               cle=f'{bras}|{s}', recalcul=float(np.nanmean(m[:, LONG])),
                               rapport=float(np.nanmean(det[bras][s][:, LONG])), ecart=e,
                               tolerance=tolerance('MARD par sujet, inference refaite'),
                               accord=bool(e <= tolerance('MARD par sujet, inference refaite'))))
                print(f'  niveau 2 {bras:5s} graine {s:4d} : ecart max par sujet {e:.3e}', flush=True)
        torch.cuda.empty_cache()
        R = pd.concat([R, pd.DataFrame(N2)], ignore_index=True)

    R['marge'] = R.ecart / R.tolerance
    R.to_csv(S / f'RECALCUL_6C_{part}.csv', index=False, encoding='utf-8-sig')
    hors = R[~R.accord]
    pire = R.loc[R.marge.idxmax()]
    res = dict(quand=maintenant(), partition=part, lignes=len(R),
               critere='ecart compare a la precision d ecriture de chaque colonne, soit un demi-ulp de '
                       'sa derniere decimale, avec un plancher a 1e-6',
               lignes_hors_tolerance=int(len(hors)),
               pire_rapport_a_la_tolerance=dict(quoi=pire.quoi, cle=pire.cle, ecart=float(pire.ecart),
                                                tolerance=float(pire.tolerance),
                                                marge=round(float(pire.marge), 4)),
               par_niveau={int(n): dict(lignes=int(len(g)), hors_tolerance=int((~g.accord).sum()),
                                        pire_marge=round(float(g.marge.max()), 4))
                           for n, g in R.groupby('niveau')},
               par_quoi={q: dict(ecart_max=float(f'{g.ecart.max():.6g}'),
                                 tolerance=float(g.tolerance.iloc[0]),
                                 pire_marge=round(float(g.marge.max()), 4),
                                 hors_tolerance=int((~g.accord).sum()))
                         for q, g in R.groupby('quoi')},
               verdict='ACCORD' if hors.empty else 'DIVERGENCE')
    ecrire(S / f'RECALCUL_6C_{part}.json', res)
    print()
    print(R.groupby(['niveau', 'quoi']).agg(
        ecart_max=('ecart', 'max'), tolerance=('tolerance', 'first'),
        pire_marge=('marge', 'max'), hors=('accord', lambda v: int((~v).sum()))).to_string())
    print(f'\nlignes comparees {len(R)} | hors tolerance {len(hors)} | pire rapport a la tolerance '
          f'{R.marge.max():.4f} sur {pire.quoi} ({pire.cle})')
    print('VERDICT', res['verdict'])
    if not hors.empty:
        print(hors[['quoi', 'cle', 'recalcul', 'rapport', 'ecart', 'tolerance']].to_string(index=False))
