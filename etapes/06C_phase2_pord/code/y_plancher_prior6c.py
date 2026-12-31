"""Le prior bute-t-il sur son plancher de 0,1 mmol/L, et Pord plus souvent que Pcal ?
python y_plancher_prior6c.py [TRAIN] [DEV] [VALIDATION]

Au controle d'avant campagne, le minimum du prior de Pord valait exactement 0,1000000015 mmol/L sur
TRAIN : la marque d'un plancher, du meme genre que le 1e-20 documente en 4B. Un prior plus reactif a
l'insuline pourrait y buter plus souvent, et un prior plaque contre son plancher ne porte plus
d'information. Ce script compte, pour chaque source de prior et chaque partition : le nombre de valeurs
au plancher, le nombre d'origines qui en comptent au moins une, et les quantiles du prior.

Le prior est recalcule ici par `physique` (modeles6c), par blocs, sans passer par le jeu GPU.

Sortie : sorties\\PLANCHER_PRIOR_6C.json
"""
from commun6c import *
from modeles6c import physique, charge
from stat6c import verifier_identite
import sys

PLANCHER = .1
BLOC = 100000


def compter(part, src):
    th_all = np.load(theta(src, part))
    pat = charge(part, 'pat').astype(int)
    z, u, gp0 = charge(part, 'z'), charge(part, 'u'), charge(part, 'gp0')
    th = th_all[pat]
    n = len(pat); au_plancher = 0; lignes = 0; mini = np.inf
    qs = []
    for a in range(0, n, BLOC):
        j = slice(a, a + BLOC)
        _, b = physique(z[j], u[j], gp0[j], th[j])
        m = b <= PLANCHER * (1 + 1e-7)
        au_plancher += int(m.sum()); lignes += int(m.any(1).sum())
        mini = min(mini, float(b.min()))
        qs.append(np.percentile(b, [0, 1, 25, 50, 75, 99, 100]))
    q = np.mean(qs, 0)
    return dict(origines=n, valeurs=n * 25, valeurs_au_plancher=au_plancher,
                part_valeurs_pct=round(100 * au_plancher / (n * 25), 6),
                origines_concernees=lignes, part_origines_pct=round(100 * lignes / n, 6),
                minimum=round(mini, 10),
                quantiles=dict(zip(('min', 'q01', 'q25', 'mediane', 'q75', 'q99', 'max'),
                                   [round(float(v), 5) for v in q])))


if __name__ == '__main__':
    verifier('PROTOCOLE_6C'); verifier_identite()
    parts = sys.argv[1:] or ['TRAIN', 'DEV']
    out = dict(quand=maintenant(), plancher=PLANCHER,
               note='la part est calculee sur les 25 valeurs de prior de chaque origine ; les quantiles '
                    'sont la moyenne des quantiles par bloc de 100 000 origines',
               mesures={})
    for part in parts:
        for src in ('Pcal', 'Pord'):
            r = compter(part, src)
            out['mesures'][f'{part}|{src}'] = r
            print(f'{part:11s} {src:5s} : {r["valeurs_au_plancher"]:>9d} valeurs au plancher sur '
                  f'{r["valeurs"]:>10d} ({r["part_valeurs_pct"]:.6f} %), '
                  f'{r["origines_concernees"]} origines ({r["part_origines_pct"]:.6f} %), '
                  f'min {r["minimum"]:.10f}', flush=True)
    for part in parts:
        a = out['mesures'][f'{part}|Pcal']['part_valeurs_pct']
        b = out['mesures'][f'{part}|Pord']['part_valeurs_pct']
        out[f'comparaison_{part}'] = dict(Pcal_pct=a, Pord_pct=b,
                                          Pord_bute_plus=bool(b > a),
                                          rapport=(round(b / a, 4) if a > 0 else None))
    ecrire(S / 'PLANCHER_PRIOR_6C.json', out)
