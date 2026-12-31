"""Recalcul INDEPENDANT, sujet par sujet, de chaque chiffre de l'etape 7B. python z_recalcul7b.py

Chaine de controle independante de celle de l'evaluation :

(a) MARD PAR SUJET depuis les PREDICTIONS BRUTES. Six reseaux, deux par bras, sont rejoues sur DEV et
    leur MARD par sujet est recalcule par une BOUCLE EXPLICITE sur les sujets — pas de np.bincount,
    donc un chemin de code entierement distinct de `metriques` — puis compare aux npz.

(b) CONTRASTES_7B.csv, chaque ligne : MARD_a, MARD_b, gain relatif, part de sujets ameliores, et les
    colonnes du test t, recalcules depuis les MARD par sujet. L'IC bootstrap est REPRODUIT avec la
    meme graine : c'est un controle de reproductibilite, pas d'independance, et c'est dit comme tel.

(c) RESULTATS_7B.csv et VALIDATION_7B.csv, lignes `moyenne` : moyenne des douze graines recalculee.

(d) PLACEBO_APPARIE_7B.csv : 30 coupes tirees avec une graine fixe, recalculees.

(e) PARTAGE_LAMBDA_7B.json : les deux parts, les douze valeurs de (i) et de (ii), et la lecture,
    re-derivees depuis les npz sans relire k_partage7b.py.

(f) TAU_7B.csv : chaque tau re-divise, et la ligne Pcal0 recalculee depuis les npz.

(g) Les verdicts re-derives depuis le CSV, sans relire JUGEMENT_*.json.

TOLERANCE FIXEE A LA DECIMALE D'ECRITURE, et la comparaison porte sur la VALEUR BRUTE, jamais sur une
valeur deja arrondie : c'est la cinquieme etape ou ce piege se presente (6B, 6C, 6E, etape 7).

Sortie : sorties\\RECALCUL_7B.json
"""
from commun7b import *
from stat6c import verifier_identite, NB
from h_placebo7b import mard, coupes, FEN
from scipy import stats
import sys

GR_ECH = 20261228           # graine du tirage des reseaux et des coupes a recontroler
N_RESEAUX = 2               # par bras
N_COUPES = 30
TOL_A = 1e-6                # ecart admis sur le MARD par sujet en float64 : voir mard_par_boucle.
#                             La variante qui reprend la conversion de `metriques` est exigee nulle a
#                             1e-12 : c est elle qui etablit la cause de l ecart residuel.
BRAS_R = ('D', 'Pcal', 'Pcal0')


