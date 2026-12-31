"""Fabrique la copie du calibrateur 3C avec UNE SEULE ligne changee. python a_copie.py

Le mandat : « relance la calibration 3C a l'identique, en changeant UNE SEULE chose : max_nfev passe
de 55 a 300 ». La copie n'est donc pas recopiee a la main : elle est GENEREE par substitution, et le
script verifie que la substitution est unique et que rien d'autre n'a bouge, ligne par ligne.

L'original de 3C n'est ouvert qu'en LECTURE. Tout ce qui est ecrit l'est sous T1D_V6_NFEV300.

Sortie : code\\b_calibration_nfev.py, sorties\\COPIE.json
"""
import os
import difflib
import hashlib
import json
from pathlib import Path

SRC = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C', 'code', 'b_calibration.py'))
O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_NFEV300'))
DST = O / 'code' / 'b_calibration_nfev.py'
AVANT = 'max_nfev=55'
APRES = 'max_nfev=NFEV'
# NFEV est injecte juste apres la ligne « K = core.K », pour ne rien deplacer d'autre.
ANCRE = 'K = core.K'
AJOUT = 'NFEV = 55                       # SEULE chose que ce dossier fait varier : 55 puis 300\n'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if __name__ == '__main__':
    for d in ('code', 'sorties', 'verrous', 'donnees_privees'):
        (O / d).mkdir(parents=True, exist_ok=True)
    src = SRC.read_text(encoding='utf-8')
    n = src.count(AVANT)
    assert n == 1, f'« {AVANT} » apparait {n} fois dans l original, pas une seule'
    assert src.count(ANCRE) == 1, f'l ancre « {ANCRE} » n est pas unique'

    dst = src.replace(AVANT, APRES).replace(ANCRE + '\n', ANCRE + '\n' + AJOUT)
    DST.write_text(dst, encoding='utf-8')

    # --- le diff, pour que « une seule chose » soit verifiable et non affirmee
    a = src.splitlines(); b = dst.splitlines()
    diff = [l for l in difflib.unified_diff(a, b, 'original', 'copie', n=0, lineterm='')]
    changees = [l for l in diff if (l.startswith('-') or l.startswith('+'))
                and not l.startswith(('---', '+++'))]
    print(f'original : {SRC}  ({len(a)} lignes, sha {sha(SRC)[:16]})')
    print(f'copie    : {DST}  ({len(b)} lignes, sha {sha(DST)[:16]})')
    print(f'\ndifferences ({len(changees)} lignes) :')
    for l in diff:
        print('   ' + l)
    # une ligne retiree (max_nfev=55), deux ajoutees (max_nfev=NFEV et la definition de NFEV)
    assert len([l for l in changees if l.startswith('-')]) == 1, 'plus d une ligne retiree'
    assert len([l for l in changees if l.startswith('+')]) == 2, 'plus de deux lignes ajoutees'

    # --- et la preuve que le reste est identique : le fichier prive de ces lignes doit coincider
    sans = [l for l in b if l != AJOUT.rstrip('\n') and APRES not in l]
    ref = [l for l in a if AVANT not in l]
    assert sans == ref, 'le corps du fichier differe ailleurs que sur la ligne de max_nfev'
    print('\nle reste du fichier est identique ligne pour ligne : True')

    (O / 'sorties' / 'COPIE.json').write_text(json.dumps(dict(
        original=str(SRC), original_sha256=sha(SRC), original_lignes=len(a),
        copie=str(DST), copie_sha256=sha(DST), copie_lignes=len(b),
        substitution=dict(avant=AVANT, apres=APRES, occurrences_dans_l_original=n),
        ajout=dict(ligne=AJOUT.strip(), apres_l_ancre=ANCRE),
        diff=changees,
        reste_identique=True,
        regle='la copie est GENEREE par substitution, jamais saisie a la main ; le script echoue si '
              'la substitution n est pas unique ou si le corps differe ailleurs'),
        ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\necrit : {O / "sorties" / "COPIE.json"}')
