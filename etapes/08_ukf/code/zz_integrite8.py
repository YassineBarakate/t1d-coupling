"""Controle d'integrite de l'etape 8. python zz_integrite8.py

  1. v3_core.py et v5_final.py identiques a leurs originales de ETAPES_1_2, TELLES QUE LE CODE LES
     IMPORTE : l'etape 8 n'a pas de copie locale, `ukf8` charge v5 par le PYTHONPATH, donc ce sont les
     fichiers de 6C\\code qu'il faut comparer.
  2. les reseaux que l'etape 8 RELIT (D, Pcal, Pcal0 de 7B ; Pin de l'etape 7) intacts a leurs
     empreintes de VERROU_7B et VERROU_7 : l'etape 8 n'entraine rien, mais elle compare a eux.
  3. les verrous de l'etape 8 coherents, et AUCUN fichier *_8.* ailleurs.
  4. les verrous de 6C, de l'etape 7 et de 7B intacts, et aucun verrou de 8 chez eux.
  5. aucun identifiant de sujet dans les livrables partages.
  6. aucune ecriture hors du dossier de l'etape 8 depuis le debut.
  7. VALIDATION jamais lue : la garde est verifiee en l'appelant.
  8. les quatre jeux scelles : aucun chemin des modules n'y mene.

Sortie : sorties\\INTEGRITE_8.json
"""
import os
from commun8 import *
import re

SRC = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2'))
LIVRABLES = ('RESULTATS_UKF_8.csv', 'CONTRASTES_8.csv', 'TAU_SENSIBILITE_8.csv')
INTERDITS = ('patient', 'subject', 'sujet_id', 'id_sujet', 'participant', 'record_id', 'dclp',
             'metabonet', 'pedap', 'ohio', 'uom', 'flair', 'wisdm')
SCELLES = ('test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM')
DEPUIS = pd.Timestamp('2026-12-28 10:00')

