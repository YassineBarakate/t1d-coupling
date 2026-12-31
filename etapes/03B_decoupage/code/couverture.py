"""Couverture des cibles sur VALIDATION : part des cibles en hypo et hyper, patients sans cas.
Ecrit sorties\\COUVERTURE.json. Aucun identifiant, seulement des effectifs."""
from commun import *

if __name__ == '__main__':
    y = np.load(D / 'VALIDATION/y.npy', mmap_mode='r')
    z = np.load(D / 'VALIDATION/metriques_patients.npz')
    k = z['D|149|MARD'].shape[0]
    r = dict(date=maintenant(), origines=int(len(y)), patients=int(k),
             part_hypo_pct=[round(float((np.asarray(y[:, j]) < 3.9).mean() * 100), 2) for j in range(7)],
             part_hyper_pct=[round(float((np.asarray(y[:, j]) > 10).mean() * 100), 2) for j in range(7)],
             patients_sans_cas_hypo=[int(x) for x in np.isnan(z['D|149|MARD_hypo']).sum(0)],
             patients_sans_cas_hyper=[int(x) for x in np.isnan(z['D|149|MARD_hyper']).sum(0)])
    r['patients_avec_hypo'] = [k - x for x in r['patients_sans_cas_hypo']]
    r['patients_avec_hyper'] = [k - x for x in r['patients_sans_cas_hyper']]
    (S / 'COUVERTURE.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(r, ensure_ascii=False, indent=1))
