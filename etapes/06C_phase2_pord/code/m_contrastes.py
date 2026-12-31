"""Phase 2 : contrastes apparies par sujet, regles de lecture de 3B. python m_contrastes.py

Les fonctions contraste() et lecture() reprennent mot pour mot celles de 3B\\code\\evaluer.py, pour que
la lecture soit la meme qu'a l'etape 3B et non une variante. Le MARD par sujet est d'abord moyenne sur
les graines, puis contraste par bootstrap apparie sur les sujets, avec les MEMES tirages pour tous les
contrastes.

Entrees : donnees_privees\\DEV\\mard_sujets_{D,Pcal,persistance}.npz et sorties\\DEV_COMPLET.csv
Sorties : RESULTATS_5.csv, CONTRASTES_5.csv, sorties\\JUGEMENT_5.json
"""
from commun5 import *
from itertools import combinations

NB = 5000
LONG = slice(4, 7)


def contraste(a, b, ix):
    """Gain relatif (%) de a contre b sur la moyenne des sujets. Identique a 3B."""
    g = 100 * (1 - a.mean() / b.mean())
    t = 100 * (1 - a[ix].mean(1) / b[ix].mean(1))
    lo, hi = np.percentile(t, [2.5, 97.5])
    p = max(1 / NB, 2 * min((t <= 0).mean(), (t >= 0).mean()))
    return g, lo, hi, min(1., p), t


def lecture(g, lo, hi):
    """Regles de 3B, sans modification."""
    if lo > 0 and g >= 1:
        return 'BENEFICE'
    if lo > -1 and hi < 1:
        return 'EQUIVALENCE'
    if hi < 0 and g <= -1:
        return 'PERTE'
    return 'INDETERMINE'


def charger():
    """MARD par sujet, moyenne sur les graines, par (bras, nt, w)."""
    Mo, det = {}, {}
    for b in ('D', 'Pcal', 'persistance'):
        f = D / 'DEV' / f'mard_sujets_{b}.npz'
        if not f.exists():
            continue
        Z = np.load(f)
        for key in Z.files:
            bras, nt, w, seed = key.split('|')
            det.setdefault((bras, int(nt), int(w)), {})[int(seed)] = Z[key]
    for c, g in det.items():
        Mo[c] = np.mean([g[s] for s in sorted(g)], 0)
    return Mo, det


