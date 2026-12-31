"""Diagnostic ecrit APRES le verrou du protocole : il ne change aucun resultat.

Mesure le plancher de bruit entre graines (contraste placebo : deux graines du MEME bras,
meme bootstrap apparie par patient que les contrastes du mandat) et resume le surapprentissage
observe dans les journaux d entrainement de 3C, compare a ceux de 3B.

python -B diagnostic3c.py
"""
from commun import *
import itertools

NB = 5000
LONG = slice(4, 7)
BRAS = ('D2', 'Pcal', 'Pcal0', 'M')


def placebo(part):
    """Contraste graine contre graine, a l interieur d un meme bras."""
    z = np.load(D / part / 'metriques_patients_3C.npz')
    out = {}
    for b in BRAS:
        Mp = {s: z[f'{b}|{s}|MARD'] for s in SEEDS}
        k = len(Mp[SEEDS[0]])
        ix = np.random.default_rng(G).integers(0, k, (NB, k))
        r = []
        for a, c in itertools.combinations(SEEDS, 2):
            u = Mp[a][:, LONG].mean(1)
            w = Mp[c][:, LONG].mean(1)
            g = 100 * (1 - u.mean() / w.mean())
            t = 100 * (1 - u[ix].mean(1) / w[ix].mean(1))
            lo, hi = np.percentile(t, [2.5, 97.5])
            r.append(dict(couple=f'{a} contre {c}', gain_relatif_pct=round(float(g), 4),
                          IC95_bas=round(float(lo), 4), IC95_haut=round(float(hi), 4),
                          exclut_zero=bool(lo > 0 or hi < 0)))
        out[b] = dict(MARD_par_graine={str(s): round(float(Mp[s][:, LONG].mean()), 4) for s in SEEDS},
                      etendue_point=round(float(max(Mp[s][:, LONG].mean() for s in SEEDS)
                                               - min(Mp[s][:, LONG].mean() for s in SEEDS)), 4),
                      couples=r,
                      ecart_max_pct=round(float(max(abs(x['gain_relatif_pct']) for x in r)), 4))
    return out


def courbes(racine, bras, etiquette):
    """Epoque retenue, MARD DEV de la derniere epoque, et degradation apres le minimum."""
    out = {}
    for b in bras:
        for s in SEEDS:
            f = Path(racine) / b / str(s) / 'fini.json'
            if not f.exists():
                continue
            d = lire(f)
            h = [e['DEV_long'] for e in d['hist']]
            out[f'{b}/{s}'] = dict(meilleure_epoque=d['meilleure_epoque'],
                                   DEV_min=round(min(h), 4), DEV_fin=round(h[-1], 4),
                                   degradation_point=round(h[-1] - min(h), 4),
                                   obs_debut=round(d['hist'][0]['obs'], 5),
                                   obs_fin=round(d['hist'][-1]['obs'], 5))
    ep = [v['meilleure_epoque'] for v in out.values()]
    dg = [v['degradation_point'] for v in out.values()]
    return dict(etiquette=etiquette, reseaux=out,
                epoque_min=min(ep), epoque_max=max(ep),
                degradation_mediane_point=round(float(np.median(dg)), 4),
                degradation_max_point=round(float(max(dg)), 4))


def normes():
    """Les constantes de normalisation de 3C contre celles de 3B."""
    a = lire(S / 'NORMES.json')
    b = lire(B3 / 'sorties' / 'NORMES.json')
    r = {}
    for k in a:
        x = np.asarray(a[k], float).ravel()
        y = np.asarray(b[k], float).ravel()
        if x.shape != y.shape:
            r[k] = 'formes differentes'
            continue
        d = np.abs(x - y)
        r[k] = dict(ecart_absolu_max=round(float(d.max()), 6),
                    ecart_relatif_max_hors_zero=round(
                        float(np.max(d[np.abs(y) > 1e-3] / np.abs(y[np.abs(y) > 1e-3]))), 6)
                    if (np.abs(y) > 1e-3).any() else None)
    return r


def pourcentages():
    """Les proportions des sorties, converties en pour-cent par le code et non a la main."""
    r = {}
    for p in ('TRAIN', 'DEV', 'VALIDATION'):
        c, pl = S / f'CALIBRATION_{p}.json', S / f'PLAUSIBILITE_{p}.json'
        if c.exists():
            d = lire(c)
            r[f'{p}_a_la_borne_pct'] = {j: {k: round(100 * v, 2) for k, v in w.items()}
                                        for j, w in d['part_a_la_borne'].items()}
        if pl.exists():
            r[f'{p}_sensibilite_dans_bornes_pct'] = round(100 * lire(pl)['part_sensibilite_dans_0p5_6'], 2)
    return r


def origines():
    """Origines de 3C contre celles de 3B, par partition."""
    r = {}
    for p in ('TRAIN', 'DEV', 'VALIDATION'):
        f3, f2 = D / p / 'y.npy', B3 / 'donnees_privees' / p / 'y.npy'
        if not (f3.exists() and f2.exists()):
            continue
        a = len(np.load(f3, mmap_mode='r'))
        b = len(np.load(f2, mmap_mode='r'))
        r[p] = dict(origines_3C=int(a), origines_3B=int(b),
                    reduction_pct=round(100 * (1 - a / b), 2))
    return r


if __name__ == '__main__':
    r = dict(date=maintenant(),
             origines=origines(),
             pourcentages=pourcentages(),
             note='diagnostic post-verrou ; aucun critere, aucun choix de modele n en depend',
             plancher_bruit={p: placebo(p) for p in ('DEV', 'VALIDATION')
                             if (D / p / 'metriques_patients_3C.npz').exists()},
             courbes_3C=courbes(M, BRAS, '3C (origines reduites)'),
             courbes_3B=courbes(B3 / 'modeles', ('D', 'S', 'P0', 'P'), '3B (origines completes)'),
             normes_3C_contre_3B=normes())
    (S / 'DIAGNOSTIC_3C.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in r.items() if k != 'plancher_bruit'}, ensure_ascii=False, indent=1)[:1200])
    for p, v in r['plancher_bruit'].items():
        print(p, {b: (w['etendue_point'], w['ecart_max_pct'],
                      sum(x['exclut_zero'] for x in w['couples'])) for b, w in v.items()})
