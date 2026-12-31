"""Gel des empreintes AVANT l'ouverture unique de VALIDATION. python v_verrou6c.py

Fige, sans exception :
  * les 36 reseaux (meilleur.pt), compares a l'empreinte inscrite dans leur fini.json ;
  * tous les fichiers de resultats sur DEV : racine de 6C, sorties\\, donnees_privees\\DEV\\ ;
  * tout le code de 6C, chaque script etant range dans l'une de trois classes :
      - verrouille  : son empreinte figure dans PROTOCOLE_6C, ecrit avant le premier entrainement ;
      - consigne    : ecrit apres le verrou mais avant l'entrainement, recense dans CODE_HORS_VERROU_6C ;
      - posterieur  : ecrit apres l'entrainement et l'evaluation sur DEV. Ces scripts n'analysent que des
                      poids deja figes : ils ne peuvent pas avoir influence l'entrainement. Le placebo a
                      ete calcule avant tout contraste, ce que l'ordre des fichiers atteste.
  * les quatre jeux scelles, redits ici : aucun chemin de 6C n'y mene.

verrou() refuse une seconde ecriture : l'ouverture est donc unique. Tant que verrous\\VERROU_6C.json
n'existe pas, garde_validation_6c refuse toute lecture des tableaux de VALIDATION.
"""
from commun6c import *
from stat6c import verifier_identite


def empreintes_reseaux():
    m = {}
    for bras in BRAS:
        for rd in sorted((M / bras / f'{NT}_{W}').glob('*/fini.json')):
            f = lire(rd)
            assert sha(rd.parent / 'meilleur.pt') == f['sha_meilleur'], f'empreinte changee : {rd}'
            m[f'{bras}|{NT}|{W}|{f["seed"]}'] = f['sha_meilleur']
    return m


def classer_code(p):
    """Chaque script de code\\ dans sa classe, avec son empreinte du moment."""
    hv = verifier('CODE_HORS_VERROU_6C')
    noms_hv = {d['fichier'] for d in hv['scripts']}
    out = {}
    for f in sorted((O / 'code').glob('*.py')):
        h = sha(f)
        if p['code_sha256'].get(f.name) == h:
            cl = 'verrouille'
        elif f.name in p['code_sha256']:
            cl = 'MODIFIE APRES VERROU'
        elif f.name in noms_hv:
            cl = 'consigne'
        else:
            cl = 'posterieur'
        out[f.name] = dict(sha256=h, classe=cl)
    return out


def resultats_dev():
    """Tout fichier de resultat portant sur DEV, sans exception."""
    r = {}
    for f in sorted((O).glob('*.csv')) + sorted((O).glob('*.json')):
        r[f.name] = sha(f)
    for f in sorted((S).glob('*')):
        if f.is_file():
            r[f'sorties/{f.name}'] = sha(f)
    d = P / 'DEV'
    if d.exists():
        for f in sorted(d.glob('*')):
            if f.is_file():
                r[f'donnees_privees/DEV/{f.name}'] = sha(f)
    for f in sorted(V.glob('*')):
        if f.is_file():
            r[f'verrous/{f.name}'] = sha(f)
    return r


if __name__ == '__main__':
    p = verifier('PROTOCOLE_6C'); verifier_identite()
    rx = empreintes_reseaux()
    assert len(rx) == 3 * 12, f'{len(rx)} reseaux au lieu de 36'
    code = classer_code(p)
    mod = [n for n, d in code.items() if d['classe'] == 'MODIFIE APRES VERROU']
    assert not mod, f'code verrouille modifie hors consignation : {mod}'
    res = resultats_dev()
    for att in ('PLACEBO_APPARIE_6C.csv', 'CONTRASTES_6C.csv', 'RESULTATS_6C.csv',
                'PROFIL_HORIZON_6C.csv', 'sorties/PLANCHER_6C.json', 'sorties/JUGEMENT_DEV_6C.json',
                'sorties/DEV_COMPLET_6C.csv'):
        assert att in res, f'resultat DEV manquant au gel : {att}'
    par = {c: sum(1 for d in code.values() if d['classe'] == c)
           for c in ('verrouille', 'consigne', 'posterieur')}
    h = verrou('VERROU_6C', dict(
        date=maintenant(), etape='6C', regle='ouverture unique de VALIDATION',
        reentrainement='aucun, comme a l etape 5 : les poids ne dependent que de TRAIN et l epoque est '
                       'choisie sur DEV ; voir OUVERTURE_VALIDATION_5.json, champ "reentrainement"',
        protocole_sha256=sha(V / 'PROTOCOLE_6C.json'),
        reseaux=dict(nombre=len(rx), sha256=rx),
        resultats_sur_DEV=dict(nombre=len(res), sha256=res),
        code=dict(par_classe=par, fichiers=code,
                  note='les scripts "posterieur" n analysent que des poids deja figes ; le placebo a ete '
                       'calcule et ecrit avant tout contraste entre bras'),
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'],
        rappel='VALIDATION a deja ete ouverte en 3B, en 3C et a l etape 5, et mesuree sans verdict en 6B. '
               'Ce n est pas un test independant. Une confirmation propre exigera test.parquet, scelle.'))
    print(f'VERROU_6C pose : {h}')
    print(f'  reseaux figes      : {len(rx)}')
    print(f'  resultats DEV figes: {len(res)}')
    print(f'  code               : {par}')
    print('VALIDATION est desormais ouverte, une seule fois.')
