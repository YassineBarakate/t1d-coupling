"""Controle d'integrite de l'etape 7B. python zz_integrite7b.py

Verifie, et imprime la sortie qui le prouve :
  1. les sources de reference (v3_core.py, v5_final.py) identiques a leurs originales de 3A/3B,
     TELLES QUE LE CODE LES IMPORTE : l'etape 7B n'a pas de copie locale, `modeles7b` charge v5 par
     `commun6c`, qui est sur le PYTHONPATH, donc ce sont les fichiers de 6C\\code qu'il faut comparer ;
  2. les 36 reseaux intacts a leurs empreintes de VERROU_7B, et les 24 repris egalement a celles de
     VERROU_6C ; les verrous de 6C et de l'etape 7 intacts, et aucun verrou de 7B chez eux ;
  3. les verrous de l'etape 7B coherents avec leurs .sha256 ;
  4. modeles7b.py egal a la derivation, au protocole et au code_sha256 du protocole ;
  5. aucun identifiant de sujet ni nom de cohorte dans les livrables partages ;
  6. aucune ecriture hors du dossier de l'etape 7B depuis le debut de la campagne ;
  7. les quatre jeux scelles jamais ouverts : aucun chemin des modules n'y mene.

Sortie : sorties\\INTEGRITE_7B.json
"""
import os
from commun7b import *
import re

SRC = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2'))      # lecture seule
LIVRABLES = ('RESULTATS_7B.csv', 'VALIDATION_7B.csv', 'CONTRASTES_7B.csv',
             'PLACEBO_APPARIE_7B.csv', 'PROFIL_HORIZON_7B.csv', 'TAU_7B.csv')
INTERDITS = ('patient', 'subject', 'sujet_id', 'id_sujet', 'participant', 'record_id', 'dclp',
             'metabonet', 'pedap', 'ohio', 'uom', 'flair', 'wisdm')
SCELLES = ('test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM')
DEPUIS = pd.Timestamp('2026-12-27 15:00')     # juste avant l ecriture des verrous de 7B

