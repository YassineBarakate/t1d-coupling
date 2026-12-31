"""Gel des empreintes AVANT l'ouverture unique de VALIDATION. python n_verrou7b.py

Fige, sans exception :
  * les 36 reseaux (meilleur.pt) : les 12 de Pcal0 entraines ici, et les 24 de D et Pcal repris de 6C,
    compares a la fois a l'empreinte de leur fini.json et a celle de VERROU_6C ;
  * tous les fichiers de resultats sur DEV : racine de l'etape 7B, sorties\\, donnees_privees\\DEV\\,
    verrous\\ ;
  * tout le code de l'etape 7B, chaque script range dans l'une de quatre classes :
      - verrouille  : empreinte inscrite dans PROTOCOLE_7B, ecrit avant le premier entrainement ;
      - corrige     : modifie apres le verrou mais AVANT tout entrainement, et consigne avec ses deux
                      empreintes dans CORRECTIONS_APRES_VERROU_7B (aucun a cette etape) ;
      - consigne    : AJOUTE apres le verrou et recense dans CORRECTIONS_APRES_VERROU_7B. C'est le cas
                      de f_campagne7b.py, ecrit 42 secondes apres les verrous ;
      - posterieur  : ecrit apres l'entrainement et l'evaluation sur DEV. Ces scripts n'analysent que
                      des poids deja figes : ils ne peuvent pas avoir influence l'entrainement. Le
                      placebo a ete calcule avant tout contraste, ce que l'ordre h_placebo7b.py puis
                      i_contrastes7b.py atteste.
  * les quatre jeux scelles, redits ici : aucun chemin de l'etape 7B n'y mene.

verrou() refuse une seconde ecriture : l'ouverture est donc unique. Tant que verrous\\VERROU_7B.json
n'existe pas, garde_validation_7b refuse toute lecture des tableaux de VALIDATION. Ce sera la
SIXIEME ouverture de VALIDATION du projet.
"""
from commun7b import *
from stat6c import verifier_identite
from g_evaluer7b import RACINE


def empreintes_reseaux():
    m = {}
    for bras in BRAS_EVALUES:
        for rd in sorted((RACINE[bras] / bras / f'{NT}_{W}').glob('*/fini.json')):
            f = lire(rd)
            assert sha(rd.parent / 'meilleur.pt') == f['sha_meilleur'], f'empreinte changee : {rd}'
            m[f'{bras}|{NT}|{W}|{f["seed"]}'] = f['sha_meilleur']
    return m


def classer_code(p):
    """Chaque script de code\\ dans sa classe, avec son empreinte du moment."""
    co = verifier('CORRECTIONS_APRES_VERROU_7B')
    corriges = {}; ajoutes = {}
    for c in co['corrections']:
        for n, d in c.get('fichiers_modifies', {}).items():
            corriges[n] = d['apres']
        ajoutes.update(c.get('fichiers_ajoutes', {}))
    out = {}
    for f in sorted((O / 'code').glob('*.py')):
        h = sha(f)
        if p['code_sha256'].get(f.name) == h:
            cl = 'verrouille'
        elif corriges.get(f.name) == h:
            cl = 'corrige'
        elif ajoutes.get(f.name) == h:
            cl = 'consigne'
        elif f.name in p['code_sha256'] or f.name in corriges or f.name in ajoutes:
            cl = 'MODIFIE HORS CONSIGNATION'
        else:
            cl = 'posterieur'
        out[f.name] = dict(sha256=h, classe=cl)
    return out


def resultats_dev():
    """Tout fichier de resultat portant sur DEV, sans exception."""
    r = {}
    for f in sorted(O.glob('*.csv')) + sorted(O.glob('*.json')) + sorted(O.glob('*.md')):
        r[f.name] = sha(f)
    for sd, nom in ((S, 'sorties'), (V, 'verrous'), (P / 'DEV', 'donnees_privees/DEV')):
        if sd.exists():
            for f in sorted(sd.glob('*')):
                if f.is_file():
                    r[f'{nom}/{f.name}'] = sha(f)
    return r


