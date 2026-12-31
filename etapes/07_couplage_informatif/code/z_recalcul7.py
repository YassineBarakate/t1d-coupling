"""Recalcul INDEPENDANT, sujet par sujet, de chaque chiffre de l'etape 7. python z_recalcul7.py

Chaine de controle independante de celle de l'evaluation :

(a) MARD PAR SUJET depuis les PREDICTIONS BRUTES. Six reseaux, deux par bras, sont rejoues sur DEV et
    leur MARD par sujet est recalcule par une BOUCLE EXPLICITE sur les sujets — pas de np.bincount,
    donc un chemin de code entierement distinct de `metriques` — puis compare aux npz. Tolerance 1e-12.

(b) CONTRASTES_7.csv, chaque ligne : MARD_a, MARD_b, gain relatif, part de sujets ameliores, et les
    quatre colonnes du test t, recalcules depuis les MARD par sujet. L'IC bootstrap est REPRODUIT avec
    la meme graine : c'est un controle de reproductibilite, pas d'independance, et c'est dit comme tel.

(c) RESULTATS_7.csv et VALIDATION_7.csv, lignes `moyenne` : moyenne des douze graines recalculee.

(d) PLACEBO_APPARIE_7.csv : 30 coupes tirees avec une graine fixe, recalculees.

(e) Les deux verdicts preenregistres re-derives depuis le CSV, sans relire JUGEMENT_*.json.

TOLERANCE FIXEE A LA DECIMALE D'ECRITURE, et la comparaison porte sur la VALEUR BRUTE, jamais sur une
valeur deja arrondie : c'est la quatrieme etape ou ce piege se presente (6B, 6C, 6E).

Sortie : sorties\\RECALCUL_7.json
"""
from commun7 import *
from stat6c import verifier_identite, NB
from h_placebo7 import mard, coupes, FEN
from scipy import stats
import sys

GR_ECH = 20261226           # graine du tirage des reseaux et des coupes a recontroler
N_RESEAUX = 2               # par bras
N_COUPES = 30
TOL_A = 1e-6                # ecart admis sur le MARD par sujet en float64 : voir mard_par_boucle.
                            # Les MARD par sujet valent de l ordre de 2 a 30 ; 1e-6 est donc 7 ordres
                            # sous la mesure. La variante qui reprend la conversion de `metriques`,
                            # elle, est exigee nulle a 1e-12 : c est elle qui etablit la cause.


def mard_par_boucle(pr, y, pat, k, comme_metriques=False):
    """MARD par sujet, par une boucle explicite. Aucun bincount : chemin distinct de `metriques`.

    DEUX VARIANTES, et la comparaison des deux est le controle.

    `comme_metriques=False` (la definition) : tout en float64. Ecart au npz : de l ordre de 1e-8.
    `comme_metriques=True` : la soustraction `pr - y` est faite en float32 PUIS convertie, exactement
    comme la premiere ligne de `metriques` (`e = (pr - y).astype(float)`, ou pr et y arrivent en
    float32 du GPU). Ecart au npz attendu : nul a 1e-12.

    Si la seconde variante tombe a zero et la premiere a 1e-8, la cause de l ecart est etablie — c est
    cette conversion-la, et rien d autre. Un premier passage accumulait aussi les moyennes en float32
    et donnait 1.269e-04 sur D|397 ; ce n etait que la precision de ma boucle.
    """
    pr = np.asarray(pr); y = np.asarray(y)
    if comme_metriques:
        e = np.abs((pr - y).astype(float))          # soustraction en float32, comme `metriques`
        yy = y.astype(float)
    else:
        e = np.abs(pr.astype(np.float64) - y.astype(np.float64))
        yy = y.astype(np.float64)
    out = np.full((k, 7), np.nan)
    for s in range(k):
        m = pat == s
        if m.any():
            out[s] = 100 * (e[m] / yy[m]).mean(0)
    return out


def t_apparie(ga):
    """Test t apparie, reecrit : moyenne, ecart-type non biaise, IC de Student a 95 %."""
    n = len(ga); m = float(np.mean(ga))
    sd = float(np.sqrt(np.sum((np.asarray(ga) - m) ** 2) / (n - 1)))
    se = sd / np.sqrt(n); tc = float(stats.t.ppf(.975, n - 1))
    return m, sd, m - tc * se, m + tc * se


def ctrl(L, nom, lu, calcule, dec):
    """Compare sur la VALEUR BRUTE : |lu - calcule| <= un demi-pas de la decimale d'ecriture."""
    tol = 10. ** -dec / 2 + 1e-12
    e = abs(float(lu) - float(calcule))
    L.append(dict(controle=nom, lu=float(lu), recalcule=float(calcule), ecart=e,
                  tolerance=tol, marge=e / tol if tol else 0., accord=bool(e <= tol)))


