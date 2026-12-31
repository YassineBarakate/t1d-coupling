"""Livrables derives : PLAUSIBILITE_PRIOR.csv, DUREES_REELLES_3C.json, COUVERTURE_3C.json.
Usage : python -B livrables3c.py [partitions...]   (defaut : celles qui existent)"""
from commun import *
import sys, re

COLS = ['partition', 'indice', 'kappa_I', 'kappa_M', 'Gref', 'SG', 'basal_median_U_par_min',
        'sensibilite_1U', 'repas_10g', 'evenements_60g_6U', 'derive_120min', 'part_evenements',
        'sensibilite_1U_brut', 'repas_10g_brut']


def plausibilite(parts):
    """Une ligne par patient, indice anonyme par partition, plus la ligne de population de 3B."""
    L = []
    for p in parts:
        f = S / f'PLAUSIBILITE_{p}.csv'
        if f.exists():
            L.append(pd.read_csv(f, encoding='utf-8-sig'))
    T = pd.concat(L, ignore_index=True)
    pop = T[T.partition == 'population_3B'].drop_duplicates(subset=['kappa_I', 'kappa_M', 'Gref', 'SG'])
    T = pd.concat([T[T.partition != 'population_3B'], pop.head(1)], ignore_index=True)
    c = pd.read_csv(S / 'CALIBRATION_TRAIN.csv', encoding='utf-8-sig')
    rep = {}
    for p in parts:
        f = S / f'CALIBRATION_{p}.csv'
        if f.exists():
            q = pd.read_csv(f, encoding='utf-8-sig')
            q = q[q.jeu == 'PCAL']
            rep.update({(p, int(i)): bool(r) for i, r in zip(q.indice, q.repli)})
    T['repli_population'] = [rep.get((a, int(b)), False) for a, b in zip(T.partition, T.indice)]
    T[COLS + ['repli_population']].round(6).to_csv(O / 'PLAUSIBILITE_PRIOR.csv', index=False,
                                                   encoding='utf-8-sig')
    return dict(lignes=int(len(T)), partitions=sorted(T.partition.unique()))


def durees():
    t = (S / 'pilote3c.log').read_text(encoding='utf-8', errors='ignore')
    fin = {f'{b}/{g}': float(s) for b, g, s in re.findall(r'FINI (\S+) (\d+) \S+ epoque \d+ (\d+)', t)}
    d = lire(S / 'DUREE_3C.json')
    cal = {p: lire(S / f'CALIBRATION_{p}.json')['secondes'] for p in ('TRAIN', 'DEV', 'VALIDATION')
           if (S / f'CALIBRATION_{p}.json').exists()}
    r = dict(date=maintenant(), reseaux_s=fin, gpu_total_s=sum(fin.values()),
             gpu_total_h=sum(fin.values()) / 3600, gpu_estime_h=d['total_h'],
             VRAM_Mio=d['VRAM_Mio'], calibration_s=cal, calibration_total_s=sum(cal.values()),
             calibration_20_patients_s=lire(S / 'CALIBRATION_TRAIN.json')['secondes_20_patients'])
    (S / 'DUREES_REELLES_3C.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
    return {k: v for k, v in r.items() if k != 'reseaux_s'}


def couverture(part):
    y = np.load(D / part / 'y.npy', mmap_mode='r')
    z = np.load(D / part / 'metriques_patients_3C.npz')
    k = z['D2|149|MARD'].shape[0]
    r = dict(date=maintenant(), partition=part, origines=int(len(y)), patients=int(k),
             part_hypo_pct=[round(float((np.asarray(y[:, j]) < 3.9).mean() * 100), 2) for j in range(7)],
             part_hyper_pct=[round(float((np.asarray(y[:, j]) > 10).mean() * 100), 2) for j in range(7)],
             patients_avec_hypo=[int(k - x) for x in np.isnan(z['D2|149|MARD_hypo']).sum(0)],
             patients_avec_hyper=[int(k - x) for x in np.isnan(z['D2|149|MARD_hyper']).sum(0)])
    f = S / 'COUVERTURE_3C.json'
    a = lire(f) if f.exists() else {}
    a[part] = r
    f.write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding='utf-8')
    return r


if __name__ == '__main__':
    parts = sys.argv[1:] or [p for p in ('TRAIN', 'DEV', 'VALIDATION')
                             if (S / f'PLAUSIBILITE_{p}.csv').exists()]
    out = dict(plausibilite=plausibilite(parts), durees=durees())
    for p in parts:
        if (D / p / 'metriques_patients_3C.npz').exists():
            out[f'couverture_{p}'] = couverture(p)
    print(json.dumps(out, ensure_ascii=False, indent=1))
