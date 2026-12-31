"""Derive modeles7b.py de modeles6c.py par substitutions textuelles explicites.
python b_deriver_modeles7b.py

Le mandat exige que Pcal0 soit « Pcal a l'identique, avec lambda = 0 ». Plutot que de reecrire quoi
que ce soit — ou la moindre faute ferait une deviation silencieuse — le module est DERIVE de celui de
6C, lui-meme derive de celui de l'etape 5, par un nombre fini de substitutions verifiees une a une.
Le script imprime le diff : toute ligne non prevue est une erreur.

QUATRE substitutions, et quatre seulement :
  1. le module commun, pour que la racine d'ecriture soit l'etape 7B ;
  2. le bras Pcal0 a lambda = 0, ajoute a LAM et a BRAS — LA SEULE DIFFERENCE DE FOND ;
  3. une assertion que le nom du bras est dans BRAS, demandee par le mandant le 2026-12-27 : les
     trois branches de Reseau testent l'egalite a 'D', donc tout nom mal orthographie recevrait
     silencieusement l'architecture de Pcal sans lever d'erreur ;
  4. la garde de VALIDATION, qui devient celle de l'etape 7B.

Rien d'autre. En particulier : encodeur, TETE DE PCAL, perte de Huber, poids WT, horizons,
optimiseur, planificateur cosinus, budget de 25 epoques, taux lu dans TAUX_LOCK, lot de 2 048,
selection d'epoque sur DEV et reprise par epoque sont intouches.

POURQUOI AUCUNE SUBSTITUTION D'ARCHITECTURE N'EST NECESSAIRE. Dans modeles6c.py, Reseau.__init__
ecrit `h = round((63 if bras == 'D' else 48) * w / 24)` et `n = 7 if bras == 'D' else 24`, et forward
teste `if s.bras == 'D'`. Les trois branches testent l'EGALITE A 'D', jamais une liste. Tout bras qui
n'est pas D recoit donc la tete de Pcal (h = 128, 24 sorties) et le couplage multiplicatif, sans
qu'une seule ligne soit touchee. Mesure avant derivation, sous modeles6c.py tel quel :
  D 110303 (h = 168, 7 sorties) | Pcal 108696 (h = 128, 24) | Pcal0 108696 (h = 128, 24),
encodeur 94 336 pour les trois. C'est le controle de capacite du §1, passe avant toute derivation.

Sortie : code\\modeles7b.py, sorties\\DERIVATION_MODELES_7B.json
"""
from commun7b import *
import difflib
import shutil

SRC = O6C / 'code' / 'modeles6c.py'
DST = O / 'code' / 'modeles7b.py'

ENTETE = '''"""Bras D, Pcal, Pord et Pcal0. DERIVE de 6C par code\\\\b_deriver_modeles7b.py : ne pas editer a la main.

Quatre substitutions sur modeles6c.py, et quatre seulement : le module commun (racine d'ecriture 7B),
le bras Pcal0 a lambda = 0, une assertion que le nom du bras est dans BRAS, et la garde de VALIDATION.
Tout le reste — encodeur, tete de D et de Pcal, perte, horizons, optimiseur, planificateur, budget,
taux, lot, selection d'epoque et reprise — est celui de l'etape 5, au caractere pres, par
l'intermediaire de 6C.

Pcal0 ne demande AUCUN changement d'architecture : les trois branches de Reseau testent l'egalite a
'D', donc tout bras qui n'est pas D recoit la tete de Pcal et le couplage multiplicatif. Pcal0 a donc
108 696 parametres, comme Pcal. lambda n'est pas un parametre.
"""
'''

