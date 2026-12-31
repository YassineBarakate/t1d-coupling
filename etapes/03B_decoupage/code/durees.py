"""Durees reelles d'entrainement, depuis sorties\\pilote.log et modeles\\T\\fini.json.
Ecrit sorties\\DUREES_REELLES.json pour que le rapport cite une source et non un calcul de tete."""
from commun import *
import re

if __name__ == '__main__':
    t = (S / 'pilote.log').read_text(encoding='utf-8', errors='ignore')
    reg = {a: float(s) for a, s in re.findall(r'REGLAGE (\S+) \S+ epoque \d+ (\d+)', t)}
    fin = {f'{b}/{g}': float(s) for b, g, s in re.findall(r'FINI (\S+) (\d+) \S+ epoque \d+ (\d+)', t)}
    # le reglage retenu (0,003) EST le reseau final D/149 : il ne compte qu'une fois
    taux = str(verifier('TAUX_LOCK')['taux'])
    sup = sum(v for k, v in reg.items() if float(k) != float(taux))
    T = lire(M / 'T/fini.json')
    r = dict(date=maintenant(),
             reglage_s=reg, reglage_supplementaire_s=sup,
             reseaux_finaux_s=fin, reseaux_finaux_total_s=sum(fin.values()),
             gpu_total_s=sum(fin.values()) + sup, gpu_total_h=(sum(fin.values()) + sup) / 3600,
             gpu_estime_h=lire(S / 'DUREE_3B.json')['total_h'],
             bras_T_s={str(d['horizon']): d['secondes'] for d in T['detail']},
             bras_T_total_s=sum(d['secondes'] for d in T['detail']),
             bras_T_total_min=sum(d['secondes'] for d in T['detail']) / 60,
             bras_T_arbres={str(d['horizon']): d['iterations'] for d in T['detail']},
             bras_T_plafond_atteint=all(d['iterations'] == T['config']['max_iter'] for d in T['detail']))
    (S / 'DUREES_REELLES.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in r.items() if k not in ('reglage_s', 'reseaux_finaux_s', 'bras_T_s')},
                     ensure_ascii=False, indent=1))
