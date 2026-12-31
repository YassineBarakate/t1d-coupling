"""Chemins, constantes et outils de l'etape 7B. L'etape 7B N'ECRIT QUE sous T1D_V6_ETAPE_7B.

Reprend `commun6c` sans rien changer au regime, et ne deplace que les racines d'ECRITURE. Sont
ouverts en LECTURE SEULE : 3A, 3B, 3C, l'etape 5 (series preparees, normes), 6B, 6C (les 36 reseaux
geles, dont les 24 de D et Pcal que l'etape 7B reprend tels quels), 6D, 6E, l'etape 7 et le tableau
consolide des horizons.

test.parquet, PEDAP, OhioT1DM et T1D-UOM restent scelles : aucun chemin de ce module n y mene.

VALIDATION : la garde est `garde_validation_7b`. Elle refuse toute lecture des tableaux de VALIDATION
tant que verrous\\VERROU_7B.json n'existe pas. Les verrous d'ouverture de 3B, 3C, de l'etape 5, de 6C
et de l'etape 7 ne valent PAS ouverture ici. Ce sera la SIXIEME ouverture de VALIDATION du projet.

LE BRAS Pcal0, en un paragraphe. C'est Pcal a l'identique sur TOUT sauf lambda, qui vaut 0 : meme
couplage multiplicatif Gp = prior * exp(1,2*tanh z) borne dans [0,30119 ; 3,32012], meme tete
(h = 128, 24 sorties, produit applique au prior), meme prior de 3C, meme theta, meme operateur
capteur, meme encodeur a 94 336 parametres, et 108 696 parametres au total. lambda n'est pas un
parametre : il n'apparait que dans `perte()` et dans `(ob + LAM[bras] * ph).backward()`. Le bras
tranche donc l'ambiguite du §8 de l'etape 7 en ne changeant QU'UNE des deux choses que l'etape 7
avait changees ensemble.

LES VERROUS VONT ICI, ET C'EST VERIFIE. `verrou()` et `verifier()` sont definies dans commun6c et se
referment sur le `V` de CE module-la : a l'etape 7, redefinir `V` n'avait pas suffi et les quatre
verrous etaient partis dans T1D_V6_ETAPE_6C\\verrous. Elles sont donc redefinies ci-dessous pour
viser V explicitement, elles impriment le chemin absolu de ce qu'elles ecrivent, et
`verrous_bien_places()` verifie qu'aucun fichier *_7B.* ne se trouve ailleurs.
"""
import os
from commun6c import *
from commun6c import O as O6C, V as V6C, S as S6C, M as M6C, P as P6C

E6D = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6D'))              # lecture seule
E6E = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6E'))              # lecture seule
E7 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_7'))                # lecture seule
TAB = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_TABLEAU_HORIZONS'))      # lecture seule

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_7B'))
V = O / 'verrous'; S = O / 'sorties'; M = O / 'modeles'; P = O / 'donnees_privees'
for _d in (V, S, M, P, O / 'code'):
    _d.mkdir(parents=True, exist_ok=True)


# --- verrous : REDEFINIS pour viser le V de l'etape 7B ------------------------------------------
def verrou(nom, x, bavard=True):
    f = V / f'{nom}.json'
    assert not f.exists(), f'{nom} deja verrouille'
    ecrire(f, x); (V / f'{nom}.sha256').write_text(sha(f))
    if bavard:
        print(f'    verrou ecrit : {f}')          # chemin ABSOLU, pour que l incident de 7 se voie
    return sha(f)


def verifier(nom, racine=None):
    r = Path(racine) if racine is not None else V
    f = r / f'{nom}.json'
    assert sha(f) == (r / f'{nom}.sha256').read_text().strip(), f'{nom} modifie'
    return lire(f)


def verrous_bien_places():
    """Aucun fichier *_7B.* ne doit se trouver hors de V. Leve si l'incident de l'etape 7 se repete."""
    dehors = []
    for racine in (O6C, E7, Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3B')),
                   Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C')), E5, E6B, E6D, E6E, TAB):
        if racine.exists():
            dehors += [str(f) for f in racine.rglob('*_7B.*')]
    assert not dehors, f'fichiers de l etape 7B hors de son dossier : {dehors}'
    ici = sorted(f.name for f in V.glob('*'))
    return dict(hors_du_dossier=dehors, dans_les_verrous_de_7B=ici)


BRAS = ('D', 'Pcal', 'Pord', 'Pcal0')
BRAS_EVALUES = ('D', 'Pcal', 'Pcal0')        # Pord n'est pas un bras de cette etape, mais le module
#                                              derive garde sa cle pour rester superposable a 6C
GRAINES = (149, 263, 397, 541, 659, 787, 101, 647, 673, 727, 829, 983)   # ordre du verrou de 6C

# --- criteres preenregistres, arretes avec le mandant avant tout entrainement -------------------
MARGE_NI = 1.1375        # % : la MEME marge qu'a l'etape 7, pour que les deux soient comparables
COUPES_PLACEBO = 462     # 6 contre 6, comme en 6C et a l'etape 7

# Exces de Pcal sur D, en points de MARD sur 60-90-120, moyennes a 12 graines. Verifies aux neuf
# decimales contre RESULTATS_7.csv et VALIDATION_7.csv par code\\a_controle7b.py. Ce sont les
# DENOMINATEURS CONSTANTS de la formule de partage du §4 du mandat.
EXCES = {'DEV': 20.792250618 - 20.329747368, 'VALIDATION': 21.209254671 - 20.651975918}

# Les quatre lectures du §5, REECRIT par le mandant le 2026-12-27 : elles dependent de LA PART DE
# LAMBDA SEULE, et la non-inferiorite est rapportee separement, jamais comme condition d'une lecture.
SEUILS_LECTURE = dict(A=(None, .25), C=(.25, .75), B=(.75, None))


def lecture_du_partage(part_lambda):
    """A / C / B / D, par la part de lambda seule. Ecrite AVANT tout calcul de contraste."""
    if part_lambda < 0 or part_lambda > 1:
        return 'D'
    if part_lambda < .25:
        return 'A'
    if part_lambda <= .75:
        return 'C'
    return 'B'


def theta(bras, part):
    """Le fichier de parametres par sujet que le bras utilise. Pcal0 emploie le MEME que Pcal :
    le theta_PCAL.npy de 3C, au fichier pres. C'est la definition du bras."""
    if bras in ('D', 'Pcal', 'Pcal0'):
        return C3 / 'donnees_privees' / f'{part}_CAL' / 'theta_PCAL.npy'
    if bras == 'Pord':
        return E6B / 'donnees_privees' / POIDS_ORDRE / f'{part}_CAL' / 'theta_SGFIXE.npy'
    raise ValueError(bras)


def garde_validation_7b(part):
    """VALIDATION reste fermee tant que VERROU_7B.json n'existe pas sous les verrous de l'etape 7B."""
    if part == 'VALIDATION' and not (V / 'VERROU_7B.json').exists():
        raise ValidationFermee(
            'VALIDATION est fermee pour l etape 7B : elle ne s ouvre qu une fois, apres le gel des '
            'empreintes consigne dans verrous\\VERROU_7B.json. Ce sera la sixieme ouverture du projet.')
