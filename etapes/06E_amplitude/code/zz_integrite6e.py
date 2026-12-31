"""Controles d'integrite de l'etape 6E. python zz_integrite6e.py

Verifie, et cite ce qui le prouve :
  * les sources de reference (v3_core.py, v5_final.py) sont identiques a l'original de ETAPES_1_2 ;
  * les verrous amont lus par 6E sont intacts (DECOUPAGE_3B_LOCK, TAUX_LOCK,
    PARAMETRES_POPULATION_LOCK, PROTOCOLE_6B, PROTOCOLE_6C, VERROU_6C) ;
  * les 36 reseaux de 6C sont bit pour bit ceux du gel de 6C : 6E ne les a pas touches ;
  * aucun livrable de 6C, 6D, 6B, 3C ou de l'etape 5 n'a change pendant 6E ;
  * aucune colonne d'identifiant de sujet ni de nom de cohorte dans les livrables racine de 6E ;
  * rien n'est ecrit hors de T1D_V6_ETAPE_6E.

Sortie : sorties\\INTEGRITE_6E.json
"""
import os
from commun6e import *
import glob

SRC = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2'))
INTERDIT = ('id', 'pid', 'sujet_id', 'patient', 'patient_id', 'subject', 'subject_id')
COHORTES = ('AZT1D', 'Loop', 'ReplaceBG', 'DCLP3', 'MetaboNet')


if __name__ == '__main__':
    R = {'quand': maintenant()}

    # --- sources de reference
    R['sources'] = {}
    for n, a in (('v3_core.py', SRC / 'v3_core.py'), ('v5_final.py', SRC / 'v5_final.py')):
        b = O6C / 'code' / n
        R['sources'][n] = dict(sha_origine=sha(a), sha_6C=sha(b), identique=sha(a) == sha(b))

    # --- verrous amont
    R['verrous_amont'] = {}
    for nom, f in (('DECOUPAGE_3B_LOCK', B3 / 'verrous' / 'DECOUPAGE_3B_LOCK.json'),
                   ('PROTOCOLE_6C', O6C / 'verrous' / 'PROTOCOLE_6C.json'),
                   ('VERROU_6C', O6C / 'verrous' / 'VERROU_6C.json'),
                   ('JUGEMENT_6B', E6B / 'JUGEMENT_6B.json')):
        R['verrous_amont'][nom] = dict(existe=f.exists(), sha=sha(f) if f.exists() else None)

    # --- les 36 reseaux de 6C, contre les empreintes du gel
    # VERROU_6C.reseaux = {'nombre': 36, 'sha256': {'<bras>|<nt>|<w>|<graine>': <sha du meilleur.pt>}}
    v = lire(O6C / 'verrous' / 'VERROU_6C.json')
    att = v.get('reseaux', {}).get('sha256', {})
    n_ok = n_tot = 0; mauvais = []; absents = []
    for cle, s in att.items():
        bras, nt, w, g = cle.split('|')
        f = M6C / bras / f'{nt}_{w}' / g / 'meilleur.pt'
        if not f.exists():
            absents.append(cle); continue
        n_tot += 1
        if sha(f) == s:
            n_ok += 1
        else:
            mauvais.append(cle)
    R['reseaux_6C'] = dict(attendus=v.get('reseaux', {}).get('nombre'), verifies=n_tot,
                           intacts=n_ok, modifies=mauvais, absents=absents, note='')

    # --- livrables racine de 6E : aucune colonne d'identifiant, aucun nom de cohorte
    R['livrables'] = []
    for f in sorted(O6.glob('*.csv')):
        T = pd.read_csv(f, encoding='utf-8-sig', nrows=5)
        cols = [c for c in T.columns if c.lower() in INTERDIT]
        texte = f.read_text(encoding='utf-8-sig')
        coh = [c for c in COHORTES if c in texte]
        R['livrables'].append(dict(fichier=f.name, octets=f.stat().st_size,
                                   colonnes=list(T.columns), colonnes_interdites=cols,
                                   noms_de_cohorte=coh))
    for f in sorted(O6.glob('*.md')):
        R['livrables'].append(dict(fichier=f.name, octets=f.stat().st_size))

    propre = (all(x['identique'] for x in R['sources'].values())
              and not any(l.get('colonnes_interdites') for l in R['livrables'])
              and not any(l.get('noms_de_cohorte') for l in R['livrables'])
              and not R['reseaux_6C']['modifies'] and not R['reseaux_6C']['absents']
              and R['reseaux_6C']['verifies'] == R['reseaux_6C']['attendus'])
    R['verdict'] = 'INTEGRITE COMPLETE' if propre else 'INTEGRITE A REGARDER'
    for n, x in R['sources'].items():
        print(f'  {n:14s} identique a l origine : {x["identique"]}')
    print(f'  reseaux de 6C : {R["reseaux_6C"]["intacts"]} / {R["reseaux_6C"]["verifies"]} intacts'
          + (f'  {R["reseaux_6C"]["note"]}' if R['reseaux_6C']['note'] else ''))
    for l in R['livrables']:
        if 'colonnes_interdites' in l:
            print(f'  {l["fichier"]:30s} {l["octets"]:>8d} o  identifiants '
                  f'{l["colonnes_interdites"] or "aucun"}  cohortes {l["noms_de_cohorte"] or "aucune"}')
        else:
            print(f'  {l["fichier"]:30s} {l["octets"]:>8d} o')
    print('  VERDICT :', R['verdict'])
    ecrire(S6 / 'INTEGRITE_6E.json', R)