def mard_par_boucle(pr, y, pat, k, comme_metriques=False):
    """MARD par sujet, par une boucle explicite. Aucun bincount : chemin distinct de `metriques`.

    DEUX VARIANTES, et la comparaison des deux est le controle. Etabli a l etape 7 :
    `comme_metriques=False` (la definition, tout en float64) laisse un ecart de l ordre de 1e-8 ;
    `comme_metriques=True`, qui refait la soustraction en float32 PUIS convertit, exactement comme la
    premiere ligne de `metriques` (`e = (pr - y).astype(float)`), tombe a zero exactement. La cause de
    l ecart est donc cette conversion-la, et rien d autre.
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


def ctrl(L, nom, lu, calcule, dec, entrees_arrondies=0, dec_entrees=None):
    """Compare sur la VALEUR BRUTE : |lu - calcule| <= un demi-pas de la decimale d'ecriture.

    `entrees_arrondies` : nombre de colonnes DEJA ARRONDIES dont le recalcul part. Chacune apporte son
    propre demi-pas. Sans cela, une colonne ecrite comme round(v - d, 9) et recalculee comme
    round(v, 9) - round(d, 9) peut s en ecarter de 1e-9, soit le double de la tolerance : c est une
    difference d ordre des operations, non un desaccord sur la grandeur, et c est le meme piege
    d arrondi que 6B, 6C, 6E et l etape 7, vu d un autre cote. 15 lignes de (f) l ont declenche au
    premier passage de ce script.
    """
    tol = 10. ** -dec / 2 + 1e-12
    if entrees_arrondies:
        tol += entrees_arrondies * 10. ** -(dec if dec_entrees is None else dec_entrees) / 2
    e = abs(float(lu) - float(calcule))
    L.append(dict(controle=nom, lu=float(lu), recalcule=float(calcule), ecart=e,
                  tolerance=tol, marge=e / tol if tol else 0., accord=bool(e <= tol)))


if __name__ == '__main__':
    verifier('PROTOCOLE_7B'); verifier_identite(); verrous_bien_places()
    L = []; info = {}
    rng = np.random.default_rng(GR_ECH)

    # ------------------------------------------------------------------ (a) predictions brutes
    if '--sans-gpu' not in sys.argv:
        from modeles7b import Jeu, creer, prevoir, DEV
        import torch
        from g_evaluer7b import RACINE
        ech = {b: sorted(rng.choice(sorted(GRAINES), N_RESEAUX, replace=False).tolist()) for b in BRAS_R}
        info['reseaux_rejoues'] = ech
        info['ecarts_a'] = {}
        jeu = Jeu('DEV', NT, avec_q=False, bras='Pcal')
        y = jeu.y.cpu().numpy(); pat = jeu.pat; k = int(pat.max()) + 1
        for bras in BRAS_R:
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
                info['ecarts_a'][f'{bras}|{s}'] = dict(boucle_float64=e64,
                                                       boucle_conversion_de_metriques=e32)
                print(f'  (a) {bras:6s} {s:4d} : ecart max sujet par sujet, float64 {e64:.3e} | '
                      f'avec la conversion de metriques {e32:.3e}', flush=True)
                del net
        del jeu; torch.cuda.empty_cache()
    else:
        info['reseaux_rejoues'] = 'saute (--sans-gpu)'

    # ------------------------------------------------------------------ (b) contrastes
    C = pd.read_csv(O / 'CONTRASTES_7B.csv', encoding='utf-8-sig')
    fen = dict(FEN)
    DET = {}
    for part in sorted(C.partition.unique()):
        det = mard(part)
        pf = P / part / 'mard_sujets_persistance.npz'
        if pf.exists():
            Z = np.load(pf); det['persistance'] = {0: Z[Z.files[0]]}
        DET[part] = det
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
    for nom, src, cf in (('RESULTATS_7B', S / 'DEV_COMPLET_7B.csv', O / 'RESULTATS_7B.csv'),
                         ('VALIDATION_7B', S / 'VALIDATION_COMPLET_7B.csv', O / 'VALIDATION_7B.csv')):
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
    PA = pd.read_csv(O / 'PLACEBO_APPARIE_7B.csv', encoding='utf-8-sig')
    PA = PA[PA.temoin == 'apparie_6c6']
    pick = rng.choice(len(PA), min(N_COUPES, len(PA)), replace=False)
    for i in pick:
        r = PA.iloc[int(i)]
        det = DET[str(r.partition)]
        A = [int(x) for x in str(r.groupe_a).split('-')]; B = [int(x) for x in str(r.groupe_b).split('-')]
        sel = fen[str(r.fenetre)]
        u = np.mean([det[r.bras][s] for s in A], 0)[:, sel].mean(1)
        v = np.mean([det[r.bras][s] for s in B], 0)[:, sel].mean(1)
        tag = f'(d) placebo {r.partition} | {r.bras} | {r.fenetre} | {r.groupe_a}'
        ctrl(L, tag + ' | gain', r.gain_relatif_pct, 100 * (1 - u.mean() / v.mean()), 5)
    print(f'  (d) placebo : {len(pick)} coupes recalculees', flush=True)

    # ------------------------------------------------------------------ (e) partage de lambda
    PL = lire(O / 'PARTAGE_LAMBDA_7B.json')
    parts_re = {}
    for part, d in PL['partitions'].items():
        det = DET[part]; gr = sorted(GRAINES)
        D_s = np.array([float(np.nanmean(det['D'][s][:, LONG])) for s in gr])
        P_s = np.array([float(np.nanmean(det['Pcal'][s][:, LONG])) for s in gr])
        X_s = np.array([float(np.nanmean(det['Pcal0'][s][:, LONG])) for s in gr])
        ex = EXCES[part]
        ctrl(L, f'(e) {part} | MARD_D', d['controle']['MARD_D'], D_s.mean(), 9)
        ctrl(L, f'(e) {part} | MARD_Pcal', d['controle']['MARD_Pcal'], P_s.mean(), 9)
        ctrl(L, f'(e) {part} | MARD_Pcal0', d['controle']['MARD_Pcal0'], X_s.mean(), 9)
        pl_ = (P_s.mean() - X_s.mean()) / ex; pc_ = (X_s.mean() - D_s.mean()) / ex
        ctrl(L, f'(e) {part} | part_lambda', d['ponctuel']['part_lambda'], pl_, 6)
        ctrl(L, f'(e) {part} | part_couplage', d['ponctuel']['part_couplage'], pc_, 6)
        i_s = (P_s - X_s) / ex
        with np.errstate(divide='ignore', invalid='ignore'):
            ii_s = (P_s - X_s) / (P_s - D_s)
        for s, v in zip(gr, i_s):
            ctrl(L, f'(e) {part} | (i) graine {s}', d['IC_i_denominateur_fixe']['par_graine'][str(s)], v, 6)
        for s, v in zip(gr, ii_s):
            ctrl(L, f'(e) {part} | (ii) graine {s}',
                 d['IC_ii_denominateur_apparie']['par_graine'][str(s)], v, 6)
        for nom, vv, dd in (('i', i_s, d['IC_i_denominateur_fixe']),
                            ('ii', ii_s, d['IC_ii_denominateur_apparie'])):
            m, sd, lo, hi = t_apparie(vv)
            ctrl(L, f'(e) {part} | ({nom}) moyenne', dd['moyenne'], m, 6)
            ctrl(L, f'(e) {part} | ({nom}) ecart_type', dd['ecart_type'], sd, 6)
            ctrl(L, f'(e) {part} | ({nom}) IC bas', dd['IC95'][0], lo, 6)
            ctrl(L, f'(e) {part} | ({nom}) IC haut', dd['IC95'][1], hi, 6)
        lect = lecture_du_partage(pl_)
        parts_re[part] = dict(part_lambda=round(pl_, 6), part_couplage=round(pc_, 6),
                              somme=round(pl_ + pc_, 12), lecture=lect,
                              lecture_du_fichier=d['lecture']['laquelle'],
                              concorde=bool(lect == d['lecture']['laquelle']),
                              denominateurs_negatifs=[str(s) for s, v in zip(gr, P_s - D_s) if v < 0])
        print(f'  (e) {part} : part de lambda {100 * pl_:.2f} %, lecture {lect} '
              f'(fichier : {d["lecture"]["laquelle"]})', flush=True)

    # ------------------------------------------------------------------ (f) tau
    TA = pd.read_csv(O / 'TAU_7B.csv', encoding='utf-8-sig')
    for _, r in TA[TA.statut == 'calcule'].iterrows():
        tag = f'(f) tau {r.partition} | {r.bras} | {r.horizon}'
        # les trois partent de colonnes deja arrondies a 9 decimales : deux chacune
        ctrl(L, tag + ' | numerateur', r.numerateur, r.MARD_bras - r.MARD_D, 9, 2)
        ctrl(L, tag + ' | denominateur', r.denominateur, r.MARD_prior_nu_Pcal - r.MARD_D, 9, 2)
        ctrl(L, tag, r.tau, (r.MARD_bras - r.MARD_D) / (r.MARD_prior_nu_Pcal - r.MARD_D), 6, 2, 9)
        if r.bras == 'Pcal0':
            det = DET[r.partition]
            sel = fen[str(r.horizon)]
            mo = np.mean([det['Pcal0'][s] for s in sorted(GRAINES)], 0)
            ctrl(L, tag + ' | MARD_Pcal0', r.MARD_bras, float(np.nanmean(mo[:, sel])), 9)
    print(f'  (f) tau : {len(TA[TA.statut == "calcule"])} lignes recalculees', flush=True)

    # ------------------------------------------------------------------ (g) les verdicts
    verdicts = {}
    for part in sorted(C.partition.unique()):
        c1 = C[(C.partition == part) & (C.contraste == 'Pcal0 contre D')
               & (C.horizon == '60-90-120')].iloc[0]
        c2 = C[(C.partition == part) & (C.contraste == 'Pcal0 contre Pcal')
               & (C.horizon == '60-90-120')].iloc[0]
        c4 = C[(C.partition == part) & (C.contraste == 'Pcal contre D')
               & (C.horizon == '60-90-120')].iloc[0]
        verdicts[part] = dict(
            non_inferiorite_etablie=bool(float(c1.t_IC_bas) > -MARGE_NI),
            borne_basse=float(c1.t_IC_bas), marge=-MARGE_NI,
            strictement_superieur=bool(float(c1.t_IC_bas) > 0),
            Pcal0_contre_Pcal=float(c2.t_gain_moyen_pct),
            Pcal0_contre_Pcal_IC=[float(c2.t_IC_bas), float(c2.t_IC_haut)],
            Pcal0_contre_Pcal_graines=[int(c2.t_graines_positives), int(c2.t_graines_negatives)],
            reprise_Pcal_contre_D_bootstrap=float(c4.gain_relatif_pct),
            reprise_Pcal_contre_D_test_t=float(c4.t_gain_moyen_pct),
            **parts_re.get(part, {}))

    T = pd.DataFrame(L)
    mauvais = T[~T.accord]
    out = dict(quand=maintenant(), **info, controles=len(T), hors_tolerance=len(mauvais),
               pire_marge=round(float(T.marge.max()), 6),
               regle='tolerance fixee a la decimale d ecriture, comparaison sur la valeur BRUTE ; pour '
                     'une colonne recalculee a partir de colonnes DEJA ARRONDIES, le demi-pas de '
                     'chaque entree s ajoute (voir ctrl)',
               premier_passage=dict(
                   quand='2026-12-28T01:16',
                   hors_tolerance=15, pire_marge=1.996013,
                   toutes='(f) tau ... | numerateur, aux deux partitions',
                   cause='TAU_7B.csv ecrit numerateur = round(MARD_bras - MARD_D, 9) tandis que ce '
                         'script le recalculait comme round(MARD_bras, 9) - round(MARD_D, 9) : deux '
                         'ordres d operation, ecart jusqu a 1e-9 pour une tolerance de 5,01e-10. '
                         'Aucun desaccord sur la grandeur elle-meme — les colonnes MARD, elles, '
                         'concordaient. Corrige en ajoutant le demi-pas de chaque entree arrondie, '
                         'et consigne ici plutot que masque.'),
               verdicts_re_derives=verdicts,
               verdict='ACCORD' if mauvais.empty else 'DIVERGENCE',
               divergences=[dict(r) for _, r in mauvais.iterrows()][:50])
    ecrire(S / 'RECALCUL_7B.json', out)
    print()
    print(f'{len(T)} controles, {len(mauvais)} hors tolerance, pire marge {T.marge.max():.4f} '
          f'-> {out["verdict"]}')
    if not mauvais.empty:
        print(mauvais[['controle', 'lu', 'recalcule', 'ecart', 'tolerance']].to_string(index=False))
    for part, v in verdicts.items():
        print(f'  {part} : non-inferiorite '
              f'{"ETABLIE" if v["non_inferiorite_etablie"] else "NON ETABLIE"} '
              f'(borne basse {v["borne_basse"]:+.5f}) | part de lambda '
              f'{100 * v.get("part_lambda", float("nan")):.2f} % -> lecture {v.get("lecture")}')