if __name__ == '__main__':
    verifier('PROTOCOLE_7'); verifier_identite()
    L = []; info = {}
    rng = np.random.default_rng(GR_ECH)

    # ------------------------------------------------------------------ (a) predictions brutes
    if '--sans-gpu' not in sys.argv:
        from modeles7 import Jeu, creer, prevoir, DEV
        import torch
        from g_evaluer7 import RACINE
        ech = {b: sorted(rng.choice(sorted(GRAINES), N_RESEAUX, replace=False).tolist()) for b in BRAS}
        info['reseaux_rejoues'] = ech
        jeu = None; ctx = None
        for bras in BRAS:
            src = 'Pin' if bras == 'Pin' else 'Pcal'
            if src != ctx:
                del jeu; jeu = None; torch.cuda.empty_cache()
                jeu = Jeu('DEV', NT, avec_q=False, bras=src); ctx = src
                y = jeu.y.cpu().numpy(); pat = jeu.pat
                k = int(pat.max()) + 1
            Z = np.load(P / 'DEV' / f'mard_sujets_{bras}.npz')
            for s in ech[bras]:
                rd = RACINE[bras] / bras / f'{NT}_{W}' / str(s)
                net = creer(bras, NT, W, s, jeu.c.shape[1])
                net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=DEV, weights_only=True))
                pr = prevoir(jeu, net).cpu().numpy()
                ref = Z[f'{bras}|{NT}|{W}|{s}']
                e64 = float(np.nanmax(np.abs(mard_par_boucle(pr, y, pat, k) - ref)))
                e32 = float(np.nanmax(np.abs(mard_par_boucle(pr, y, pat, k, True) - ref)))
                L.append(dict(controle=f'(a) MARD par sujet, boucle float64 | {bras} {s}',
                              lu=0., recalcule=e64, ecart=e64, tolerance=TOL_A,
                              marge=e64 / TOL_A, accord=bool(e64 <= TOL_A)))
                L.append(dict(controle=f'(a) MARD par sujet, boucle + conversion de metriques | '
                                       f'{bras} {s}',
                              lu=0., recalcule=e32, ecart=e32, tolerance=1e-12,
                              marge=e32 / 1e-12, accord=bool(e32 <= 1e-12)))
                print(f'  (a) {bras:5s} {s:4d} : ecart max sujet par sujet, float64 {e64:.3e} | '
                      f'avec la conversion de metriques {e32:.3e}', flush=True)
                del net
            torch.cuda.empty_cache()
    else:
        info['reseaux_rejoues'] = 'saute (--sans-gpu)'

    # ------------------------------------------------------------------ (b) contrastes
    C = pd.read_csv(O / 'CONTRASTES_7.csv', encoding='utf-8-sig')
    fen = dict(FEN)
    for part in sorted(C.partition.unique()):
        det = mard(part)
        pf = P / part / 'mard_sujets_persistance.npz'
        if pf.exists():
            Z = np.load(pf); det['persistance'] = {0: Z[Z.files[0]]}
        Mo = {b: np.mean([g[s] for s in sorted(g)], 0) for b, g in det.items()}
        k = len(Mo['D'])
        ix = np.random.default_rng(G).integers(0, k, (NB, k))
        for _, r in C[C.partition == part].iterrows():
            a, b = str(r.contraste).split(' contre ')
            sel = fen[str(r.horizon)]
            u, v = Mo[a][:, sel].mean(1), Mo[b][:, sel].mean(1)
            tag = f'(b) {part} | {r.contraste} | {r.horizon}'
            ctrl(L, tag + ' | MARD_a', r.MARD_a, u.mean(), 9)
            ctrl(L, tag + ' | MARD_b', r.MARD_b, v.mean(), 9)
            ctrl(L, tag + ' | gain', r.gain_relatif_pct, 100 * (1 - u.mean() / v.mean()), 5)
            ctrl(L, tag + ' | sujets_ameliores', r.sujets_ameliores_pct, 100 * (u < v).mean(), 2)
            t = 100 * (1 - u[ix].mean(1) / v[ix].mean(1))
            lo, hi = np.percentile(t, [2.5, 97.5])
            ctrl(L, tag + ' | IC_bas (reproduction)', r.IC95_bas, lo, 5)
            ctrl(L, tag + ' | IC_haut (reproduction)', r.IC95_haut, hi, 5)
            if b != 'persistance':
                ga = [100 * (1 - det[a][s][:, sel].mean(1).mean() / det[b][s][:, sel].mean(1).mean())
                      for s in sorted(GRAINES)]
                m, sd, blo, bhi = t_apparie(ga)
                ctrl(L, tag + ' | t_gain', r.t_gain_moyen_pct, m, 5)
                ctrl(L, tag + ' | t_ecart_type', r.t_ecart_type, sd, 5)
                ctrl(L, tag + ' | t_IC_bas', r.t_IC_bas, blo, 5)
                ctrl(L, tag + ' | t_IC_haut', r.t_IC_haut, bhi, 5)
                ctrl(L, tag + ' | t_positives', r.t_graines_positives, sum(1 for x in ga if x > 0), 0)
                ctrl(L, tag + ' | t_negatives', r.t_graines_negatives, sum(1 for x in ga if x < 0), 0)
        print(f'  (b) {part} : {len(C[C.partition == part])} lignes de contraste recalculees', flush=True)

    # ------------------------------------------------------------------ (c) lignes moyenne
    for nom, src, cf in (('RESULTATS_7', S / 'DEV_COMPLET_7.csv', O / 'RESULTATS_7.csv'),
                         ('VALIDATION_7', S / 'VALIDATION_COMPLET_7.csv', O / 'VALIDATION_7.csv')):
        if not (src.exists() and cf.exists()):
            continue
        T = pd.read_csv(src, encoding='utf-8-sig'); R = pd.read_csv(cf, encoding='utf-8-sig')
        M = R[R.graine.astype(str) == 'moyenne']
        mes = [c for c in ('MARD', 'MAE', 'RMSE', 'biais', 'MARD_hypo', 'MARD_hyper') if c in T.columns]
        for _, r in M.iterrows():
            g = T[(T.bras == r.bras) & (T.horizon.astype(str) == str(r.horizon))]
            assert len(g) == len(GRAINES), f'{nom} {r.bras} {r.horizon} : {len(g)} graines'
            for c in mes:
                ctrl(L, f'(c) {nom} | {r.bras} | {r.horizon} | {c}', r[c], g[c].mean(), 9)
        print(f'  (c) {nom} : {len(M)} lignes moyenne recalculees', flush=True)

    # ------------------------------------------------------------------ (d) coupes de placebo
    PA = pd.read_csv(O / 'PLACEBO_APPARIE_7.csv', encoding='utf-8-sig')
    PA = PA[PA.temoin == 'apparie_6c6']
    pick = rng.choice(len(PA), min(N_COUPES, len(PA)), replace=False)
    for i in pick:
        r = PA.iloc[int(i)]
        det = mard(str(r.partition))
        A = [int(x) for x in str(r.groupe_a).split('-')]; B = [int(x) for x in str(r.groupe_b).split('-')]
        sel = fen[str(r.fenetre)]
        u = np.mean([det[r.bras][s] for s in A], 0)[:, sel].mean(1)
        v = np.mean([det[r.bras][s] for s in B], 0)[:, sel].mean(1)
        tag = f'(d) placebo {r.partition} | {r.bras} | {r.fenetre} | {r.groupe_a}'
        ctrl(L, tag + ' | gain', r.gain_relatif_pct, 100 * (1 - u.mean() / v.mean()), 5)
    print(f'  (d) placebo : {len(pick)} coupes recalculees', flush=True)

    # ------------------------------------------------------------------ (e) les deux verdicts
    verdicts = {}
    for part in sorted(C.partition.unique()):
        c1 = C[(C.partition == part) & (C.contraste == 'Pin contre D') & (C.horizon == '60-90-120')].iloc[0]
        c2 = C[(C.partition == part) & (C.contraste == 'Pin contre D') & (C.horizon == '5')].iloc[0]
        verdicts[part] = dict(
            non_inferiorite_etablie=bool(float(c1.t_IC_bas) > -MARGE_NI),
            borne_basse=float(c1.t_IC_bas), marge=-MARGE_NI,
            strictement_superieur=bool(float(c1.t_IC_bas) > 0),
            court_positif=bool(float(c2.t_gain_moyen_pct) > 0),
            court_separable_holm=bool(float(c2.t_p_holm) < .05),
            court_atteint_seuil=bool(float(c2.t_gain_moyen_pct) >= SEUIL_COURT),
            gain_court=float(c2.t_gain_moyen_pct), seuil=SEUIL_COURT)
        verdicts[part]['court_succes'] = bool(verdicts[part]['court_positif']
                                              and verdicts[part]['court_separable_holm']
                                              and verdicts[part]['court_atteint_seuil'])

    T = pd.DataFrame(L)
    mauvais = T[~T.accord]
    out = dict(quand=maintenant(), **info, controles=len(T), hors_tolerance=len(mauvais),
               pire_marge=round(float(T.marge.max()), 6),
               regle='tolerance fixee a la decimale d ecriture, comparaison sur la valeur BRUTE',
               verdicts_re_derives=verdicts,
               verdict='ACCORD' if mauvais.empty else 'DIVERGENCE',
               divergences=[dict(r) for _, r in mauvais.iterrows()][:50])
    ecrire(S / 'RECALCUL_7.json', out)
    print()
    print(f'{len(T)} controles, {len(mauvais)} hors tolerance, pire marge {T.marge.max():.4f} '
          f'-> {out["verdict"]}')
    if not mauvais.empty:
        print(mauvais[['controle', 'lu', 'recalcule', 'ecart', 'tolerance']].to_string(index=False))
    for part, v in verdicts.items():
        print(f'  {part} : non-inferiorite {"ETABLIE" if v["non_inferiorite_etablie"] else "NON ETABLIE"}'
              f' (borne basse {v["borne_basse"]:+.5f}, marge {v["marge"]:+.4f}) | gain court '
              f'{v["gain_court"]:+.5f} -> {"SUCCES" if v["court_succes"] else "ECHEC"}')
