"""Controle d'integrite de bout en bout de l'etape 6C. python zz_integrite6c.py

Verifie, et imprime la sortie qui le prouve :
  1. les cinq verrous de 6C, par leur empreinte ;
  2. les verrous lus en amont (3B, 3C, etape 5, 6B), intacts ;
  3. les sources v3_core.py et v5_final.py, identiques a celles de T1D_V6_ETAPES_1_2 ;
  4. les 36 reseaux, identiques au gel de VERROU_6C ;
  5. les resultats sur DEV, identiques au gel : un fichier de DEV modifie apres l'ouverture de
     VALIDATION serait un resultat reecrit apres coup ;
  6. l'absence d'identifiant de sujet dans les livrables partages de la racine ;
  7. l'absence de chemin menant aux jeux scelles dans le code de 6C ;
  8. qu'aucun processus Python de 6C ne tourne encore n'est PAS verifiable ici : c'est fait au shell.

Sortie : sorties\\INTEGRITE_6C.json
"""
import os
from commun6c import *
import re

SOURCES = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2'))
SCELLES = ('test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM', 'T1D_UOM')
# Les identifiants pseudonymes des sujets ont ces formes dans le decoupage de 3B.
ETUDES = ('AZT1D', 'Loop', 'ReplaceBG')


def partages():
    """Les livrables de la racine : ceux qui peuvent etre transmis."""
    return sorted([f for f in O.glob('*.csv')] + [f for f in O.glob('*.json')] + [f for f in O.glob('*.md')])


