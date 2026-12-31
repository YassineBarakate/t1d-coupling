"""Tableaux Markdown du rapport 3C, produits depuis les CSV de sortie. Aucun chiffre recopie a la main.
Usage : python -B tableaux3c.py [dossier]"""
from commun import *

ORDRE = ['D2', 'Pcal0', 'Pcal', 'M', 'prior calibre seul', 'prior M seul',
         'prior de population seul', 'persistance']
NOM = {'D2': 'D2 (direct)', 'Pcal0': 'Pcal0 (prior calibré, λ=0)', 'Pcal': 'Pcal (prior calibré, λ=0,003)',
       'M': 'M (moyenne seule)', 'prior calibre seul': 'Prior calibré seul',
       'prior M seul': 'Prior M seul', 'prior de population seul': 'Prior de population seul',
       'persistance': 'Persistance'}


def fr(x, n=2):
    return ('{:.' + str(n) + 'f}').format(x).replace('.', ',')


def md(lignes, entete):
    return '\n'.join(['| ' + ' | '.join(entete) + ' |', '|' + '---|' * len(entete)] +
                     ['| ' + ' | '.join(l) + ' |' for l in lignes])


def charger(d=None):
    d = Path(d) if d else O
    return (pd.read_csv(d / 'RESULTATS_3C.csv', encoding='utf-8-sig'),
            pd.read_csv(d / 'CONTRASTES_3C.csv', encoding='utf-8-sig'))


def t_mard(R):
    q = R[(R.groupe == 'TOTAL') & (R.graine == 'moyenne')]
    p = q.pivot_table(index='bras', columns='horizon', values='MARD')
    cols = [str(h) for h in H] + ['60-90-120']
    return md([[NOM[b]] + [fr(p.loc[b, c]) for c in cols] for b in ORDRE if b in p.index],
              ['Bras'] + [f'{h} min' for h in H] + ['60-90-120'])


def t_autres(R):
    q = R[(R.groupe == 'TOTAL') & (R.graine == 'moyenne') & (R.horizon == '60-90-120')].set_index('bras')
    return md([[NOM[b], fr(q.loc[b, 'MAE']), fr(q.loc[b, 'RMSE']), fr(q.loc[b, 'biais']),
                fr(q.loc[b, 'MARD_hypo']), fr(q.loc[b, 'MARD_hyper'])] for b in ORDRE if b in q.index],
              ['Bras', 'MAE (mmol/L)', 'RMSE (mmol/L)', 'Biais (mmol/L)', 'MARD hypo <3,9',
               'MARD hyper >10'])


def t_contrastes(C, groupe='TOTAL'):
    q = C[(C.groupe == groupe) & (C.horizon == '60-90-120')]
    L = []
    for _, r in q.iterrows():
        h = '—' if pd.isna(r.get('p_Holm')) else fr(r['p_Holm'], 3)
        L.append([r['contraste'], r['role'], fr(r['gain_relatif_pct'], 2),
                  f"{fr(r['IC95_bas'], 2)} à {fr(r['IC95_haut'], 2)}", fr(r['p_bootstrap'], 3), h,
                  fr(r['patients_ameliores_pct'], 0) + ' %', r['lecture']])
    return md(L, ['Contraste', 'Rôle', 'Gain relatif (%)', 'IC 95 %', 'p', 'p Holm',
                  'Patients améliorés', 'Lecture'])


def t_principal_par_groupe(C):
    q = C[(C.role == 'principal') & (C.horizon == '60-90-120')]
    return md([[r['groupe'], str(int(r['patients'])), fr(r['MARD_a']), fr(r['MARD_b']),
                fr(r['gain_relatif_pct'], 2), f"{fr(r['IC95_bas'], 2)} à {fr(r['IC95_haut'], 2)}",
                r['lecture']] for _, r in q.iterrows()],
              ['Groupe', 'Patients', 'MARD Pcal', 'MARD D2', 'Gain relatif (%)', 'IC 95 %', 'Lecture'])


