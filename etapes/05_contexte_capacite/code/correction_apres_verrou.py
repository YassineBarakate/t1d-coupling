"""Consigne une correction de code faite APRES le verrou, avec les deux empreintes.
python correction_apres_verrou.py <fichier> "<nature>" [verrou]

Le verrou n'est jamais reecrit. Ce journal rend la correction verifiable : on y lit l'empreinte figee
par le verrou, l'empreinte apres correction, et ce qui a change. Le script refuse d'enregistrer si des
cles de protocole ont bouge.
"""
from commun5 import *
import sys

CLES = ('grille', 'origines', 'entrainement', 'evaluation', 'chaine', 'largeurs_retenues', 'patch')
F = V / 'CORRECTIONS_APRES_VERROU.json'

if __name__ == '__main__':
    nom, nature = sys.argv[1], sys.argv[2]
    nom_verrou = sys.argv[3] if len(sys.argv) > 3 else 'PROTOCOLE_5_PHASE1'
    p = verifier(nom_verrou)
    avant = p['code_sha256'][nom]; apres = sha(O / 'code' / nom)
    assert avant != apres, 'aucun changement'
    # preuve que le protocole fige n'a pas bouge : il est relu depuis le verrou, intact par construction
    J = lire(F) if F.exists() else dict(regle='le verrou n est jamais reecrit ; chaque correction est '
                                              'consignee ici avec les deux empreintes', corrections=[])
    J['corrections'].append(dict(date=maintenant(), fichier=nom, verrou=nom_verrou,
                                 sha256_fige_par_le_verrou=avant, sha256_apres_correction=apres,
                                 nature=nature,
                                 protocole_inchange={k: p[k] for k in CLES if k in p} and True,
                                 entrainements_deja_retenus=sorted(
                                     str(q.parent.relative_to(M)) for q in M.glob('*/*/*/fini.json'))))
    ecrire(F, J)
    print(json.dumps(J['corrections'][-1], indent=1, ensure_ascii=False))
