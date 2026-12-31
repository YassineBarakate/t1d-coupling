"""Correction d'un incident : les verrous de l'etape 7 ont ete ecrits hors du dossier de l'etape.
python z_incident_verrous7.py

CE QUI S'EST PASSE. `verrou()` et `verifier()` sont definies dans `commun6c` et se referment sur le
`V` de CE module-la, c'est-a-dire T1D_V6_ETAPE_6C\\verrous. `commun7` redefinit `V` pour viser les
verrous de l'etape 7, mais cela ne change pas ce que les deux fonctions importees voient. Le premier
passage de `e_verrous7.py` a donc ecrit GRAINES_7, CONTRASTES_PREVUS_7, CAPACITE_7 et PROTOCOLE_7,
avec leurs .sha256, dans le dossier de 6C.

C'est une ecriture hors du dossier dedie a l'etape, contraire aux regles d'integrite du mandat.

DEGATS : aucun. `verrou()` refuse d'ecraser un fichier existant, donc aucun verrou de 6C n'a pu etre
remplace ; les empreintes de PROTOCOLE_6C.json et VERROU_6C.json sont revrifiees ci-dessous contre
celles consignees en 6C.

CORRECTION : les huit fichiers sont deplaces vers T1D_V6_ETAPE_7\\verrous, leurs empreintes
revrifiees apres deplacement, et `verrou()` / `verifier()` sont redefinies dans `commun7` pour viser
`V` explicitement.

Sortie : sorties\\INCIDENT_VERROUS_7.json
"""
from commun7 import *
import shutil

NOMS = ('GRAINES_7', 'CONTRASTES_PREVUS_7', 'CAPACITE_7', 'PROTOCOLE_7')
ATTENDU_6C = {'PROTOCOLE_6C': '332b1bae0ae58f25d0851a2e0d0466a1d339c0647b865734a2e26d46c6838351',
              'VERROU_6C': 'f6889ce8e6ba8ea868aca5b2f73ded6cd23603b9c2e3a018df191f2a02eb79e5'}

if __name__ == '__main__':
    V6 = O6C / 'verrous'
    dep = []
    for n in NOMS:
        for ext in ('json', 'sha256'):
            a = V6 / f'{n}.{ext}'; b = V / f'{n}.{ext}'
            if not a.exists():
                print(f'  {a.name} deja deplace'); continue
            assert not b.exists(), f'{b} existe deja : ne pas ecraser'
            h = sha(a)
            shutil.move(str(a), str(b))
            assert sha(b) == h, 'fichier altere par le deplacement'
            dep.append(dict(nom=f'{n}.{ext}', de=str(a), vers=str(b), sha256=h))
    print(f'fichiers deplaces : {len(dep)}')
    for n in NOMS:
        h = sha(V / f'{n}.json')
        assert h == (V / f'{n}.sha256').read_text().strip(), f'{n} incoherent apres deplacement'
        print(f'  {n:22s} {h[:16]}  coherent sous les verrous de l etape 7')

    # --- les verrous de 6C sont-ils intacts ? --------------------------------------------------
    intact = {}
    for n, s in ATTENDU_6C.items():
        h = sha(V6 / f'{n}.json'); intact[n] = dict(sha256=h, attendu=s, intact=h == s)
        print(f'  {n:22s} {h[:16]}  intact : {h == s}')
    reste = sorted(p.name for p in V6.iterdir())
    print('  verrous de 6C restants :', reste)

    ecrire(S / 'INCIDENT_VERROUS_7.json', dict(
        quand=maintenant(),
        incident='les quatre verrous de l etape 7 ont ete ecrits dans T1D_V6_ETAPE_6C\\verrous au '
                 'lieu de T1D_V6_ETAPE_7\\verrous',
        cause='verrou() et verifier() sont definies dans commun6c et se referment sur le V de ce '
              'module ; redefinir V dans commun7 ne change pas ce qu elles voient',
        portee='ecriture hors du dossier dedie a l etape, contraire aux regles d integrite du mandat',
        degats='aucun : verrou() refuse d ecraser, et aucun fichier de 6C n a ete modifie',
        verification_des_verrous_de_6C=intact,
        verrous_de_6C_restants=reste,
        correction='fichiers deplaces vers les verrous de l etape 7, empreintes revrifiees apres '
                   'deplacement ; verrou() et verifier() redefinies dans commun7 pour viser V',
        fichiers_deplaces=dep,
        detecte_par='f_campagne7.py, qui a refuse de demarrer faute de trouver GRAINES_7.json'))
    print()
    print('consigne dans sorties\\INCIDENT_VERROUS_7.json')
