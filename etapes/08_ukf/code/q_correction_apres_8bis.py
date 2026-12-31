"""Consigne la retouche de texte faite APRES VERROU_8BIS. python q_correction_apres_8bis.py

VERROU_8BIS scelle l'empreinte de RAPPORT_8.md. Une phrase du §18 a ete precisee apres coup : elle
disait que le verrou « liste les fichiers modifies apres VERROU_8 », sans dire qu'il n'y en a AUCUN.
Le fait est plus fort que la formulation, et il meritait d'etre ecrit. La retouche ne touche aucun
chiffre ; elle est consignee ici avec le texte avant et apres, et les deux empreintes.

C'est la regle du mandat : un verrou ne se reecrit pas, les ecarts se declarent.

Sortie : sorties\\CORRECTION_APRES_VERROU_8BIS.json
"""
from commun8 import *

RETOUCHES = [
    dict(ou='§18, note sur les deux verrous',
         avant='Un verrou ne se réécrit pas : les scripts venus ensuite sont scellés par '
               'VERROU_8BIS.json, qui liste aussi, un par un, les fichiers modifiés après VERROU_8 '
               'et ce qui a changé en eux.',
         apres='Un verrou ne se réécrit pas : VERROU_8BIS.json scelle les scripts venus ensuite et '
               'compare, fichier par fichier, l\'état du code à celui que VERROU_8 portait. '
               'Résultat : aucun des 16 fichiers scellés n\'a été modifié, 8 ont été ajoutés (les '
               'trois scripts de fabrication du rapport et les cinq de 8-bis), aucun n\'a disparu, '
               'et les 7 livrables scellés par VERROU_8 sont intacts à l\'empreinte près.',
         pourquoi='le verrou mesure qu AUCUN des 16 fichiers scelles n a ete modifie et que les 7 '
                  'livrables sont intacts ; la formulation initiale ne le disait pas, alors que '
                  'c est le fait qui compte'),
    dict(ou='§18, table des livrables',
         avant='| `code\\` | 24 scripts |',
         apres='| `sorties\\CORRECTION_APRES_VERROU_8BIS.json` | les retouches de texte faites apres '
               'le verrou |\n| `code\\` | 25 scripts |',
         pourquoi='ce script-ci, ecrit pour consigner la premiere retouche, porte le compte de 24 a '
                  '25 et ajoute son propre fichier a la liste des livrables'),
]

if __name__ == '__main__':
    for n in ('REGLAGE_PREVU_8', 'CONTRASTES_PREVUS_8', 'PROTOCOLE_8', 'VERROU_8', 'VERROU_8BIS'):
        verifier(n)
    v8b = lire(V / 'VERROU_8BIS.json')
    h_scelle = v8b['rapport_sha256']
    h_actuel = sha(O / 'RAPPORT_8.md')
    etat = v8b['etat_du_code']
    assert not etat['modifies_depuis_VERROU_8'], \
        'le texte apres correction affirme qu aucun fichier scelle n a change : ce n est plus vrai'
    assert len(etat['ajoutes_depuis_VERROU_8']) == 8, \
        f'le texte apres correction annonce 8 ajouts, le verrou en compte ' \
        f'{len(etat["ajoutes_depuis_VERROU_8"])}'
    assert all(d['intact'] for d in v8b['livrables_de_l_etape_8_intacts'].values()), \
        'le texte apres correction affirme que les livrables scelles sont intacts : ce n est plus vrai'
    n_py = len(list((O / 'code').glob('*.py')))
    assert f'| {n_py} scripts ;' in (O / 'RAPPORT_8.md').read_text(encoding='utf-8'), \
        f'le rapport n annonce pas les {n_py} scripts reellement presents'

    ecrire(S / 'CORRECTION_APRES_VERROU_8BIS.json', dict(
        quand=maintenant(),
        quoi=f'{len(RETOUCHES)} retouches de texte au §18 de RAPPORT_8.md',
        porte_sur='le texte seul : aucun chiffre, aucune table, aucun resultat',
        retouches=RETOUCHES,
        nombre_de_scripts=len(list((O / 'code').glob('*.py'))),
        rapport_sha256_au_VERROU_8BIS=h_scelle,
        rapport_sha256_apres_retouche=h_actuel,
        change=bool(h_scelle != h_actuel),
        verifie_contre_le_verrou=dict(
            fichiers_modifies=len(etat['modifies_depuis_VERROU_8']),
            fichiers_ajoutes=len(etat['ajoutes_depuis_VERROU_8']),
            fichiers_disparus=len(etat['disparus']),
            livrables_intacts=sum(1 for d in v8b['livrables_de_l_etape_8_intacts'].values()
                                  if d['intact']),
            livrables_scelles=len(v8b['livrables_de_l_etape_8_intacts']),
            source='VERROU_8BIS.etat_du_code et .livrables_de_l_etape_8_intacts'),
        regle='un verrou ne se reecrit pas ; les ecarts se declarent'))
    print(f'  rapport : {h_scelle[:16]} au verrou -> {h_actuel[:16]} apres retouche')
    print(f'  verifie contre le verrou : {len(etat["modifies_depuis_VERROU_8"])} fichiers modifies, '
          f'{len(etat["ajoutes_depuis_VERROU_8"])} ajoutes, '
          f'{sum(1 for d in v8b["livrables_de_l_etape_8_intacts"].values() if d["intact"])} / '
          f'{len(v8b["livrables_de_l_etape_8_intacts"])} livrables intacts')
    print(f'ecrit : {S / "CORRECTION_APRES_VERROU_8BIS.json"}')
