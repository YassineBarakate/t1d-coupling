"""Consigne une correction de code faite APRES le verrou 6B, avec les deux empreintes.
python correction_apres_verrou6b.py <fichier> "<nature>"

Le verrou n'est jamais reecrit. Ce journal rend la correction verifiable : on y lit l'empreinte figee
par le verrou, l'empreinte apres correction, ce qui a change, et les calibrations deja ecrites a cet
instant.
"""
from commun6b import *
import sys

F = V / 'CORRECTIONS_APRES_VERROU_6B.json'

if __name__ == '__main__':
    nom, nature = sys.argv[1], sys.argv[2]
    p = verifier_6b('PROTOCOLE_6B')
    avant = p['code_sha256'][nom]; apres = sha(O / 'code' / nom)
    assert avant != apres, 'aucun changement'
    J = lire(F) if F.exists() else dict(regle='le verrou n est jamais reecrit ; chaque correction est '
                                              'consignee ici avec les deux empreintes', corrections=[])
    J['corrections'].append(dict(date=maintenant(), fichier=nom, verrou='PROTOCOLE_6B',
                                 sha256_fige_par_le_verrou=avant, sha256_apres_correction=apres,
                                 nature=nature,
                                 calibrations_deja_ecrites=sorted(
                                     str(q.relative_to(D)) for q in D.glob('*/*/theta_SGFIXE.npy'))))
    ecrire(F, J)
    print(json.dumps(J['corrections'][-1], ensure_ascii=False, indent=1))