def t_groupes(R, type_groupe, bras=('D2', 'Pcal', 'M', 'prior calibre seul', 'persistance')):
    q = R[(R.type_groupe == type_groupe) & (R.graine == 'moyenne') & (R.horizon == '60-90-120')]
    g = [x for x in q.groupe.unique() if x != 'TOTAL']
    p = q.pivot_table(index='groupe', columns='bras', values='MARD')
    e = q.drop_duplicates('groupe').set_index('groupe')
    bs = [b for b in bras if b in p.columns]
    return md([[x, str(int(e.loc[x, 'patients'])), f"{int(e.loc[x, 'origines']):,}".replace(',', ' ')] +
               [fr(p.loc[x, b]) for b in bs] for x in g],
              ['Groupe', 'Patients', 'Origines'] + [NOM[b] for b in bs])


def t_graines(R):
    q = R[(R.groupe == 'TOTAL') & (R.horizon == '60-90-120') & (R.graine != 'moyenne')]
    q = q[q.bras.isin(('D2', 'Pcal', 'Pcal0', 'M'))]
    p = q.pivot_table(index='bras', columns='graine', values='MARD')
    cols = [c for c in p.columns]
    return md([[NOM[b]] + [fr(p.loc[b, c], 3) for c in cols] + [fr(p.loc[b].max() - p.loc[b].min(), 3)]
               for b in ('D2', 'Pcal0', 'Pcal', 'M') if b in p.index],
              ['Bras'] + [f'Graine {c}' for c in cols] + ['Étendue'])


def t_seuils(R):
    q = R[(R.groupe == 'TOTAL') & (R.graine == 'moyenne')].set_index(['bras', 'horizon'])
    L = []
    for b in ORDRE:
        if (b, '30') not in q.index:
            continue
        a = q.loc[(b, '30'), 'MARD']; c = q.loc[(b, '60-90-120'), 'MARD']
        L.append([NOM[b], fr(a), 'atteint' if a <= 7 else 'non atteint', fr(c),
                  'atteint' if c <= 12 else 'non atteint'])
    return md(L, ['Bras', 'MARD 30 min', 'Seuil 7 %', 'MARD 60-90-120', 'Seuil 12 %'])


def t_plausibilite(part):
    """Distribution des trois controles, et comparaison a la population de 3B."""
    j = lire(S / f'PLAUSIBILITE_{part}.json')
    d = j['distributions']; p = j['population_3B']
    lignes = [['Sensibilité à 1 U (mmol/L)', 'sensibilite_1U', 'sensibilite_1U'],
              ['Repas de 10 g (mmol/L)', 'repas_10g', 'repas_10g'],
              ['60 g + 6 U sur 120 min (mmol/L)', 'evenements_60g_6U', 'evenements_60g_6U'],
              ['Dérive vers Gref sur 120 min (mmol/L)', 'derive_120min', 'derive_120min'],
              ['Part des événements', 'part_evenements', 'part_evenements']]
    return md([[a, fr(d[c]['min'], 3), fr(d[c]['q1'], 3), fr(d[c]['mediane'], 3), fr(d[c]['q3'], 3),
                fr(d[c]['max'], 3), fr(p[e], 3)] for a, c, e in lignes],
              ['Quantité', 'Min', 'Q1', 'Médiane', 'Q3', 'Max', 'Population 3B'])


if __name__ == '__main__':
    import sys
    R, C = charger(sys.argv[1] if len(sys.argv) > 1 else None)
    print('## Contrôle de plausibilité du prior calibré (TRAIN)\n'); print(t_plausibilite('TRAIN'))
    print('\n## MARD par bras et horizon\n'); print(t_mard(R))
    print('\n## Autres métriques à 60-90-120 min\n'); print(t_autres(R))
    print('\n## Contrastes à 60-90-120 min\n'); print(t_contrastes(C))
    print('\n## Contraste principal Pcal contre D2, par groupe\n'); print(t_principal_par_groupe(C))
    print('\n## MARD à 60-90-120 min par étude\n'); print(t_groupes(R, 'etude'))
    print('\n## MARD à 60-90-120 min par âge\n'); print(t_groupes(R, 'age'))
    print('\n## MARD à 60-90-120 min par quartile de part des événements\n')
    print(t_groupes(R, 'part evenements'))
    print('\n## Dispersion entre graines\n'); print(t_graines(R))
    print('\n## Seuils exploratoires\n'); print(t_seuils(R))
