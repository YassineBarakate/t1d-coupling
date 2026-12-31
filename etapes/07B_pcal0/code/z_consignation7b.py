"""Consignation des fichiers de code ajoutes APRES le verrou. python z_consignation7b.py

Un seul fichier est concerne, et il faut le dire plutot que le laisser passer pour « posterieur » :

    f_campagne7b.py, ecrit le 2026-12-27 a 15:24:21, soit 42 SECONDES APRES l'ecriture des quatre
    verrous (15:23:39). Il n'est donc PAS dans `code_sha256` de PROTOCOLE_7B.json, alors que c'est lui
    qui a conduit les douze entrainements.

Ce n'est pas une correction d'un fichier verrouille : c'est un ajout. Le script qui le lance ne peut
pas changer ce que le protocole fixe (regime, graines, lambda, bras, capacite), toutes ces valeurs
venant de `modeles7b.py` et de `commun7b.py`, verrouilles l'un et l'autre ; et son empreinte n'a pas
bouge depuis son ecriture, donc le fichier qui a tourne est celui-ci. Mais la trace doit exister, et
elle doit dire la date : c'est ce que fait ce fichier-ci, sur le modele de
CORRECTIONS_APRES_VERROU_7.json, qui avait consigne le meme ecart a l'etape 7.

Sortie : verrous\\CORRECTIONS_APRES_VERROU_7B.json
"""
from commun7b import *
from datetime import datetime

AJOUTES = ('f_campagne7b.py',)

if __name__ == '__main__':
    p = verifier('PROTOCOLE_7B'); verrous_bien_places()
    aj = {}
    for n in AJOUTES:
        f = O / 'code' / n
        assert f.exists(), f'{n} introuvable'
        assert n not in p['code_sha256'], f'{n} est deja dans code_sha256 : rien a consigner'
        aj[n] = dict(sha256=sha(f),
                     ecrit=datetime.fromtimestamp(f.stat().st_mtime).isoformat(timespec='seconds'))
        print(f'  {n} : {aj[n]["sha256"]}  ecrit {aj[n]["ecrit"]}')

    # --- le regime, lui, est intact : modeles7b.py n a pas bouge depuis la derivation
    smod = sha(O / 'code' / 'modeles7b.py')
    reg = dict(modeles7b_sha256=smod,
               egal_a_la_derivation=bool(smod == p['derivation_du_code']),
               egal_au_code_sha256_du_protocole=bool(smod == p['code_sha256']['modeles7b.py']))
    assert reg['egal_a_la_derivation'] and reg['egal_au_code_sha256_du_protocole'], \
        'modeles7b.py a change depuis le verrou'
    com = sha(O / 'code' / 'commun7b.py')
    reg['commun7b_sha256'] = com
    reg['commun7b_egal_au_protocole'] = bool(com == p['code_sha256']['commun7b.py'])
    assert reg['commun7b_egal_au_protocole'], 'commun7b.py a change depuis le verrou'
    print(f'  modeles7b.py et commun7b.py : inchanges depuis le verrou')

    h = verrou('CORRECTIONS_APRES_VERROU_7B', dict(
        etape='7B', protocole_sha256=sha(V / 'PROTOCOLE_7B.json'),
        corrections=[dict(
            quand=maintenant(),
            motif='consignation d un AJOUT, non d une correction : f_campagne7b.py a ete ecrit 42 '
                  'secondes apres les quatre verrous et ne figure donc pas dans code_sha256 du '
                  'protocole, alors que c est lui qui a conduit les douze entrainements',
            au_moment_de_l_ajout='aucun entrainement n avait eu lieu : la campagne a demarre vers '
                                 '15:24:39, apres l ecriture du script a 15:24:21',
            portee='le script de lancement ne fixe aucun element du protocole. Regime, graines, '
                   'lambda, bras et capacite viennent de modeles7b.py et de commun7b.py, verrouilles '
                   'tous les deux et verifies inchanges ci-dessous.',
            fichiers_modifies={},
            fichiers_ajoutes={n: d['sha256'] for n, d in aj.items()},
            dates_d_ecriture={n: d['ecrit'] for n, d in aj.items()},
            fichiers_disparus=[],
            regime_intact=reg)],
        meme_ecart_a_l_etape_7='oui : f_campagne7.py avait ete consigne de la meme facon dans '
                               'CORRECTIONS_APRES_VERROU_7.json, classe « consigne »'))
    print(f'CORRECTIONS_APRES_VERROU_7B pose : {h}')
