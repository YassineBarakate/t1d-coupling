"""Derive modeles7.py de modeles6c.py par substitutions textuelles explicites.
python b_deriver_modeles7.py

Le mandat exige que le regime soit celui de l'etape 5, inchange, et que « rien d'autre que le
couplage » ne change. Plutot que de reecrire l'encodeur, l'optimiseur et la perte — ou la moindre
faute ferait une deviation silencieuse — le module de l'etape 7 est DERIVE de celui de 6C, lui-meme
derive de celui de l'etape 5, par un nombre fini de substitutions verifiees une a une. Le script
imprime le diff : toute ligne non prevue est une erreur.

Les substitutions, et elles seules :
  1. le module commun, pour que la racine d'ecriture soit l'etape 7 ;
  2. le bras Pin, a lambda = 0 (le §2.1 du mandat : un couplage informatif qui garderait une penalite
     de residu reintroduirait la contrainte par la perte) ;
  3. la tete de Pin, qui est CELLE DE D au caractere pres : h = round(63*w/24) = 168 et 7 sorties ;
  4. la sortie de Pin, qui est CELLE DE D : g0 * exp(1,2*tanh(dec(...))), sans facteur applique au
     prior et sans second retour pour le residu physique ;
  5. les 25 colonnes de contexte du bras Pin, ajoutees a la fin de Jeu.__init__ ;
  6. la garde de VALIDATION, qui devient celle de l'etape 7.
Rien d'autre. En particulier : encodeur, perte de Huber, poids WT, horizons, optimiseur,
planificateur cosinus, budget de 25 epoques, taux lu dans TAUX_LOCK, lot de 2 048, selection
d'epoque sur DEV et reprise par epoque sont intouches.

Consequence des substitutions 3 et 4, et c'est l'argument de l'etape : avec des poids nuls sur les
25 nouvelles colonnes, Pin est D au bit pres — meme classe de fonctions, meme paterisation, meme
tete. Le contraste Pin contre D isole donc le couplage, ce que le contraste Pcal contre D de 6C ne
faisait pas, puisque Pcal a une tete differente (h = 128, 24 sorties, produit sur le prior).

Sortie : code\\modeles7.py, sorties\\DERIVATION_MODELES_7.json
"""
from commun7 import *
import difflib, shutil

SRC = O6C / 'code' / 'modeles6c.py'
DST = O / 'code' / 'modeles7.py'

ENTETE = '''"""Bras D, Pcal et Pin. DERIVE de 6C par code\\\\b_deriver_modeles7.py : ne pas editer a la main.

Six substitutions sur modeles6c.py, et six seulement : le module commun (racine d'ecriture 7), le
bras Pin a lambda = 0, sa tete qui est celle de D, sa sortie qui est celle de D, les 25 colonnes de
contexte qui portent le prior, et la garde de VALIDATION. Tout le reste — encodeur, tete de D et de
Pcal, perte, horizons, optimiseur, planificateur, budget, taux, lot, selection d'epoque et reprise —
est celui de l'etape 5, au caractere pres, par l'intermediaire de 6C.
"""
'''

SUBS = [
    # 1. module commun
    ('from commun6c import *',
     'from commun7 import *'),
    # 2. bras Pin, lambda = 0 comme D
    ("LAM = {'D': 0., 'Pcal': .003, 'Pord': .003}       # Pord au MEME lambda que Pcal",
     "LAM = {'D': 0., 'Pcal': .003, 'Pord': .003, 'Pin': 0.}   # Pin : couplage informatif, donc\n"
     "#                                                          AUCUN terme physique dans la perte"),
    ("BRAS = ('D', 'Pcal', 'Pord')",
     "BRAS = ('D', 'Pcal', 'Pin')                       # Pord n est pas un bras de l etape 7"),
    # 3. tete de Pin = tete de D
    ("        h = round((63 if bras == 'D' else 48) * w / 24); n = 7 if bras == 'D' else 24",
     "        tete_de_D = bras in ('D', 'Pin')           # Pin reprend la tete de D au caractere pres\n"
     "        h = round((63 if tete_de_D else 48) * w / 24); n = 7 if tete_de_D else 24"),
    # 4. sortie de Pin = sortie de D
    ("        if s.bras == 'D':\n            return g0[:, None] * a, None",
     "        if s.bras in ('D', 'Pin'):\n            return g0[:, None] * a, None"),
    # 5. les 25 colonnes de contexte du bras Pin
    ("        assert bool((s.prior > 0).all() & torch.isfinite(s.prior).all())\n"
     "        s.ech = t(np.maximum(.25, np.array(N['echelle_horizon'])[[0, 2, 3, 4, 6]]))",
     "        assert bool((s.prior > 0).all() & torch.isfinite(s.prior).all())\n"
     "        if bras == 'Pin':\n"
     "            # COUPLAGE INFORMATIF : le prior n entre que par le contexte scalaire. 24 mouvements\n"
     "            # du prior nu dans l espace capteur, (prior @ A + g0*rho)_j - g0 pour j = 1..24, plus\n"
     "            # gp0 - g0, le seul des huit etats a l origine qui n entrait pas deja. Normalisation\n"
     "            # par NORMES_PIN.json, apprise sur TRAIN seulement avant tout entrainement.\n"
     "            Ac, rc = capteur()\n"
     "            nu = s.prior @ Ac + s.g0[:, None] * rc\n"
     "            brut = torch.cat([nu - s.g0[:, None], (t(gp0) - s.g0)[:, None]], 1)\n"
     "            NP = normes_pin()\n"
     "            s.c = torch.cat([s.c, (brut - t(np.array(NP['mu'], np.float32)))\n"
     "                             / t(np.array(NP['sd'], np.float32))], 1)\n"
     "        s.ech = t(np.maximum(.25, np.array(N['echelle_horizon'])[[0, 2, 3, 4, 6]]))"),
    # 6. garde de VALIDATION
    ('garde_validation_6c(part)',
     'garde_validation_7(part)'),
]

if __name__ == '__main__':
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

    # NORMES.json : reprise a l identique de 6C, qui l avait reprise de l etape 5. Aucune norme
    # n est reapprise ; le fichier est copie et son empreinte verifiee.
    src_n = S6C / 'NORMES.json'; dst_n = S / 'NORMES.json'
    shutil.copyfile(src_n, dst_n)
    assert sha(src_n) == sha(dst_n)
    assert sha(src_n) == sha(E5 / 'sorties' / 'NORMES.json'), 'les normes de 6C ne sont pas celles de 5'

    a = avant.splitlines(); b = t.splitlines()
    diff = [l for l in difflib.unified_diff(a, b, 'modeles6c.py', 'modeles7.py', n=0, lineterm='')]
    chg = [l for l in diff if l[:1] in '+-' and l[:3] not in ('+++', '---')]
    print('\n'.join(diff))
    print()
    print('lignes retirees :', sum(1 for l in chg if l[0] == '-'))
    print('lignes ajoutees :', sum(1 for l in chg if l[0] == '+'))
    print('NORMES.json reprise de 6C, empreinte', sha(dst_n)[:16])
    ecrire(S / 'DERIVATION_MODELES_7.json',
           dict(date=maintenant(), source=str(SRC), sha256_source=sha(SRC),
                destination=str(DST), sha256_destination=sha(DST),
                normes_reprises_de=str(src_n), sha256_normes=sha(dst_n),
                substitutions=[dict(vieux=v, neuf=n) for v, n in SUBS],
                lignes_retirees=sum(1 for l in chg if l[0] == '-'),
                lignes_ajoutees=sum(1 for l in chg if l[0] == '+'),
                diff=diff))