SUBS = [
    # 1. module commun
    ('from commun6c import *',
     'from commun7b import *'),
    # 2. le bras Pcal0, a lambda = 0 : LA SEULE DIFFERENCE DE FOND
    ("LAM = {'D': 0., 'Pcal': .003, 'Pord': .003}       # Pord au MEME lambda que Pcal",
     "LAM = {'D': 0., 'Pcal': .003, 'Pord': .003, 'Pcal0': 0.}   # Pcal0 : Pcal a lambda = 0, et\n"
     "#                                                            RIEN D AUTRE ne change"),
    ("BRAS = ('D', 'Pcal', 'Pord')",
     "BRAS = ('D', 'Pcal', 'Pord', 'Pcal0')"),
    # 3. l assertion sur le nom du bras, demandee par le mandant
    ("        super().__init__(); s.bras = bras; s.nt = nt; s.enc = Encodeur(nt, w)",
     "        # Les trois branches ci-dessous testent l egalite a 'D' : un nom mal orthographie\n"
     "        # recevrait silencieusement l architecture de Pcal. L assertion est gratuite.\n"
     "        assert bras in BRAS, f'bras inconnu : {bras!r} (attendus : {BRAS})'\n"
     "        super().__init__(); s.bras = bras; s.nt = nt; s.enc = Encodeur(nt, w)"),
    # 4. garde de VALIDATION
    ('garde_validation_6c(part)',
     'garde_validation_7b(part)'),
]

if __name__ == '__main__':
    verrous_bien_places()
    t = SRC.read_text(encoding='utf-8')
    avant = t
    for vieux, neuf in SUBS:
        n = t.count(vieux)
        if vieux == 'garde_validation_6c(part)':
            assert n == 2, f'{n} occurrence(s) de la garde : il y en a deux (Jeu et charge)'
        else:
            assert n == 1, f'{n} occurrence(s) de {vieux[:60]!r} : la substitution doit etre unique'
        t = t.replace(vieux, neuf)
    fin = avant.index('"""', avant.index('"""') + 3) + 4
    t = ENTETE + t[fin:]
    DST.write_text(t, encoding='utf-8')

    # NORMES.json : reprise a l identique de 6C, qui l avait reprise de l etape 5. Aucune norme n est
    # reapprise ; le fichier est copie et son empreinte verifiee contre 6C ET contre l etape 5 ET
    # contre celle que l etape 7 avait reprise.
    src_n = S6C / 'NORMES.json'; dst_n = S / 'NORMES.json'
    shutil.copyfile(src_n, dst_n)
    assert sha(src_n) == sha(dst_n)
    assert sha(src_n) == sha(E5 / 'sorties' / 'NORMES.json'), 'les normes de 6C ne sont pas celles de 5'
    assert sha(src_n) == sha(E7 / 'sorties' / 'NORMES.json'), 'les normes de 7 ne sont pas celles de 6C'

    a = avant.splitlines(); b = t.splitlines()
    diff = [l for l in difflib.unified_diff(a, b, 'modeles6c.py', 'modeles7b.py', n=0, lineterm='')]
    chg = [l for l in diff if l[:1] in '+-' and l[:3] not in ('+++', '---')]
    print('\n'.join(diff))
    print()
    print('lignes retirees :', sum(1 for l in chg if l[0] == '-'))
    print('lignes ajoutees :', sum(1 for l in chg if l[0] == '+'))
    print('NORMES.json reprise de 6C, empreinte', sha(dst_n)[:16],
          '— identique a celles de l etape 5 et de l etape 7')
    ecrire(S / 'DERIVATION_MODELES_7B.json',
           dict(date=maintenant(), source=str(SRC), sha256_source=sha(SRC),
                destination=str(DST), sha256_destination=sha(DST),
                normes_reprises_de=str(src_n), sha256_normes=sha(dst_n),
                substitutions=[dict(vieux=v, neuf=n) for v, n in SUBS],
                lignes_retirees=sum(1 for l in chg if l[0] == '-'),
                lignes_ajoutees=sum(1 for l in chg if l[0] == '+'),
                aucune_substitution_d_architecture=
                "les trois branches de Reseau testent l egalite a 'D', donc Pcal0 recoit la tete de "
                "Pcal sans qu une ligne soit touchee ; mesure avant derivation : Pcal0 108696 "
                "parametres, h = 128, 24 sorties, encodeur 94336, identique a Pcal",
                diff=diff))
