"""Verdict de l'etape 6B. python e_verdict6b.py

Applique la regle de choix du poids principal, puis les cinq conditions preenregistrees, sur TRAIN.
Assemble PLAUSIBILITE_SG_FIXE_6B.csv : une ligne par grandeur, en colonnes le prior de 3C, le prior
contraint a SG libre de la phase 1, et le prior contraint a SG fixe de cette etape, pour chacun des
trois poids. Toutes les colonnes viennent du meme chemin de mesure.

Ecrit PLAUSIBILITE_SG_FIXE_6B.csv et JUGEMENT_6B.json.
"""
from commun6b import *

# Les colonnes du tableau comparatif : etiquette de mesure -> intitule.
COLONNES = [('sans_contrainte', '3C, sans contrainte'),
            ('sg_libre_r1', 'contraint, SG libre, r=1'),
            ('sg_libre_r10', 'contraint, SG libre, r=10'),
            ('sg_libre_r100', 'contraint, SG libre, r=100'),
            ('sg_fixe_r1', 'contraint, SG fixe, r=1'),
            ('sg_fixe_r10', 'contraint, SG fixe, r=10'),
            ('sg_fixe_r100', 'contraint, SG fixe, r=100')]


def bloc(etiq, part=REF):
    f = S / f'MESURES_{etiq}.json'
    return lire(f)['par_partition'][part] if f.exists() else None


def grandeurs(b):
    """Les grandeurs du mandat, lues dans un bloc de mesure."""
    if b is None:
        return {}
    d = b['distributions']
    g = {
        'Part de sensibilite dans [0,5 ; 6] mmol/L/U': b['part_sensibilite_dans_0p5_6'],
        'Sensibilite a 1 U : mediane': d['sensibilite_1U']['mediane'],
        'Sensibilite a 1 U : minimum': d['sensibilite_1U']['min'],
        'Sensibilite a 1 U : maximum': d['sensibilite_1U']['max'],
        'Part respectant l ordre, tolerance 1e-3': b['part_ordre_respecte_tol'],
        'Defaut d ordre : mediane': d['defaut_ordre']['mediane'],
        'Defaut d ordre : maximum': d['defaut_ordre']['max'],
        'Reponse a 50 g, 60 min': d['glucides_50g_a_60min']['mediane'],
        'Reponse a 50 g, 90 min': d['glucides_50g_a_90min']['mediane'],
        'Reponse a 50 g, 120 min': d['glucides_50g_a_120min']['mediane'],
        'Reponse a 1 U, 60 min': d['insuline_1U_a_60min']['mediane'],
        'Reponse a 1 U, 90 min': d['insuline_1U_a_90min']['mediane'],
        'Reponse a 1 U, 120 min': d['insuline_1U_a_120min']['mediane'],
        'Part des evenements : mediane': d['part_evenements']['mediane'],
        'Gref : mediane': b['Gref']['mediane'],
        'Gref : q1': d['Gref']['q1'],
        'Gref : q3': d['Gref']['q3'],
        'Gref : part dans [4 ; 16]': b['Gref']['part_dans_4_16'],
        'Gref : part au-dessus de 16': b['Gref']['part_au_dessus_16'],
    }
    for n in NOMS:
        g[f'{n} a une borne'] = b['part_a_la_borne'][n]
    return g


def evalue(b, c):
    """Les cinq conditions sur un bloc de mesure. Rend un dict par condition."""
    d = b['distributions']
    r = {}
    v = b['part_ordre_respecte_tol']
    r['1'] = dict(valeur=v, seuil=c['1']['seuil'], remplie=bool(v >= c['1']['seuil']),
                  manque=round(max(0., c['1']['seuil'] - v), 6))
    v = b['part_sensibilite_dans_0p5_6']
    r['2'] = dict(valeur=v, seuil=c['2']['seuil'], remplie=bool(v >= c['2']['seuil']),
                  manque=round(max(0., c['2']['seuil'] - v), 6))
    kk = {n: b['part_a_la_borne'][n] for n in ('kappa_I', 'kappa_M')}
    r['3'] = dict(valeurs=kk, seuil=c['3']['seuil'],
                  remplie=bool(all(x < c['3']['seuil'] for x in kk.values())),
                  depassement={n: round(max(0., x - c['3']['seuil']), 6) for n, x in kk.items()})
    v = b['part_a_la_borne']['Gref']
    r['4'] = dict(valeur=v, seuil=c['4']['seuil'], remplie=bool(v < c['4']['seuil']),
                  depassement=round(max(0., v - c['4']['seuil']), 6))
    med = b['Gref']['mediane']; pl = b['Gref']['part_dans_4_16']
    lo, up = c['4bis']['seuil_mediane']; sp = c['4bis']['seuil_part']
    r['4bis'] = dict(mediane=med, mediane_dans=[lo, up], mediane_ok=bool(lo <= med <= up),
                     part_dans_4_16=pl, seuil_part=sp, part_ok=bool(pl >= sp),
                     remplie=bool(lo <= med <= up and pl >= sp),
                     ecart_mediane=round(0. if lo <= med <= up else (lo - med if med < lo else med - up), 6),
                     manque_part=round(max(0., sp - pl), 6))
    v = d['glucides_50g_a_120min']['mediane']; a, bb = c['5']['seuil']
    r['5'] = dict(valeur=v, dans=[a, bb], remplie=bool(a <= v <= bb),
                  ecart=round(0. if a <= v <= bb else (a - v if v < a else v - bb), 6))
    return r


