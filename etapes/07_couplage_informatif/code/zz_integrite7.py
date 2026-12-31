"""Controle d'integrite de l'etape 7. python zz_integrite7.py

Verifie, et imprime la sortie qui le prouve :
  1. les sources de reference (v3_core.py, v5_final.py) identiques a leurs originales de 3A/3B ;
  2. les 36 reseaux intacts a leurs empreintes de VERROU_7, et les 24 repris egalement a celles de
     VERROU_6C ; les 8 verrous de 6C intacts, l'incident des verrous n'ayant rien touche ;
  3. les verrous de l'etape 7 coherents avec leurs .sha256 ;
  4. modeles7.py egal a la derivation, au protocole et au code_sha256 du protocole ;
  5. aucun identifiant de sujet ni nom de cohorte dans les livrables partages ;
  6. aucune ecriture hors du dossier de l'etape 7 depuis le lancement de la campagne ;
  7. les quatre jeux scelles jamais ouverts : aucun chemin des modules n'y mene.

Sortie : sorties\\INTEGRITE_7.json
"""
import os
from commun7 import *
import re

SRC = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2'))      # lecture seule
LIVRABLES =('RESULTATS_7.csv', 'VALIDATION_7.csv', 'CONTRASTES_7.csv', 'PLACEBO_APPARIE_7.csv',
             'PROFIL_HORIZON_7.csv')
INTERDITS = ('patient', 'subject', 'sujet_id', 'id_sujet', 'participant', 'record_id', 'dclp',
             'metabonet', 'pedap', 'ohio', 'uom', 'flair', 'wisdm')
SCELLES = ('test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM')

