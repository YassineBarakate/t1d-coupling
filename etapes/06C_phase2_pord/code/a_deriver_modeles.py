"""Derive modeles6c.py de modeles5.py par substitutions textuelles explicites. python a_deriver_modeles.py

Le mandat exige que le regime soit celui de l'etape 5 sans aucune modification. Plutot que de
reecrire l'encodeur, l'optimiseur et la perte — ou la moindre faute ferait une deviation silencieuse —
le module de l'etape 6C est DERIVE de celui de l'etape 5 par un nombre fini de substitutions, listees
ci-dessous et verifiees une a une. Le script imprime le nombre de lignes changees : toute ligne non
prevue est une erreur.

Les substitutions, et elles seules :
  1. le module commun, pour que la racine d'ecriture soit 6C et non l'etape 5 ;
  2. le bras Pord, avec le MEME lambda que Pcal : le contraste Pord contre Pcal ne doit differer que
     par le contenu du prior, jamais par la force du couplage ;
  3. la source du prior par sujet, qui devient un argument du jeu au lieu d'etre ecrite en dur ;
  4. la garde de VALIDATION, appelee a chaque lecture de tableau.
Rien d'autre. En particulier : encodeur, tete, perte, horizons, poids, optimiseur, planificateur,
budget de 25 epoques, taux, taille de lot, selection d'epoque sur DEV et reprise sont intouches.
"""
from commun6c import *
import difflib

SRC = E5 / 'code' / 'modeles5.py'
DST = O / 'code' / 'modeles6c.py'

ENTETE = '''"""Bras D, Pcal et Pord. DERIVE de l'etape 5 par code\\\\a_deriver_modeles.py : ne pas editer a la main.

Quatre substitutions sur modeles5.py, et quatre seulement : le module commun (racine d'ecriture 6C),
l'ajout du bras Pord au MEME lambda que Pcal, la source du prior par sujet passee en argument du jeu,
et la garde de VALIDATION. Tout le reste — encodeur, tete, perte, horizons, optimiseur, planificateur,
budget, taux, lot, selection d'epoque et reprise — est celui de l'etape 5, au caractere pres.
"""
'''

SUBS = [
    # 1. module commun
    ('from commun5 import *',
     'from commun6c import *'),
    # 2. bras Pord, meme lambda que Pcal
    ("LAM = {'D': 0., 'Pcal': .003}",
     "LAM = {'D': 0., 'Pcal': .003, 'Pord': .003}       # Pord au MEME lambda que Pcal"),
    ("BRAS = ('D', 'Pcal')",
     "BRAS = ('D', 'Pcal', 'Pord')"),
    # 3. source du prior par sujet
    ("    def __init__(s, part, nt, avec_q=False, sel=None, serie_gpu=True):\n        p = pop(); N = normes()",
     "    def __init__(s, part, nt, avec_q=False, sel=None, serie_gpu=True, bras='Pcal'):\n"
     "        garde_validation_6c(part)\n        p = pop(); N = normes()"),
    ("        th = np.load(C3 / 'donnees_privees' / f'{part}_CAL' / 'theta_PCAL.npy')[s.pat]",
     "        th = np.load(theta(bras, part))[s.pat]      # 3C pour D et Pcal, 6B r=100 pour Pord"),
    # 4. garde de VALIDATION a chaque lecture de tableau
    ('    """Variables aux origines RETENUES (masque retenu.npy)."""\n    a = np.load',
     '    """Variables aux origines RETENUES (masque retenu.npy)."""\n'
     '    garde_validation_6c(part)\n    a = np.load'),
]

if __name__ == '__main__':
    t = SRC.read_text(encoding='utf-8')
    avant = t
    for vieux, neuf in SUBS:
        n = t.count(vieux)
        assert n == 1, f'{n} occurrence(s) de {vieux[:60]!r} : la substitution doit etre unique'
        t = t.replace(vieux, neuf)
    # l'en-tete d'origine (docstring de module) est remplacee par celle de 6C
    fin = avant.index('"""', avant.index('"""') + 3) + 4
    t = ENTETE + t[fin:]
    DST.write_text(t, encoding='utf-8')

    a = avant.splitlines(); b = t.splitlines()
    diff = [l for l in difflib.unified_diff(a, b, 'modeles5.py', 'modeles6c.py', n=0, lineterm='')]
    chg = [l for l in diff if l[:1] in '+-' and l[:3] not in ('+++', '---')]
    print('\n'.join(diff))
    print()
    print('lignes retirees :', sum(1 for l in chg if l[0] == '-'))
    print('lignes ajoutees :', sum(1 for l in chg if l[0] == '+'))
    ecrire(S / 'DERIVATION_MODELES.json',
           dict(date=maintenant(), source=str(SRC), sha256_source=sha(SRC),
                destination=str(DST), sha256_destination=sha(DST),
                substitutions=[dict(vieux=v, neuf=n) for v, n in SUBS],
                lignes_retirees=sum(1 for l in chg if l[0] == '-'),
                lignes_ajoutees=sum(1 for l in chg if l[0] == '+'),
                diff=diff))
