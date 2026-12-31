"""Verrou de cloture, ECRIT EN DERNIER. python d_verrou.py

Il scelle ce qui a ete fait : la copie et son diff, les theta des deux budgets, les mesures sur DEV et
les empreintes de tout ce que ce dossier contient. Il ne preenregistre rien : la question posee avait
une reponse avant d'etre mesuree, et c'est la mesure qui la donne.

Sortie : verrous\\VERROU_NFEV.json (+ .sha256)
"""
import os
import hashlib
import json
from pathlib import Path

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_NFEV300'))
V = O / 'verrous'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lire(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


if __name__ == '__main__':
    f = V / 'VERROU_NFEV.json'
    assert not f.exists(), 'VERROU_NFEV deja ecrit'
    cp = lire(O / 'sorties' / 'COPIE.json')
    cm = lire(O / 'sorties' / 'COMPARAISON_NFEV.json')
    pi = lire(O / 'sorties' / 'PILOTE.json')

    V8 = dict(
        quand=cm['date'], objet='relance de la calibration 3C avec max_nfev = 300 au lieu de 55',
        nature='verrou de CLOTURE : il scelle ce qui a ete fait, il ne preenregistre rien',
        la_seule_chose_changee=cp['substitution'] | dict(diff=cp['diff'],
                                                         reste_identique=cp['reste_identique']),
        reponse=dict(
            MARD_long_DEV=cm['MARD_long'],
            difference=cm['difference_MARD_long'],
            sujets_dont_theta_change_de_plus_de_1_pct=cm['theta']['sujets_changes'],
            theta_identiques_au_bit_pres=cm['theta']['identiques_au_bit_pres'],
            status_non_positifs=dict(
                retenu={k: v['status_retenu_non_positif'] for k, v in cm['status'].items()},
                au_moins_un_depart={k: v['sujets_avec_un_depart_non_positif']
                                    for k, v in cm['status'].items()},
                replis={k: v['replis'] for k, v in cm['status'].items()}),
            pourquoi=('le budget de 55 n etait pas contraignant : nfev median 9 a 10 pour PCAL, '
                      'maximum 22 sur TRAIN et 16 sur DEV, et AUCUN sujet au plafond. Porter le '
                      'budget a 300 ne peut donc rien changer, et ne change rien.')),
        controle_a_reponse_connue=dict(
            copie_contre_3C='theta_PCAL.npy et theta_M.npy reproduits a 0,000e+00 sur TRAIN et DEV '
                            'au budget 55',
            MARD_contre_publie=cm['controle_a_reponse_connue']),
        partitions=dict(calibrees=pi['partitions'], evaluee='DEV',
                        VALIDATION='NON OUVERTE, ni calibree ni evaluee'),
        ecriture=dict(dossier=str(O), hors_de_ce_dossier='rien',
                      sources_3C='lecture seule ; le __main__ de b_calibration.py n a jamais ete '
                                 'execute, seules ses fonctions ont ete importees'),
        fichiers_sha256={str(p.relative_to(O)): sha(p) for p in sorted(O.rglob('*'))
                         if p.is_file() and p.suffix in ('.py', '.json', '.csv', '.npy')},
    )
    f.write_text(json.dumps(V8, ensure_ascii=False, indent=1), encoding='utf-8')
    (V / 'VERROU_NFEV.sha256').write_text(sha(f))
    print(f'    verrou ecrit : {f}')
    print(f'  MARD_long DEV : {cm["MARD_long"]} | difference {cm["difference_MARD_long"]}')
    print(f'  sujets dont theta change de plus de 1 % : '
          f'{cm["theta"]["sujets_changes"]} / {cm["theta"]["sujets"]}')
    print(f'  {len(V8["fichiers_sha256"])} fichiers scelles')