if __name__ == '__main__':
    p = verifier_6b('PROTOCOLE_6B')
    c = p['conditions']
    rg = p['regle_du_poids']

    # 1. Regle de choix du poids principal : le plus faible rapport qui satisfait la condition 1.
    examen = []
    principal = None
    for r in rg['ordre_d_examen']:
        tag = f'sg_fixe_r{r:g}'
        b = bloc(tag)
        if b is None:
            examen.append(dict(rapport=r, mesure='absente')); continue
        v = b['part_ordre_respecte_tol']
        ok = bool(v >= c['1']['seuil'])
        examen.append(dict(rapport=r, part_ordre_respecte_tol=v, condition_1=ok))
        if ok and principal is None:
            principal = r
    assert all(x.get('mesure') != 'absente' for x in examen), \
        'un poids n est pas mesure : la regle exige les trois avant de designer le principal'

    j = dict(date=maintenant(), etape='6B', partition_de_reference=REF,
             SG_fixe=SG_FIXE, parametres_estimes=[NOMS[q] for q in ESTIMES],
             regle_du_poids=rg['enonce'], examen_condition_1=examen,
             poids_principal=principal)

    if principal is None:
        j.update(verdict='NO-GO', condition_en_echec='1',
                 motif='aucun des trois rapports ne satisfait la condition 1 ; la regle de choix du '
                       'poids ne designe donc aucun poids principal',
                 meilleur=max((x.get('part_ordre_respecte_tol', 0.) for x in examen)),
                 consequence='livrer la phase, s arreter ; aucun reseau entraine')
    else:
        b = bloc(f'sg_fixe_r{principal:g}')
        cond = evalue(b, c)
        go = all(v['remplie'] for v in cond.values())
        echecs = [k for k, v in cond.items() if not v['remplie']]
        j.update(conditions=cond, verdict='GO' if go else 'NO-GO',
                 conditions_en_echec=echecs,
                 autres_partitions={q: evalue(bloc(f'sg_fixe_r{principal:g}', q), c)
                                    for q in PARTS if q != REF and bloc(f'sg_fixe_r{principal:g}', q)},
                 consequence=('un prior ordonne, plausible et sans deplacement est atteignable par '
                              'recalibrage ; la phase 2 est A DECIDER, pas a lancer'
                              if go else
                              'l implausibilite s est deplacee une seconde fois ; livrer, s arreter'))
    j['seuils_preenregistres'] = c
    j['verdict_phase_1_non_revise'] = 'NO-GO'
    ecrire(O / 'JUGEMENT_6B.json', j)

    # 2. Tableau comparatif.
    blocs = {e: grandeurs(bloc(e)) for e, _ in COLONNES}
    noms = list(next(g for g in blocs.values() if g).keys())
    L = []
    for n in noms:
        row = dict(grandeur=n)
        for e, intitule in COLONNES:
            row[intitule] = blocs[e].get(n) if blocs[e] else None
        L.append(row)
    T = pd.DataFrame(L)
    T.to_csv(O / 'PLAUSIBILITE_SG_FIXE_6B.csv', index=False, encoding='utf-8-sig')
    print(T.to_string(index=False))
    print()
    print(json.dumps({k: v for k, v in j.items() if k != 'seuils_preenregistres'},
                     ensure_ascii=False, indent=1))
