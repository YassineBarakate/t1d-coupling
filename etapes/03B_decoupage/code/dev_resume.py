"""Resume des bras reseau sur DEV (epoques et reglage). N'ouvre pas VALIDATION.
Ecrit sorties\\dev\\RESULTATS_3B.csv, CONTRASTES_3B.csv, JUGEMENT_3B.json : ce sont des fichiers de
travail, pas les livrables de la racine. Le bras T n'est pas inclus (avec_T=False)."""
from evaluer import *

if __name__ == '__main__':
    d = S / 'dev'
    d.mkdir(exist_ok=True)
    verifier('PROTOCOLE_3B_LOCK')
    R, C, J = tout('DEV', M, d, False)
    q = R[(R.groupe == 'TOTAL') & (R.graine == 'moyenne') & (R.bras != 'T')]
    print(q.pivot_table(index='bras', columns='horizon', values='MARD').round(3).to_string())
    print('\ncontraste principal DEV :', json.dumps(J['principal'], ensure_ascii=False))
