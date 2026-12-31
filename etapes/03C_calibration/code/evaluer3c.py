"""Evaluation 3C. python evaluer3c.py DEV | ouvrir | VALIDATION

ouvrir : fige les empreintes des 12 reseaux et ouvre VALIDATION pour la SECONDE fois.
"""
from modeles3c import *
import sys

PAIRES = [('Pcal', 'D2', 'principal'),
          ('Pcal', 'Pcal0', 'residu physique'),
          ('Pcal', 'M', 'insuline et repas'),
          ('M', 'D2', 'retour vers la moyenne'),
          ('prior calibre seul', 'prior M seul', 'prior sans reseau')]
SANS_RESEAU = ('prior calibre seul', 'prior M seul', 'prior de population seul', 'persistance')
NB = 5000
LONG = slice(4, 7)


def metriques(pr, y, pat, k):
    """dict -> (patients,7) ; NaN si aucun cas."""
    e = (pr - y).astype(float); r = {}

    def moy(v, m=None):
        a = np.stack([np.bincount(pat, (v[:, j] if m is None else np.where(m[:, j], v[:, j], 0)), k)
                      for j in range(7)], 1)
        n = np.stack([np.bincount(pat, None if m is None else m[:, j].astype(float), k) for j in range(7)], 1)
        with np.errstate(all='ignore'):
            return np.where(n > 0, a / n, np.nan)

    r['MARD'] = 100 * moy(abs(e) / y); r['MAE'] = moy(abs(e)); r['RMSE'] = np.sqrt(moy(e * e))
    r['biais'] = moy(e)
    for nom, m in (('hypo', y < 3.9), ('hyper', y > 10)):
        r['MARD_' + nom] = 100 * moy(abs(e) / y, m); r['MAE_' + nom] = moy(abs(e), m)
        r['biais_' + nom] = moy(e, m)
    return r


def contraste(a, b, rng_idx):
    g = 100 * (1 - a.mean() / b.mean())
    t = 100 * (1 - a[rng_idx].mean(1) / b[rng_idx].mean(1))
    lo, hi = np.percentile(t, [2.5, 97.5])
    p = max(1 / NB, 2 * min((t <= 0).mean(), (t >= 0).mean()))
    return g, lo, hi, min(1., p)


def lecture(g, lo, hi):
    if lo > 0 and g >= 1:
        return 'BENEFICE'
    if lo > -1 and hi < 1:
        return 'EQUIVALENCE'
    if hi < 0 and g <= -1:
        return 'PERTE'
    return 'INDETERMINE'


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); q = np.empty(len(p)); m = 0.
    for r, i in enumerate(o):
        m = max(m, min(1., p[i] * (len(p) - r))); q[i] = m
    return q


def groupes_de(mt, part):
    """etude, age, et quartiles de la part des evenements du controle de plausibilite."""
    ag = np.where(mt.age < 18, '<18', '>=18')
    gr = {('etude', 'TOTAL'): np.ones(len(mt), bool)}
    gr.update({('etude', s): (mt.etude == s).values for s in sorted(mt.etude.unique())})
    gr.update({('age', a): ag == a for a in ('<18', '>=18')})
    pl = pd.read_csv(S / f'PLAUSIBILITE_{part}.csv', encoding='utf-8-sig')
    pl = pl[pl.partition == part].sort_values('indice')
    v = pl.part_evenements.to_numpy(float)
    assert len(v) == len(mt), 'plausibilite et patients desaccordes'
    q = np.nanpercentile(v, [25, 50, 75])
    lab = np.where(v <= q[0], 'Q1 (prior le moins reactif)',
                   np.where(v <= q[1], 'Q2', np.where(v <= q[2], 'Q3', 'Q4 (prior le plus reactif)')))
    gr.update({('part evenements', a): lab == a for a in sorted(set(lab))})
    return gr, q, v