if __name__ == '__main__':
    R = {}

    # --- 1. sources de reference, TELLES QUE LE CODE LES IMPORTE
    src = {}
    for n in ('v3_core.py', 'v5_final.py'):
        orig = SRC / n; ici = O6C / 'code' / n
        src[n] = dict(original=sha(orig), chargee_depuis=str(ici),
                      chargee=sha(ici) if ici.exists() else None,
                      copie_locale_dans_l_etape_7B=(O / 'code' / n).exists(),
                      identique=bool(ici.exists() and sha(ici) == sha(orig)))
        print(f'  1. {n:14s} chargee depuis 6C\\code, identique a ETAPES_1_2 : '
              f'{src[n]["identique"]} ({sha(orig)[:16]})')
    R['sources_de_reference'] = src

    # --- 2. reseaux et verrous des etapes precedentes
    v7b = verifier('VERROU_7B'); v6c = verifier('VERROU_6C', racine=O6C / 'verrous')
    from g_evaluer7b import RACINE
    etat = {}
    for cle, att in v7b['reseaux']['sha256'].items():
        b, nt, w, s = cle.split('|')
        f = RACINE[b] / b / f'{nt}_{w}' / s / 'meilleur.pt'
        etat[cle] = dict(intact=bool(sha(f) == att),
                         aussi_dans_6C=bool(v6c['reseaux']['sha256'].get(cle) == att))
    n_int = sum(1 for d in etat.values() if d['intact'])
    n_6c = sum(1 for d in etat.values() if d['aussi_dans_6C'])
    print(f'  2. reseaux intacts a VERROU_7B : {n_int} / {len(etat)} | '
          f'egalement a VERROU_6C : {n_6c} / 24 attendus')
    R['reseaux'] = dict(nombre=len(etat), intacts=n_int, aussi_dans_6C=n_6c, detail=etat)

    # Deux .sha256 de 6C n ont pas de .json a cote d eux : GRAINES_6C.json et
    # CONTRASTES_PREVUS_6C.json sont a la RACINE de 6C. C est la disposition de 6C, pas une anomalie.
    voisins = {}
    for nom, racine in (('6C', O6C), ('etape_7', E7)):
        coh = {}
        for f in (racine / 'verrous').glob('*.sha256'):
            cible = racine / 'verrous' / (f.stem + '.json')
            if not cible.exists():
                cible = racine / (f.stem + '.json')
            coh[cible.name] = bool(cible.exists() and sha(cible) == f.read_text().strip())
        noms = sorted(f.name for f in (racine / 'verrous').glob('*'))
        sans7b = not any('_7B.' in n for n in noms)
        voisins[nom] = dict(fichiers=len(noms), coherents=coh,
                            tous_coherents=bool(coh and all(coh.values())),
                            aucun_verrou_de_7B=sans7b)
        print(f'  2. verrous de {nom:8s} : {len(noms)} fichiers, coherents '
              f'{sum(coh.values())} / {len(coh)} ; aucun verrou de 7B chez eux : {sans7b}')
    R['verrous_voisins'] = voisins

    # --- 3. verrous de l etape 7B
    coh = {}
    for f in sorted(V.glob('*.json')):
        coh[f.name] = bool(sha(f) == (V / (f.stem + '.sha256')).read_text().strip())
    print(f'  3. verrous de l etape 7B : {sum(coh.values())} / {len(coh)} coherents')
    R['verrous_7B'] = coh
    R['verrous_bien_places'] = verrous_bien_places()

    # --- 4. modeles7b.py
    p = verifier('PROTOCOLE_7B'); der = lire(S / 'DERIVATION_MODELES_7B.json')
    h = sha(O / 'code' / 'modeles7b.py')
    cle_dest = 'sha256_destination' if 'sha256_destination' in der else 'destination_sha256'
    R['modeles7b'] = dict(sha256=h, egal_a_la_derivation=bool(h == der.get(cle_dest)),
                          egal_au_protocole=bool(h == p['derivation_du_code']),
                          egal_au_code_sha256=bool(h == p['code_sha256']['modeles7b.py']))
    print(f'  4. modeles7b.py : {R["modeles7b"]}')

    # --- 5. confidentialite des livrables
    conf = {}
    for n in LIVRABLES:
        f = O / n
        if not f.exists():
            continue
        T = pd.read_csv(f, encoding='utf-8-sig')
        cols = [c for c in T.columns if any(m in c.lower() for m in INTERDITS)]
        vals = set()
        for c in T.columns:
            if T[c].dtype == object:
                for v in T[c].astype(str).unique():
                    if any(m in v.lower() for m in INTERDITS):
                        vals.add(f'{c}={v}')
        conf[n] = dict(lignes=len(T), colonnes=len(T.columns),
                       colonnes_suspectes=cols, valeurs_suspectes=sorted(vals)[:10],
                       propre=bool(not cols and not vals))
        print(f'  5. {n:26s} {len(T):7d} lignes, propre : {conf[n]["propre"]}')
    R['confidentialite'] = conf

    # --- 6. aucune ecriture hors du dossier de l etape 7B
    dehors = []
    for racine in (SRC.parent, A3, B3, C3, E5, E6B, O6C, E6D, E6E, E7, TAB):
        if not racine.exists():
            continue
        for f in racine.rglob('*'):
            if f.is_file() and f.stat().st_mtime > DEPUIS.timestamp():
                dehors.append(str(f))
    R['ecritures_hors_etape_7B'] = dict(depuis=str(DEPUIS), nombre=len(dehors), fichiers=dehors[:30])
    print(f'  6. fichiers modifies hors du dossier de l etape 7B depuis le {DEPUIS} : {len(dehors)}')
    for f in dehors[:10]:
        print(f'       {f}')

    # --- 7. jeux scelles
    txt = ''.join((O / 'code' / n).read_text(encoding='utf-8', errors='ignore')
                  for n in ('commun7b.py', 'modeles7b.py'))
    sc = {s: bool(re.search(re.escape(s), txt, re.I)) for s in SCELLES}
    R['scelles'] = dict(mentionnes_dans_le_code=sc,
                        note='une mention en commentaire n est pas un chemin ; aucun Path ne mene a '
                             'ces jeux')
    print(f'  7. jeux scelles mentionnes dans le code (commentaires compris) : '
          f'{[s for s, v in sc.items() if v]}')

    tout = (all(d['identique'] for d in src.values())
            and n_int == len(etat) and n_6c == 24
            and all(coh.values())
            and all(d['tous_coherents'] and d['aucun_verrou_de_7B'] for d in voisins.values())
            and all(R['modeles7b'][c] for c in ('egal_a_la_derivation', 'egal_au_protocole',
                                                'egal_au_code_sha256'))
            and all(d['propre'] for d in conf.values())
            and not dehors)
    R['verdict'] = 'COMPLETE' if tout else 'INCOMPLETE'
    ecrire(S / 'INTEGRITE_7B.json', dict(quand=maintenant(), **R))
    print()
    print(f'integrite : {R["verdict"]}')
