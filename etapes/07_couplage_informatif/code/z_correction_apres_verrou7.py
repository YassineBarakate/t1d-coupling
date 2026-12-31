"""Consigne la correction de code faite APRES l'ecriture de PROTOCOLE_7.
python z_correction_apres_verrou7.py

Convention du projet, reprise de 6B et 6C : « toute correction apres verrou consignee avec ses
empreintes, le run d'origine conserve ».

PROTOCOLE_7.json porte le champ `code_sha256`, releve au moment du verrou. La correction de
l'incident des verrous (voir sorties\\INCIDENT_VERROUS_7.json) a modifie `commun7.py` apres coup :
`verrou()` et `verifier()` y sont redefinies pour viser les verrous de l'etape 7. Le fichier ne
correspond donc plus a son empreinte dans le protocole, et ce script le dit plutot que de le taire.

CE QUI COMPTE : `modeles7.py`, qui porte tout le regime, n'a PAS ete touche. Son empreinte est
verifiee ici contre `derivation_du_code` du protocole et contre DERIVATION_MODELES_7.json. La
correction ne touche que le routage des verrous, et aucun entrainement n'avait eu lieu quand elle a
ete faite.

Sortie : verrous\\CORRECTIONS_APRES_VERROU_7.json
"""
from commun7 import *

if __name__ == '__main__':
    p = verifier('PROTOCOLE_7')
    avant = p['code_sha256']
    maintenant_ = {f.name: sha(f) for f in sorted((O / 'code').glob('*.py'))}

    changes = [n for n in avant if n in maintenant_ and avant[n] != maintenant_[n]]
    neufs = [n for n in maintenant_ if n not in avant]
    disparus = [n for n in avant if n not in maintenant_]

    # le regime n a pas bouge : modeles7.py est intact
    d = lire(S / 'DERIVATION_MODELES_7.json')
    h = sha(O / 'code' / 'modeles7.py')
    regime = dict(modeles7_sha256=h,
                  egal_a_la_derivation=h == d['sha256_destination'],
                  egal_au_protocole=h == p['derivation_du_code'],
                  egal_au_code_sha256_du_protocole=avant.get('modeles7.py') == h)
    assert all(regime[k] for k in ('egal_a_la_derivation', 'egal_au_protocole')), \
        'modeles7.py a change : le regime ne serait plus celui du verrou'

    print('fichiers modifies apres le verrou :', changes)
    print('fichiers ajoutes apres le verrou  :', neufs)
    print('fichiers disparus                 :', disparus)
    print()
    for k, v in regime.items():
        print(f'  {k:34s} {v}')

    f = V / 'CORRECTIONS_APRES_VERROU_7.json'
    anc = lire(f) if f.exists() else {'corrections': []}
    c = dict(quand=maintenant(),
             motif='correction de l incident des verrous : verrou() et verifier() redefinies dans '
                   'commun7.py pour viser V, les quatre verrous ayant ete ecrits dans le dossier de '
                   '6C au premier passage (sorties\\INCIDENT_VERROUS_7.json)',
             au_moment_de_la_correction='aucun entrainement n avait eu lieu ; la campagne du bras '
                                        'Pin a ete lancee apres',
             fichiers_modifies={n: dict(avant=avant[n], apres=maintenant_[n]) for n in changes},
             fichiers_ajoutes={n: maintenant_[n] for n in neufs},
             fichiers_disparus=disparus,
             regime_intact=regime)
    ecrire(f, dict(etape=7, protocole_sha256=sha(V / 'PROTOCOLE_7.json'),
                   corrections=anc['corrections'] + [c]))
    (V / 'CORRECTIONS_APRES_VERROU_7.sha256').write_text(sha(f))
    print()
    print('consigne dans verrous\\CORRECTIONS_APRES_VERROU_7.json', sha(f)[:16])
