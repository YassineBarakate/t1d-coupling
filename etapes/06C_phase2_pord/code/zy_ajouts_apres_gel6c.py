"""Consigne les fichiers completes APRES le gel, et prouve que les lignes de DEV n'ont pas bouge.

python zy_ajouts_apres_gel6c.py

VERROU_6C fige les resultats sur DEV avant l'ouverture de VALIDATION. Les livrables qui portent les deux
partitions — placebo, contrastes, profil — ont ensuite recu leurs lignes VALIDATION, ce qui change leur
empreinte. Plutot que de couper chaque livrable en deux fichiers, l'etat fige de DEV est conserve tel quel
sous sorties\\gel_DEV\\ et ce script compare, ligne a ligne, les lignes partition = DEV des deux versions.
Un seul chiffre de DEV modifie apres l'ouverture de VALIDATION serait un resultat reecrit apres coup.

Sortie : AJOUTS_APRES_GEL_6C.json
"""
from commun6c import *

CSV = {'PLACEBO_APPARIE_6C.csv': 'partition', 'CONTRASTES_6C.csv': 'partition',
       'PROFIL_HORIZON_6C.csv': 'partition'}
JSON_DEV = {'sorties/PLANCHER_6C.json': ('planchers', 'DEV|'),
            'sorties/JUGEMENT_DEV_6C.json': (None, None)}

if __name__ == '__main__':
    gel = verifier('VERROU_6C')
    fige = gel['resultats_sur_DEV']['sha256']
    out = dict(quand=maintenant(), verrou=sha(V / 'VERROU_6C.json'),
               regle='les lignes partition = DEV doivent etre identiques, cellule par cellule, entre la '
                     'version figee (sorties/gel_DEV/) et la version publiee',
               fichiers={}, verdict=None)
    souci = []
    for nom, col in CSV.items():
        a = pd.read_csv(O / 'sorties' / 'gel_DEV' / nom, encoding='utf-8-sig')
        b = pd.read_csv(O / nom, encoding='utf-8-sig')
        ad = a[a[col] == 'DEV'].reset_index(drop=True)
        bd = b[b[col] == 'DEV'].reset_index(drop=True)
        egal = ad.shape == bd.shape and bool((ad.astype(str) == bd.astype(str)).all().all())
        if not egal:
            souci.append(nom)
        out['fichiers'][nom] = dict(
            sha_gel=fige.get(nom), sha_courant=sha(O / nom),
            lignes_DEV_gel=int(len(ad)), lignes_DEV_courant=int(len(bd)),
            lignes_VALIDATION_ajoutees=int((b[col] == 'VALIDATION').sum()),
            lignes_DEV_identiques=egal,
            nature='lignes VALIDATION ajoutees apres l ouverture ; DEV inchange' if egal
                   else 'ATTENTION : des lignes DEV different')
    # ---- PLANCHER_6C.json : les clefs DEV doivent etre inchangees
    a = lire(O / 'sorties' / 'gel_DEV' / 'PLANCHER_6C.json')['planchers']
    b = lire(S / 'PLANCHER_6C.json')['planchers']
    cles = [c for c in a if c.startswith('DEV|')]
    egal = all(a[c] == b.get(c) for c in cles)
    if not egal:
        souci.append('sorties/PLANCHER_6C.json')
    out['fichiers']['sorties/PLANCHER_6C.json'] = dict(
        sha_gel=fige.get('sorties/PLANCHER_6C.json'), sha_courant=sha(S / 'PLANCHER_6C.json'),
        clefs_DEV=len(cles), clefs_DEV_identiques=egal,
        clefs_VALIDATION_ajoutees=len([c for c in b if c.startswith('VALIDATION|')]),
        valeurs_DEV={c: a[c]['plancher'] for c in cles})
    # ---- JUGEMENT_DEV_6C.json ne doit PAS avoir bouge du tout
    j = sha(S / 'JUGEMENT_DEV_6C.json')
    inchange = j == fige.get('sorties/JUGEMENT_DEV_6C.json')
    if not inchange:
        souci.append('sorties/JUGEMENT_DEV_6C.json')
    out['fichiers']['sorties/JUGEMENT_DEV_6C.json'] = dict(
        sha_gel=fige.get('sorties/JUGEMENT_DEV_6C.json'), sha_courant=j, identique=inchange,
        nature='le jugement sur DEV ne doit pas bouger du tout')
    # ---- les fichiers figes qui n ont pas ete touches
    intacts = [n for n, h in fige.items()
               if (O / n).exists() and sha(O / n) == h]
    out['figes_intacts'] = dict(nombre=len(intacts), sur=len(fige))
    out['verdict'] = 'CONFORME' if not souci else f'A REGARDER : {souci}'
    ecrire(O / 'AJOUTS_APRES_GEL_6C.json', out)
    print(json.dumps(out, indent=1, ensure_ascii=False))