if __name__ == '__main__':
    p = verifier('PROTOCOLE_5_PHASE2')
    reg = {r['role']: (int(r['nt']), int(r['w'])) for r in p['regimes']}
    c3c, cret = reg['configuration de 3C'], reg['cellule retenue en phase 1']
    Mo, det = charger()
    for c in [('D', *c3c), ('Pcal', *c3c), ('D', *cret), ('Pcal', *cret)]:
        assert c in Mo, f'manque : {c}'
        assert len(det[c]) == len(SEEDS), f'{c} : {len(det[c])} graines sur {len(SEEDS)}'
    k = len(Mo[('D', *cret)])
    ix = np.random.default_rng(G).integers(0, k, (NB, k))

    # ---- PLACEBO D ABORD. Contraste entre graines d un MEME bras au MEME regime : rien n y change
    # sauf l initialisation, donc tout gain mesure la est du bruit. Ce plancher est ecrit avant que le
    # contraste du prior ne soit lu, et sert ensuite a declarer un contraste NON MESURABLE.
    PL = []
    CELLULES2 = [('D', *c3c), ('Pcal', *c3c), ('D', *cret), ('Pcal', *cret)]
    for cle in CELLULES2:
        bras, nt, w = cle
        g = det[cle]
        for a, b in combinations(sorted(g), 2):
            u, v = g[a][:, LONG].mean(1), g[b][:, LONG].mean(1)
            gg, lo, hi, pv, _ = contraste(u, v, ix)
            PL.append(dict(phase=2, bras=bras, nt=nt, largeur=w, graine_a=a, graine_b=b,
                           MARD_a=round(float(u.mean()), 5), MARD_b=round(float(v.mean()), 5),
                           contraste=round(float(u.mean() - v.mean()), 5),
                           abs_contraste=round(abs(float(u.mean() - v.mean())), 5),
                           gain_relatif_pct=round(float(gg), 5), abs_gain_pct=round(abs(float(gg)), 5),
                           IC_bas=round(float(lo), 5), IC_haut=round(float(hi), 5),
                           nul_dans_IC=bool(lo <= 0 <= hi), sujets=k, tirages=NB))
    P2 = pd.DataFrame(PL)
    anc = O / 'PLACEBO_GRAINES_5.csv'
    if anc.exists():
        v1 = pd.read_csv(anc, encoding='utf-8-sig')
        P2 = pd.concat([v1[v1.get('phase', 1) == 1], P2], ignore_index=True)
    P2.to_csv(anc, index=False, encoding='utf-8-sig')
    plancher = (P2[P2.phase == 2].groupby(['bras', 'nt', 'largeur']).abs_gain_pct.max().to_dict())
    print('--- plancher de bruit entre graines, en points de % de gain relatif (lu AVANT le reste)')
    print(P2[P2.phase == 2].to_string(index=False))
    print()

    def mesurable(a, b, g):
        """NON MESURABLE si le plancher de bruit des deux bras depasse la moitie de l effet observe."""
        sol = max(plancher.get(a, 0.0), plancher.get(b, 0.0))
        return ('NON MESURABLE' if sol > abs(g) / 2 else 'mesurable'), sol

    PAIRES = [(('Pcal', *cret), ('D', *cret), 'principal', 'le prior a la cellule retenue'),
              (('Pcal', *c3c), ('D', *c3c), 'secondaire', 'le prior a la configuration de 3C'),
              (('D', *cret), ('D', *c3c), 'contexte', 'contexte et capacite, bras sans prior'),
              (('Pcal', *cret), ('Pcal', *c3c), 'contexte', 'contexte et capacite, bras avec prior'),
              (('D', *cret), ('persistance', 0, 0), 'reference', 'sans prior contre persistance'),
              (('Pcal', *cret), ('persistance', 0, 0), 'reference', 'sans et avec prior contre persistance'),
              (('D', *c3c), ('persistance', 0, 0), 'reference', '3C sans prior contre persistance')]

    C = []; TJ = {}
    for a, b, role, quoi in PAIRES:
        if b not in Mo:
            print('absent, ignore :', b); continue
        for nom, sel in [('60-90-120', LONG), *[(str(h), slice(j, j + 1)) for j, h in enumerate(H)]]:
            u, v = Mo[a][:, sel].mean(1), Mo[b][:, sel].mean(1)
            g, lo, hi, pv, t = contraste(u, v, ix)
            if nom == '60-90-120':
                TJ[(a, b)] = t
            mes, sol = mesurable(a, b, g)
            C.append(dict(contraste=f'{a[0]} {a[1]}/{a[2]} contre {b[0]} {b[1]}/{b[2]}', role=role,
                          quoi=quoi, horizon=nom, sujets=k, tirages=NB,
                          MARD_a=round(float(u.mean()), 9), MARD_b=round(float(v.mean()), 9),
                          gain_relatif_pct=round(float(g), 5), IC95_bas=round(float(lo), 5),
                          IC95_haut=round(float(hi), 5), p_bootstrap=round(float(pv), 5),
                          sujets_ameliores_pct=round(100 * float((u < v).mean()), 2),
                          plancher_graines_pct=round(float(sol), 5), mesurable=mes,
                          lecture=lecture(g, lo, hi) if mes == 'mesurable' else 'NON MESURABLE'))

    # ---- difference des differences : le gain du prior change-t-il de regime a regime ?
    ta, tb = TJ[(('Pcal', *cret), ('D', *cret))], TJ[(('Pcal', *c3c), ('D', *c3c))]
    d = ta - tb
    ga = 100 * (1 - Mo[('Pcal', *cret)][:, LONG].mean(1).mean() / Mo[('D', *cret)][:, LONG].mean(1).mean())
    gb = 100 * (1 - Mo[('Pcal', *c3c)][:, LONG].mean(1).mean() / Mo[('D', *c3c)][:, LONG].mean(1).mean())
    lo, hi = np.percentile(d, [2.5, 97.5])
    pv = min(1., max(1 / NB, 2 * min((d <= 0).mean(), (d >= 0).mean())))
    C.append(dict(contraste='gain du prior : cellule retenue moins configuration de 3C', role='interaction',
                  quoi='le gain du prior change-t-il de regime a regime', horizon='60-90-120', sujets=k,
                  tirages=NB, MARD_a=round(float(ga), 9), MARD_b=round(float(gb), 9),
                  gain_relatif_pct=round(float(ga - gb), 5), IC95_bas=round(float(lo), 5),
                  IC95_haut=round(float(hi), 5), p_bootstrap=round(float(pv), 5),
                  sujets_ameliores_pct=float('nan'),
                  plancher_graines_pct=round(max(plancher.values()) if plancher else 0.0, 5),
                  mesurable=('NON MESURABLE' if (max(plancher.values()) if plancher else 0.)
                             > abs(ga - gb) / 2 else 'mesurable'),
                  lecture='difference de gains en points de %, non soumise aux regles de 3B'))

    CT = pd.DataFrame(C)
    CT.to_csv(O / 'CONTRASTES_5.csv', index=False, encoding='utf-8-sig')

    # ---- RESULTATS_5.csv : toutes les mesures par reseau, plus la moyenne des graines
    T = pd.read_csv(S / 'DEV_COMPLET.csv', encoding='utf-8-sig')
    mes = [c for c in ('MARD', 'MAE', 'RMSE', 'biais', 'MARD_hypo', 'MARD_hyper') if c in T.columns]
    moy = (T.groupby(['bras', 'nt', 'w', 'horizon'])[mes].mean().reset_index())
    moy['graine'] = 'moyenne'
    R = pd.concat([T, moy], ignore_index=True).sort_values(['bras', 'nt', 'w', 'horizon', 'graine'])
    R.to_csv(O / 'RESULTATS_5.csv', index=False, encoding='utf-8-sig')

    pr = CT[(CT.role == 'principal') & (CT.horizon == '60-90-120')].iloc[0]
    ecrire(S / 'JUGEMENT_5.json', {
        'contraste_principal': {c: (float(pr[c]) if c not in ('contraste', 'role', 'quoi', 'horizon',
                                                              'mesurable', 'lecture') else pr[c])
                                for c in ('contraste', 'horizon', 'MARD_a', 'MARD_b', 'gain_relatif_pct',
                                          'IC95_bas', 'IC95_haut', 'p_bootstrap',
                                          'plancher_graines_pct', 'mesurable', 'lecture')},
        'regimes': {'configuration de 3C': list(c3c), 'cellule retenue': list(cret)},
        'graines': list(SEEDS), 'sujets': k, 'tirages': NB,
        'regles': 'identiques a 3B (evaluer.py), seuil de 1 %',
        'placebo_avant_tout': 'le plancher de bruit entre graines a ete calcule et ecrit avant la lecture '
                              'du contraste ; un effet qui ne depasse pas deux fois ce plancher est '
                              'declare NON MESURABLE',
        'plancher_par_bras_et_regime_pct': {f'{b} {n}/{w}': round(float(v), 5)
                                            for (b, n, w), v in sorted(plancher.items())},
        'VALIDATION': 'fermee : ce jugement ne porte que sur DEV'})

    print(CT.to_string(index=False))