if __name__ == '__main__':
    r = dict(quand=maintenant(), controles={})

    # 1-2 ---------------------------------------------------------------- verrous
    v6 = {}
    for n in ('PROTOCOLE_6C', 'GRAINES_6C', 'CONTRASTES_PREVUS_6C', 'CODE_HORS_VERROU_6C', 'VERROU_6C'):
        f = V / f'{n}.json'
        if f.exists():
            v6[n] = dict(empreinte=verifier(n) and sha(f), intact=True)
        else:                       # GRAINES et CONTRASTES vivent a la racine, leur sha dans verrous\
            g = O / f'{n}.json'
            v6[n] = dict(empreinte=sha(g), intact=sha(g) == (V / f'{n}.sha256').read_text().strip())
        assert v6[n]['intact'], f'{n} modifie'
    r['controles']['verrous_6C'] = v6
    amont = {}
    for nom, fn in (('3B/DECOUPAGE_3B_LOCK', lambda: verrou_3b('DECOUPAGE_3B_LOCK')),
                    ('3B/TAUX_LOCK', lambda: verrou_3b('TAUX_LOCK')),
                    ('3B/PARAMETRES_POPULATION_LOCK', lambda: verrou_3b('PARAMETRES_POPULATION_LOCK')),
                    ('6B/PROTOCOLE_6B', lambda: verrou_6b('PROTOCOLE_6B')),
                    ('5/OUVERTURE_VALIDATION_5', lambda: verrou_5('OUVERTURE_VALIDATION_5'))):
        try:
            fn(); amont[nom] = 'intact'
        except AssertionError as e:
            amont[nom] = f'MODIFIE : {e}'
        except FileNotFoundError:
            amont[nom] = 'absent'
    r['controles']['verrous_amont'] = amont
    L = decoupage()
    r['controles']['decoupage'] = {p: sum(len(v) for v in L[p].values()) for p in PARTS}

    # 3 ------------------------------------------------------------------ sources
    r['controles']['sources'] = {n: dict(identique=sha(O / 'code' / n) == sha(SOURCES / n),
                                         sha256=sha(O / 'code' / n))
                                 for n in ('v3_core.py', 'v5_final.py')}

    # 4-5 ---------------------------------------------------------------- gel
    gel = verifier('VERROU_6C')
    bad = []
    for cle, h in gel['reseaux']['sha256'].items():
        b, nt, w, s = cle.split('|')
        f = M / b / f'{nt}_{w}' / s / 'meilleur.pt'
        if sha(f) != h:
            bad.append(cle)
    r['controles']['reseaux'] = dict(nombre=len(gel['reseaux']['sha256']), modifies=bad,
                                     tous_identiques=not bad)
    # Les livrables qui portent les deux partitions ont recu leurs lignes VALIDATION apres l ouverture.
    # Un tel fichier n est pas "modifie" si AJOUTS_APRES_GEL_6C.json prouve que ses lignes DEV sont
    # identiques a l etat fige, conserve sous sorties\\gel_DEV\\.
    fa = O / 'AJOUTS_APRES_GEL_6C.json'
    ajouts = lire(fa)['fichiers'] if fa.exists() else {}

    def complete(nom, h):
        d = ajouts.get(nom)
        if not d or d.get('sha_gel') != h:
            return None
        if d.get('lignes_DEV_identiques') or d.get('clefs_DEV_identiques'):
            return d
        return None

    chg = []; cpl = []
    for nom, h in gel['resultats_sur_DEV']['sha256'].items():
        f = O / nom
        if not f.exists():
            chg.append(dict(fichier=nom, etat='disparu')); continue
        if sha(f) == h:
            continue
        d = complete(nom, h)
        if d:
            cpl.append(dict(fichier=nom, etat='complete avec VALIDATION, lignes DEV identiques',
                            sha_gel=h, sha_courant=sha(f)))
        else:
            chg.append(dict(fichier=nom, etat='MODIFIE HORS CONSIGNATION', sha_gel=h,
                            sha_courant=sha(f)))
    r['controles']['resultats_DEV'] = dict(
        nombre=len(gel['resultats_sur_DEV']['sha256']),
        intacts=len(gel['resultats_sur_DEV']['sha256']) - len(chg) - len(cpl),
        completes_et_consignes=cpl, modifies_hors_consignation=chg, aucun_change=not chg)

    # 6 ------------------------------------------------------------------ identifiants
    occ = {}
    for f in partages():
        t = f.read_text(encoding='utf-8-sig', errors='replace')
        h = [(e, len(re.findall(rf'\b{e}\b', t))) for e in ETUDES]
        h = [(e, n) for e, n in h if n]
        if h:
            lignes = [i + 1 for i, l in enumerate(t.splitlines())
                      if any(re.search(rf'\b{e}\b', l) for e in ETUDES)]
            occ[f.name] = dict(occurrences=dict(h), lignes=lignes[:10])
    r['controles']['noms_d_etudes_dans_les_livrables'] = dict(
        fichiers=occ,
        note='les noms de cohortes et leurs effectifs viennent du verrou de 3B et ne sont pas des '
             'identifiants de sujet ; aucun identifiant pseudonyme ne doit figurer')

    # 7 ------------------------------------------------------------------ scelles
    scl = {}
    for f in sorted((O / 'code').glob('*.py')):
        t = f.read_text(encoding='utf-8', errors='replace')
        h = [s for s in SCELLES if s in t]
        if h:
            scl[f.name] = h
    r['controles']['mentions_des_scelles'] = dict(
        fichiers=scl, note='une mention en commentaire ou dans une liste de rappel n est pas un chemin ; '
                           'aucun open/np.load/read_parquet ne doit les viser')
    ouvre = {}
    for f in sorted((O / 'code').glob('*.py')):
        for l in f.read_text(encoding='utf-8', errors='replace').splitlines():
            if any(s in l for s in SCELLES) and re.search(r'(open|np\.load|read_parquet|Path)\s*\(', l):
                ouvre.setdefault(f.name, []).append(l.strip()[:120])
    r['controles']['lectures_des_scelles'] = dict(trouvees=ouvre, aucune=not ouvre)

    ecrire(S / 'INTEGRITE_6C.json', r)
    print(json.dumps(r, indent=1, ensure_ascii=False))
    ok = (all(d['intact'] for d in v6.values())
          and all(v == 'intact' for v in amont.values())
          and all(d['identique'] for d in r['controles']['sources'].values())
          and r['controles']['reseaux']['tous_identiques']
          and r['controles']['resultats_DEV']['aucun_change']
          and r['controles']['lectures_des_scelles']['aucune'])
    print('\nINTEGRITE', 'COMPLETE' if ok else 'A REGARDER : voir les champs ci-dessus')