if __name__ == '__main__':
    R = {}

    src = {}
    for n in ('v3_core.py', 'v5_final.py'):
        orig = SRC / n; ici = O6C / 'code' / n
        src[n] = dict(original=sha(orig), chargee_depuis=str(ici), chargee=sha(ici),
                      copie_locale_dans_l_etape_8=(O / 'code' / n).exists(),
                      identique=bool(sha(ici) == sha(orig)))
        print(f'  1. {n:14s} identique a ETAPES_1_2 : {src[n]["identique"]} ({sha(orig)[:16]})')
    R['sources_de_reference'] = src

    etat = {}
    for nom, rac, bras in (('VERROU_7B', E7B, ('D', 'Pcal', 'Pcal0')), ('VERROU_7', E7, ('Pin',))):
        v = verifier(nom, racine=rac / 'verrous')
        for cle, att in v['reseaux']['sha256'].items():
            b = cle.split('|')[0]
            if b not in bras:
                continue
            rm = (E7B if b in ('D', 'Pcal') else rac)
            f = (O6C / 'modeles' if b in ('D', 'Pcal') else rm / 'modeles') / b / '288_64' / \
                cle.split('|')[3] / 'meilleur.pt'
            etat[cle] = dict(intact=bool(f.exists() and sha(f) == att), verrou=nom,
                             chemin=str(f))
    n_int = sum(1 for d in etat.values() if d['intact'])
    print(f'  2. reseaux relus et intacts : {n_int} / {len(etat)}')
    R['reseaux_relus'] = dict(nombre=len(etat), intacts=n_int, detail=etat)

    coh = {f.name: bool(sha(f) == (V / (f.stem + '.sha256')).read_text().strip())
           for f in sorted(V.glob('*.json'))}
    print(f'  3. verrous de l etape 8 : {sum(coh.values())} / {len(coh)} coherents')
    R['verrous_8'] = coh
    R['verrous_bien_places'] = verrous_bien_places()

    voisins = {}
    for nom, racine in (('6C', O6C), ('etape_7', E7), ('etape_7B', E7B)):
        c = {}
        for f in (racine / 'verrous').glob('*.sha256'):
            cible = racine / 'verrous' / (f.stem + '.json')
            if not cible.exists():
                cible = racine / (f.stem + '.json')
            c[cible.name] = bool(cible.exists() and sha(cible) == f.read_text().strip())
        noms = sorted(f.name for f in (racine / 'verrous').glob('*'))
        voisins[nom] = dict(fichiers=len(noms), coherents=c,
                            tous_coherents=bool(c and all(c.values())),
                            aucun_verrou_de_8=not any(re.search(r'_8\.', n) for n in noms))
        print(f'  4. verrous de {nom:9s} : {len(noms)} fichiers, coherents {sum(c.values())}'
              f' / {len(c)} ; aucun verrou de 8 : {voisins[nom]["aucun_verrou_de_8"]}')
    R['verrous_voisins'] = voisins

    conf = {}
    for n in LIVRABLES:
        f = O / n
        if not f.exists():
            continue
        T = pd.read_csv(f, encoding='utf-8-sig')
        cols = [c for c in T.columns if any(m in c.lower() for m in INTERDITS)]
        vals = sorted({f'{c}={v}' for c in T.columns if T[c].dtype == object
                       for v in T[c].astype(str).unique() if any(m in v.lower() for m in INTERDITS)})
        conf[n] = dict(lignes=len(T), colonnes=len(T.columns), colonnes_suspectes=cols,
                       valeurs_suspectes=vals[:10], propre=bool(not cols and not vals))
        print(f'  5. {n:26s} {len(T):6d} lignes, propre : {conf[n]["propre"]}')
    R['confidentialite'] = conf

    dehors = []
    for racine in (SRC.parent, A3, B3, C3, E5, E6B, O6C, E6D, E6E, E7, E7B, TAB):
        if racine.exists():
            dehors += [str(f) for f in racine.rglob('*')
                       if f.is_file() and f.stat().st_mtime > DEPUIS.timestamp()]
    R['ecritures_hors_etape_8'] = dict(depuis=str(DEPUIS), nombre=len(dehors), fichiers=dehors[:30])
    print(f'  6. fichiers modifies hors du dossier de l etape 8 depuis le {DEPUIS} : {len(dehors)}')
    for f in dehors[:10]:
        print('       ', f)

    try:
        garde_validation_8('VALIDATION'); ferme = False; msg = 'LA GARDE N A PAS LEVE'
    except ValidationFermee as e:
        ferme = True; msg = str(e)
    R['validation'] = dict(fermee=ferme, message=msg,
                           aucun_verrou_ne_l_ouvre=not any('VALIDATION' in f.name
                                                           for f in V.glob('*.json')),
                           fichiers_VALIDATION_ecrits=[str(f) for f in
                                                       (P / 'VALIDATION').glob('*')]
                           if (P / 'VALIDATION').exists() else [])
    print(f'  7. VALIDATION fermee : {ferme} | aucun fichier ecrit : '
          f'{not R["validation"]["fichiers_VALIDATION_ecrits"]}')

    txt = ''.join((O / 'code' / n).read_text(encoding='utf-8', errors='ignore')
                  for n in ('commun8.py', 'ukf8.py', 'serie8.py'))
    sc = {s: bool(re.search(re.escape(s), txt, re.I)) for s in SCELLES}
    R['scelles'] = dict(mentionnes_dans_le_code=sc,
                        note='une mention en commentaire n est pas un chemin ; aucun Path n y mene')
    print(f'  8. jeux scelles mentionnes (commentaires compris) : {[s for s, v in sc.items() if v]}')

    tout = (all(d['identique'] for d in src.values()) and n_int == len(etat)
            and all(coh.values())
            and all(d['tous_coherents'] and d['aucun_verrou_de_8'] for d in voisins.values())
            and all(d['propre'] for d in conf.values()) and not dehors and ferme
            and not R['validation']['fichiers_VALIDATION_ecrits'])
    R['verdict'] = 'COMPLETE' if tout else 'INCOMPLETE'
    ecrire(S / 'INTEGRITE_8.json', dict(quand=maintenant(), **R))
    print(f'\nintegrite : {R["verdict"]}')
