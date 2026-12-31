"""VERROU_ESSAIS.json : scelle les neuf fichiers du tour des departs. python g_verrou_essais.py

IL VIENT APRES VERROU_NFEV.json ET NE LE REMPLACE PAS. VERROU_NFEV scelle les 25 fichiers de la
relance aux deux budgets ; celui-ci scelle les neuf que le tour suivant a ajoutes, quand le champ
`essais` de un_patient (b_calibration.py:78) a ete conserve. Les deux coexistent : un verrou ne se
reecrit pas, il s'ajoute.

Le script verifie d'abord que VERROU_NFEV est intact, et refuse d'ecrire si un des neuf fichiers
manque. Il ne recalcule aucun resultat : il ne fait que relever des empreintes.

Sortie : verrous\\VERROU_ESSAIS.json (+ .sha256)
"""
import os
import hashlib
import json
from pathlib import Path

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_NFEV300'))
V = O / 'verrous'

NEUF = (
    'donnees_privees/essais_TRAIN_nfev55.npz',
    'donnees_privees/essais_TRAIN_nfev300.npz',
    'donnees_privees/essais_DEV_nfev55.npz',
    'donnees_privees/essais_DEV_nfev300.npz',
    'ACCORD_DEPARTS.csv',
    'sorties/ACCORD_DEPARTS.json',
    'sorties/ESSAIS.json',
    'code/e_essais.py',
    'code/f_accord.py',
)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lire(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


if __name__ == '__main__':
    f = V / 'VERROU_ESSAIS.json'
    assert not f.exists(), 'VERROU_ESSAIS deja ecrit : un verrou ne se reecrit pas'

    # --- VERROU_NFEV doit etre intact, et il n est pas touche
    vn = V / 'VERROU_NFEV.json'
    h_attendu = (V / 'VERROU_NFEV.sha256').read_text().strip()
    h_lu = sha(vn)
    assert h_lu == h_attendu, 'VERROU_NFEV a ete modifie depuis sa pose'
    nfev = lire(vn)
    print(f'  VERROU_NFEV intact : True  ({h_lu[:16]}, {len(nfev["fichiers_sha256"])} fichiers)')

    manquants = [n for n in NEUF if not (O / n).exists()]
    assert not manquants, f'fichiers absents : {manquants}'

    # --- les neuf, et rien d autre
    emp = {n: dict(sha256=sha(O / n), octets=(O / n).stat().st_size) for n in NEUF}
    deja = [n for n in NEUF if n.replace('/', '\\') in nfev['fichiers_sha256']]
    print(f'  neuf fichiers releves | deja scelles par VERROU_NFEV : {deja or "aucun"}')

    es = lire(O / 'sorties' / 'ESSAIS.json')
    ac = lire(O / 'sorties' / 'ACCORD_DEPARTS.json')
    V2 = dict(
        quand=ac['date'],
        objet='scelle les neuf fichiers produits en conservant le champ `essais` de un_patient',
        nature='verrou de CLOTURE ; il ne preenregistre rien',
        rapport_a_VERROU_NFEV=dict(
            vient_apres=True, remplace=False,
            VERROU_NFEV_sha256=h_lu,
            VERROU_NFEV_fichiers=len(nfev['fichiers_sha256']),
            VERROU_NFEV_intact_a_la_pose=True,
            regle='un verrou ne se reecrit pas, il s ajoute ; les deux coexistent et couvrent des '
                  'fichiers disjoints'),
        fichiers=emp,
        nombre=len(emp),
        deja_scelles_ailleurs=deja,
        ce_qu_ils_contiennent=dict(
            essais_npz=es['contenu'],
            regle_du_retenu=es['regle_du_retenu'],
            definitions_de_l_accord=ac['definitions'],
            seuil_accord=ac['seuil_accord']),
        resultats_scelles={k: dict(accord_1pct_pct=v['accord_1pct_pct'],
                                   ecart_median=v['ecart_entre_departs']['mediane'],
                                   ecart_max=v['ecart_entre_departs']['maximum'],
                                   retenu_pas_le_depart_1_pct=v['retenu_pas_le_depart_1_pct'],
                                   cout_best_vs_pire_median=v['cout_ecart_relatif_best_vs_pire']
                                   ['mediane'])
                           for k, v in ac['resultats'].items()},
        partitions=dict(calibrees=es['partitions'], VALIDATION='NON OUVERTE'),
        scelleur=dict(fichier='code/g_verrou_essais.py', sha256=sha(Path(__file__)),
                      note='le producteur du verrou, trace a part : il ne figure pas parmi les neuf'),
    )
    f.write_text(json.dumps(V2, ensure_ascii=False, indent=1), encoding='utf-8')
    (V / 'VERROU_ESSAIS.sha256').write_text(sha(f))
    print(f'    verrou ecrit : {f}')
    for n in NEUF:
        print(f'      {emp[n]["sha256"][:16]}  {emp[n]["octets"]:>8d}  {n}')
    print(f'  VERROU_NFEV apres ecriture : {sha(vn) == h_attendu} (inchange)')
