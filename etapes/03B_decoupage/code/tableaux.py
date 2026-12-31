"""Tableaux Markdown du rapport 3B, produits directement depuis les CSV de sortie.
Aucun chiffre n'est recopie a la main. Usage : python -B tableaux.py > ..\\sorties\\TABLEAUX.md
"""
from commun import *

ORDRE = ['T', 'D', 'S', 'P0', 'P', 'prior seul', 'persistance']
NOM = {'T': 'T (tabulaire)', 'D': 'D (direct)', 'S': 'S (capteur)', 'P0': 'P0 (prior, λ=0)',
       'P': 'P (prior, λ=0,003)', 'prior seul': 'Prior seul (sans réseau)', 'persistance': 'Persistance'}


def fr(x, n=2):
    return ('{:.' + str(n) + 'f}').format(x).replace('.', ',')


def md(lignes, entete):
    return '\n'.join(['| ' + ' | '.join(entete) + ' |', '|' + '---|' * len(entete)] +
                     ['| ' + ' | '.join(l) + ' |' for l in lignes])


def charger(d=None):
    d = Path(d) if d else O
    R = pd.read_csv(d / 'RESULTATS_3B.csv', encoding='utf-8-sig')
    C = pd.read_csv(d / 'CONTRASTES_3B.csv', encoding='utf-8-sig')
    return R, C


def t_mard(R):
    """MARD par bras et par horizon, VALIDATION entiere."""
    q = R[(R.groupe == 'TOTAL') & (R.graine == 'moyenne')]
    p = q.pivot_table(index='bras', columns='horizon', values='MARD')
    cols = [str(h) for h in H] + ['60-90-120']
    return md([[NOM[b]] + [fr(p.loc[b, c]) for c in cols] for b in ORDRE if b in p.index],
              ['Bras'] + [f'{h} min' for h in H] + ['60-90-120'])


def t_autres(R):
    """MAE, RMSE, biais, hypo et hyper a 60-90-120."""
    q = R[(R.groupe == 'TOTAL') & (R.graine == 'moyenne') & (R.horizon == '60-90-120')].set_index('bras')
    return md([[NOM[b], fr(q.loc[b, 'MAE']), fr(q.loc[b, 'RMSE']), fr(q.loc[b, 'biais']),
                fr(q.loc[b, 'MARD_hypo']), fr(q.loc[b, 'MARD_hyper'])] for b in ORDRE if b in q.index],
              ['Bras', 'MAE (mmol/L)', 'RMSE (mmol/L)', 'Biais (mmol/L)', 'MARD hypo <3,9', 'MARD hyper >10'])


def t_contrastes(C, groupe='TOTAL'):
    """Contrastes a 60-90-120 pour un groupe."""
    q = C[(C.groupe == groupe) & (C.horizon == '60-90-120')]
    L = []
    for _, r in q.iterrows():
        h = '—' if pd.isna(r.get('p_Holm')) else fr(r['p_Holm'], 3)
        L.append([r['contraste'], r['role'], fr(r['gain_relatif_pct'], 2),
                  f"{fr(r['IC95_bas'], 2)} à {fr(r['IC95_haut'], 2)}", fr(r['p_bootstrap'], 3), h,
                  fr(r['patients_ameliores_pct'], 0) + ' %', r['lecture']])
    return md(L, ['Contraste', 'Rôle', 'Gain relatif (%)', 'IC 95 %', 'p', 'p Holm', 'Patients améliorés', 'Lecture'])


def t_principal_par_groupe(C):
    """Contraste principal par etude et par age."""
    q = C[(C.role == 'principal') & (C.horizon == '60-90-120')]
    return md([[r['groupe'], str(int(r['patients'])), fr(r['MARD_a']), fr(r['MARD_b']),
                fr(r['gain_relatif_pct'], 2), f"{fr(r['IC95_bas'], 2)} à {fr(r['IC95_haut'], 2)}", r['lecture']]
               for _, r in q.iterrows()],
              ['Groupe', 'Patients', 'MARD P', 'MARD D', 'Gain relatif (%)', 'IC 95 %', 'Lecture'])


def t_groupes(R, type_groupe):
    """MARD a 60-90-120 par bras, pour chaque groupe d'un type."""
    q = R[(R.type_groupe == type_groupe) & (R.graine == 'moyenne') & (R.horizon == '60-90-120')]
    g = [x for x in q.groupe.unique() if x != 'TOTAL']
    p = q.pivot_table(index='groupe', columns='bras', values='MARD')
    e = q.drop_duplicates('groupe').set_index('groupe')
    bras = [b for b in ORDRE if b in p.columns]
    return md([[x, str(int(e.loc[x, 'patients'])), f"{int(e.loc[x, 'origines']):,}".replace(',', ' ')] +
               [fr(p.loc[x, b]) for b in bras] for x in g],
              ['Groupe', 'Patients', 'Origines'] + [NOM[b] for b in bras])


def t_graines(R):
    """Dispersion entre graines a 60-90-120."""
    q = R[(R.groupe == 'TOTAL') & (R.horizon == '60-90-120') & (R.graine != 'moyenne')]
    q = q[q.bras.isin(('D', 'S', 'P0', 'P'))]
    p = q.pivot_table(index='bras', columns='graine', values='MARD')
    return md([[NOM[b]] + [fr(p.loc[b, str(s)] if str(s) in p.columns else p.loc[b, s], 3) for s in SEEDS] +
               [fr(p.loc[b].max() - p.loc[b].min(), 3)] for b in ('D', 'S', 'P0', 'P')],
              ['Bras'] + [f'Graine {s}' for s in SEEDS] + ['Étendue'])


def t_seuils(R):
    """Seuils exploratoires 7 % (30 min) et 12 % (60-120 min) : rapportes, jamais optimises."""
    q = R[(R.groupe == 'TOTAL') & (R.graine == 'moyenne')].set_index(['bras', 'horizon'])
    L = []
    for b in ORDRE:
        if (b, '30') not in q.index:
            continue
        a = q.loc[(b, '30'), 'MARD']
        c = q.loc[(b, '60-90-120'), 'MARD']
        L.append([NOM[b], fr(a), 'atteint' if a <= 7 else 'non atteint', fr(c),
                  'atteint' if c <= 12 else 'non atteint'])
    return md(L, ['Bras', 'MARD 30 min', 'Seuil 7 %', 'MARD 60-90-120', 'Seuil 12 %'])


if __name__ == '__main__':
    import sys
    R, C = charger(sys.argv[1] if len(sys.argv) > 1 else None)
    print('## MARD par bras et horizon (VALIDATION, moyenne des graines)\n')
    print(t_mard(R))
    print('\n## Autres métriques à 60-90-120 min\n')
    print(t_autres(R))
    print('\n## Contrastes à 60-90-120 min, VALIDATION entière\n')
    print(t_contrastes(C))
    print('\n## Contraste principal P contre D, par groupe\n')
    print(t_principal_par_groupe(C))
    print('\n## MARD à 60-90-120 min par étude\n')
    print(t_groupes(R, 'etude'))
    print('\n## MARD à 60-90-120 min par capteur\n')
    print(t_groupes(R, 'capteur'))
    print('\n## MARD à 60-90-120 min par âge\n')
    print(t_groupes(R, 'age'))
    print('\n## MARD à 60-90-120 min par étude et capteur\n')
    print(t_groupes(R, 'etude x capteur'))
    print('\n## Dispersion entre graines\n')
    print(t_graines(R))
    print('\n## Seuils exploratoires\n')
    print(t_seuils(R))
