"""Recense les scripts de 6B qui ne figurent pas dans le verrou, avec leur empreinte.

python i_hors_verrou6b.py

Un script ecrit APRES le preenregistrement ne peut pas y etre enregistre : le verrou n est jamais
reecrit. Il est donc recense ici, pour que son empreinte soit figee et que l on puisse verifier plus
tard qu il n a pas change. Aucun de ces scripts ne participe au verdict : ils relisent les sorties
des scripts verrouilles, ou ne servent qu a la tracabilite.
"""
from commun6b import *

HORS = {
    'a_verrou_6b.py': 'ecrit PROTOCOLE_6B.json, donc anterieur au verrou et non verrouillable par lui',
    'correction_apres_verrou6b.py': 'tient le journal CORRECTIONS_APRES_VERROU_6B.json',
    'h_chiffres6b.py': 'relit les sorties et imprime chaque chiffre cite par le rapport, avec sa '
                       'source ; ne calcule rien',
    'i_hors_verrou6b.py': 'ce recensement lui-meme',
}

if __name__ == '__main__':
    p = verifier_6b('PROTOCOLE_6B')
    dedans = set(p['code_sha256'])
    L = []
    for n, motif in HORS.items():
        f = O / 'code' / n
        assert f.exists(), n
        assert n not in dedans, f'{n} est dans le verrou : il n a rien a faire ici'
        L.append(dict(fichier=n, sha256=sha(f), motif=motif))
    # Tout autre .py du dossier est une COPIE du code d une etape anterieure, placee ici pour que les
    # imports se fassent depuis 6B et jamais depuis le dossier d origine. Son empreinte est comparee
    # a celle de l original, qui reste en lecture seule.
    copies = []
    for x in sorted((O / 'code').glob('*.py')):
        if x.name in dedans or x.name in HORS:
            continue
        src = E6 / 'code' / x.name
        copies.append(dict(fichier=x.name, sha256=sha(x),
                           origine=str(src) if src.exists() else 'inconnue',
                           identique_a_l_origine=bool(src.exists() and sha(src) == sha(x))))
    j = dict(date=maintenant(), etape='6B', verrou='PROTOCOLE_6B',
             regle='un script ecrit apres le verrou ne peut y etre enregistre ; son empreinte est '
                   'figee ici et verifiee ensuite',
             scripts=L, dans_le_verrou=sorted(dedans), copies_d_etapes_anterieures=copies)
    f = V / 'CODE_HORS_VERROU_6B.json'
    ecrire(f, j)
    (V / 'CODE_HORS_VERROU_6B.sha256').write_text(sha(f))
    print(json.dumps(j, ensure_ascii=False, indent=1))