if __name__ == '__main__':
    p = verifier('PROTOCOLE_7B'); verifier_identite(); verrous_bien_places()
    rx = empreintes_reseaux()
    assert len(rx) == 3 * 12, f'{len(rx)} reseaux au lieu de 36'

    # --- les 24 repris doivent etre identiques a leurs empreintes de 6C
    v6c = verifier('VERROU_6C', racine=O6C / 'verrous')
    repris = {c: s for c, s in rx.items() if c.split('|')[0] in ('D', 'Pcal')}
    assert all(v6c['reseaux']['sha256'][c] == s for c, s in repris.items()), \
        'un reseau repris de 6C a change'
    print(f'  {len(repris)} reseaux de 6C identiques a VERROU_6C ; {len(rx) - len(repris)} de Pcal0')

    code = classer_code(p)
    mod = [n for n, d in code.items() if d['classe'] == 'MODIFIE HORS CONSIGNATION']
    assert not mod, f'code modifie hors consignation : {mod}'
    assert code['modeles7b.py']['sha256'] == p['derivation_du_code'], 'modeles7b.py a change'
    assert code['f_campagne7b.py']['classe'] == 'consigne', \
        'f_campagne7b.py doit etre consigne : lancer z_consignation7b.py'

    res = resultats_dev()
    for att in ('PLACEBO_APPARIE_7B.csv', 'CONTRASTES_7B.csv', 'RESULTATS_7B.csv',
                'PROFIL_HORIZON_7B.csv', 'PARTAGE_LAMBDA_7B.json',
                'sorties/PLANCHER_7B.json', 'sorties/JUGEMENT_DEV_7B.json',
                'sorties/DEV_COMPLET_7B.csv', 'sorties/EVALUATION_DEV_7B.json',
                'donnees_privees/DEV/mard_sujets_Pcal0.npz'):
        assert att in res, f'resultat DEV manquant au gel : {att}'
    par = {c: sum(1 for d in code.values() if d['classe'] == c)
           for c in ('verrouille', 'corrige', 'consigne', 'posterieur')}

    h = verrou('VERROU_7B', dict(
        date=maintenant(), etape='7B', regle='ouverture unique de VALIDATION',
        reentrainement='aucun, comme a l etape 5, en 6C et a l etape 7 : les poids ne dependent que de '
                       'TRAIN et l epoque est choisie sur DEV',
        protocole_sha256=sha(V / 'PROTOCOLE_7B.json'),
        reseaux=dict(nombre=len(rx), repris_de_6C=len(repris), entraines_ici=len(rx) - len(repris),
                     sha256=rx),
        resultats_sur_DEV=dict(nombre=len(res), sha256=res),
        code=dict(par_classe=par, fichiers=code,
                  note='les scripts "posterieur" n analysent que des poids deja figes ; le placebo a '
                       'ete calcule et ecrit avant tout contraste entre bras, ce que l ordre '
                       'h_placebo7b.py puis i_contrastes7b.py atteste ; "consigne" ne couvre que '
                       'f_campagne7b.py, ajoute 42 secondes apres les verrous et avant tout '
                       'entrainement, avec sa date dans CORRECTIONS_APRES_VERROU_7B.json'),
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'],
        ouverture='SIXIEME ouverture de VALIDATION du projet : 3B, 3C, etape 5, 6C, etape 7, puis '
                  'celle-ci. Mesuree sans verdict en 6B, 6D et 6E.',
        rappel='ce n est PAS un test independant : c est une reproduction sur d autres sujets. Une '
               'confirmation propre exigera test.parquet, scelle.'))
    print(f'VERROU_7B pose : {h}')
    print(f'  reseaux figes       : {len(rx)}')
    print(f'  resultats DEV figes : {len(res)}')
    print(f'  code                : {par}')
    print('VALIDATION est desormais ouverte, une seule fois.')