def analyser(X, mt, part, sortie):
    gr, q, v = groupes_de(mt, part)
    L = []
    for (ty, n), m in gr.items():
        if m.sum() < 3:
            continue
        for b, gs in X.items():
            moy = {c: np.nanmean([gs[s][c] for s in gs], 0) for c in next(iter(gs.values()))}
            for s, d in [*gs.items(), ('moyenne', moy)]:
                for j, h in [*enumerate(H), ('long', '60-90-120')]:
                    L.append(dict(bras=b, type_groupe=ty, groupe=n, horizon=h, graine=s,
                                  patients=int(m.sum()), origines=int(mt.n[m].sum()),
                                  **{c: round(float(np.nanmean(w[m][:, LONG] if j == 'long' else w[m][:, j])), 5)
                                     for c, w in d.items()}))
    R = pd.DataFrame(L); R.to_csv(sortie / 'RESULTATS_3C.csv', index=False, encoding='utf-8-sig')
    Mo = {b: np.mean([gs[s]['MARD'] for s in gs], 0) for b, gs in X.items()}
    C = []
    for (ty, n), m in gr.items():
        k = int(m.sum())
        if k < 10:
            continue
        ix = np.random.default_rng(G).integers(0, k, (NB, k)); T = []
        for a, b, r in PAIRES:
            for nom, sel in [('60-90-120', LONG), *[(str(h), slice(j, j + 1)) for j, h in enumerate(H)]]:
                u, w = Mo[a][m][:, sel].mean(1), Mo[b][m][:, sel].mean(1)
                g, lo, hi, p = contraste(u, w, ix)
                T.append(dict(type_groupe=ty, groupe=n, patients=k, contraste=f'{a} contre {b}', role=r,
                              horizon=nom, MARD_a=u.mean(), MARD_b=w.mean(), gain_relatif_pct=g,
                              IC95_bas=lo, IC95_haut=hi, p_bootstrap=p,
                              patients_ameliores_pct=100 * (u < w).mean(), lecture=lecture(g, lo, hi)))
        i = [j for j, x in enumerate(T) if x['horizon'] == '60-90-120' and x['role'] != 'principal']
        for j, p in zip(i, holm([T[j]['p_bootstrap'] for j in i])):
            T[j]['p_Holm'] = p
        C += T
    C = pd.DataFrame(C); C.round(5).to_csv(sortie / 'CONTRASTES_3C.csv', index=False, encoding='utf-8-sig')
    z = C[(C.role == 'principal') & (C.horizon == '60-90-120')].set_index('groupe')
    x = z.loc['TOTAL']
    J = dict(date=maintenant(), partition=part,
             principal={c: (float(x[c]) if c != 'lecture' else x[c]) for c in
                        ('gain_relatif_pct', 'IC95_bas', 'IC95_haut', 'MARD_a', 'MARD_b', 'lecture')},
             par_etude={s: {c: (float(z.loc[s][c]) if c != 'lecture' else z.loc[s][c]) for c in
                            ('gain_relatif_pct', 'IC95_bas', 'IC95_haut', 'lecture')}
                        for s in ('Loop', 'ReplaceBG') if s in z.index},
             quartiles_part_evenements=[round(float(a), 4) for a in q])
    J['general'] = bool(x.lecture == 'BENEFICE' and
                        all(np.sign(w['gain_relatif_pct']) == np.sign(x.gain_relatif_pct)
                            for w in J['par_etude'].values()))
    (sortie / 'JUGEMENT_3C.json').write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding='utf-8')
    return R, C, J


def tout(part, racine, sortie):
    mt = pd.read_pickle(D / part / 'patients.pkl'); k = len(mt); X = {}
    A, rho = capteur()
    for prior, bras in (('calibre', ('D2', 'Pcal', 'Pcal0')), ('M', ('M',)), ('population', ())):
        E = Jeu(part, prior, False)
        y = E.y.cpu().numpy(); pat = E.pat
        for b in bras:
            X[b] = {}
            for s in SEEDS:
                net = creer(b, s, E.c.shape[1])
                net.load_state_dict(torch.load(racine / b / str(s) / 'meilleur.pt', map_location=DEV,
                                               weights_only=True))
                X[b][s] = metriques(prevoir(E, net).cpu().numpy(), y, pat, k)
        nom = {'calibre': 'prior calibre seul', 'M': 'prior M seul',
               'population': 'prior de population seul'}[prior]
        X[nom] = {0: metriques(E.prior_seul().cpu().numpy(), y, pat, k)}
        if prior == 'calibre':
            g = E.g0.cpu().numpy()
            X['persistance'] = {0: metriques(np.repeat(g[:, None], 7, 1), y, pat, k)}
        del E
        torch.cuda.empty_cache()
    np.savez_compressed(D / part / 'metriques_patients_3C.npz',
                        **{f'{b}|{s}|{c}': w for b, gs in X.items() for s, d in gs.items()
                           for c, w in d.items()})
    return analyser(X, mt, part, sortie)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'DEV':
        verifier('PROTOCOLE_3C_LOCK')
        d = S / 'dev'; d.mkdir(exist_ok=True)
        R, C, J = tout('DEV', M, d)
        print(json.dumps(J, ensure_ascii=False, indent=1))
    elif a == 'ouvrir':
        L = verifier('PROTOCOLE_3C_LOCK')
        for n, h in L['code_sha256'].items():
            assert sha(O / 'code' / n) == h, 'code modifie : ' + n
        m = {f'{b}/{s}': sha(M / b / str(s) / 'meilleur.pt') for b in BRAS for s in SEEDS}
        print(verrou('OUVERTURE_VALIDATION_3C', dict(
            date=maintenant(), modeles_sha256=m,
            regle='seconde ouverture de VALIDATION ; aucun choix de modele n y est fait',
            limite='VALIDATION a deja servi en 3B : ce n est plus une confirmation totalement '
                   'independante. Une confirmation propre exigera l etape 3D.')))
    elif a == 'VALIDATION':
        m = verifier('OUVERTURE_VALIDATION_3C')['modeles_sha256']
        for k, h in m.items():
            assert sha(M / k / 'meilleur.pt') == h, 'modele modifie : ' + k
        R, C, J = tout('VALIDATION', M, O)
        print(json.dumps(J, ensure_ascii=False, indent=1))