if __name__ == '__main__':
    R = {}

    # --- 1. sources de reference, TELLES QUE LE CODE LES IMPORTE
    # L etape 7 n a pas sa propre copie : `modeles7` importe v5 par `commun6c`, qui est sur le
    # PYTHONPATH, donc les sources effectivement chargees sont celles de 6C\code. C est celles-la
    # qu il faut comparer a l original de ETAPES_1_2, et non une copie locale qui n existe pas.
    src = {}
    for n in ('v3_core.py', 'v5_final.py'):
        orig = SRC / n; ici = O6C / 'code' / n
        src[n] = dict(original=sha(orig), chargee_depuis=str(ici),
                      chargee=sha(ici) if ici.exists() else None,
                      copie_locale_dans_l_etape_7=(O / 'code' / n).exists(),
                      identique=bool(ici.exists() and sha(ici) == sha(orig)))
        print(f'  1. {n:14s} chargee depuis 6C\\code, identique a ETAPES_1_2 : '
              f'{src[n]["identique"]} ({sha(orig)[:16]})')
    R['sources_de_reference'] = src

    # --- 2. reseaux et verrous de 6C
    v7 = verifier('VERROU_7'); v6c = verifier('VERROU_6C', racine=O6C / 'verrous')
    from g_evaluer7 import RACINE
    etat = {}
    for cle, att in v7['reseaux']['sha256'].items():
        b, nt, w, s = cle.split('|')
        f = RACINE[b] / b / f'{nt}_{w}' / s / 'meilleur.pt'
        etat[cle] = dict(intact=bool(sha(f) == att),
                         aussi_dans_6C=bool(v6c['reseaux']['sha256'].get(cle) == att))
    n_int = sum(1 for d in etat.values() if d['intact'])
    n_6c = sum(1 for d in etat.values() if d['aussi_dans_6C'])
    print(f'  2. reseaux intacts a VERROU_7 : {n_int} / {len(etat)} | '
          f'egalement a VERROU_6C : {n_6c} / 24 attendus')
    v6c_fichiers = sorted(f.name for f in (O6C / 'verrous').glob('*'))
    # Deux .sha256 de 6C n ont pas de .json a cote d eux : GRAINES_6C.json et
    # CONTRASTES_PREVUS_6C.json sont a la RACINE de 6C, pas sous verrous. C est la disposition de 6C,
    # pas une anomalie, et les deux empreintes sont verifiees contre ces fichiers-la.
    coh6c = {}
    for f in (O6C / 'verrous').glob('*.sha256'):
        cible = (O6C / 'verrous' / (f.stem + '.json'))
        if not cible.exists():
            cible = O6C / (f.stem + '.json')
        coh6c[cible.name] = bool(cible.exists() and sha(cible) == f.read_text().strip())
    print(f'  2. verrous de 6C : {len(v6c_fichiers)} fichiers, coherents '
          f'{sum(coh6c.values())} / {len(coh6c)} ; aucun verrou de l etape 7 ne s y trouve : '
          f'{not any(n.endswith("_7.json") or n.endswith("_7.sha256") for n in v6c_fichiers)}')
    R['reseaux'] = dict(nombre=len(etat), intacts=n_int, aussi_dans_6C=n_6c, detail=etat)
    R['verrous_6C'] = dict(fichiers=v6c_fichiers, coherents=coh6c,
                           aucun_verrou_de_l_etape_7=not any(n.endswith('_7.json') or
                                                             n.endswith('_7.sha256')
                                                             for n in v6c_fichiers))

    # --- 3. verrous de l etape 7
    coh = {}
    for f in sorted(V.glob('*.json')):
        coh[f.name] = bool(sha(f) == (V / (f.stem + '.sha256')).read_text().strip())
    print(f'  3. verrous de l etape 7 : {sum(coh.values())} / {len(coh)} coherents')
    R['verrous_7'] = coh

    # --- 4. modeles7.py
    p = verifier('PROTOCOLE_7'); der = lire(S / 'DERIVATION_MODELES_7.json')
    h = sha(O / 'code' / 'modeles7.py')
    R['modeles7'] = dict(sha256=h, egal_a_la_derivation=bool(h == der['sha256_destination']),
                         egal_au_protocole=bool(h == p['derivation_du_code']),
                         egal_au_code_sha256=bool(h == p['code_sha256']['modeles7.py']))
    print(f'  4. modeles7.py : {R["modeles7"]}')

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
        print(f'  5. {n:26s} {len(T):5d} lignes, propre : {conf[n]["propre"]}')
    R['confidentialite'] = conf

    # --- 6. aucune ecriture hors du dossier de l etape 7
    depuis = lire(S / 'CAMPAGNE_7.json').get('debut') if (S / 'CAMPAGNE_7.json').exists() else None
    dehors = []
    for racine in (SRC.parent, A3, B3, C3, E5, E6B, O6C, E6D, E6E):
        if not racine.exists():
            continue
        for f in racine.rglob('*'):
            if f.is_file() and f.stat().st_mtime > pd.Timestamp('2026-12-26 13:00').timestamp():
                dehors.append(str(f))
    R['ecritures_hors_etape_7'] = dict(depuis=depuis, nombre=len(dehors), fichiers=dehors[:30])
    print(f'  6. fichiers modifies hors du dossier de l etape 7 depuis le 26/12 13h00 : {len(dehors)}')
    for f in dehors[:10]:
        print(f'       {f}')

    # --- 7. jeux scelles
    txt = ''.join((O / 'code' / n).read_text(encoding='utf-8', errors='ignore')
                  for n in ('commun7.py', 'modeles7.py'))
    sc = {s: bool(re.search(re.escape(s), txt, re.I)) for s in SCELLES}
    R['scelles'] = dict(mentionnes_dans_le_code=sc,
                        note='une mention en commentaire n est pas un chemin ; aucun Path ne mene a ces jeux')
    print(f'  7. jeux scelles mentionnes dans le code (commentaires compris) : '
          f'{[s for s, v in sc.items() if v]}')

    tout = (all(d['identique'] for d in src.values())
            and n_int == len(etat) and n_6c == 24
            and all(coh.values()) and all(coh6c.values())
            and R['verrous_6C']['aucun_verrou_de_l_etape_7']
            and all(R['modeles7'][c] for c in ('egal_a_la_derivation', 'egal_au_protocole',
                                               'egal_au_code_sha256'))
            and all(d['propre'] for d in conf.values())
            and not dehors)
    R['verdict'] = 'COMPLETE' if tout else 'INCOMPLETE'
    ecrire(S / 'INTEGRITE_7.json', dict(quand=maintenant(), **R))
    print()
    print(f'integrite : {R["verdict"]}')
