"""Chemins, constantes et outils de l'etape 7. L'etape 7 N'ECRIT QUE sous T1D_V6_ETAPE_7.

Reprend `commun6c` sans rien changer au regime, et ne deplace que les racines d'ECRITURE. Sont
ouverts en LECTURE SEULE : 3A, 3B, 3C, l'etape 5 (series preparees, normes), 6B, 6C (les 36 reseaux
geles, dont les 24 de D et Pcal que l'etape 7 reprend tels quels), 6D et 6E.

test.parquet, PEDAP, OhioT1DM et T1D-UOM restent scelles : aucun chemin de ce module n y mene.

VALIDATION : la garde est `garde_validation_7`. Elle refuse toute lecture des tableaux de VALIDATION
tant que verrous\\VERROU_7.json n'existe pas. Les verrous d'ouverture de 3B, 3C, de l'etape 5 et de
6C ne valent PAS ouverture ici.

LE BRAS Pin, en un paragraphe. Couplage informatif : la sortie du reseau EST la prevision, la tete
est celle de D au caractere pres, lambda vaut 0, et le prior n'entre que comme 25 colonnes de
contexte scalaire — 24 mouvements du prior nu dans l'espace capteur, `(prior @ A + g0*rho)_j - g0`
pour j = 1..24, plus `gp0 - g0`. Avec des poids nuls sur ces 25 colonnes, Pin est D au bit pres.
Les six etats de cascade entrent deja, pour les trois bras, depuis 3B (c_series.variables, ligne 137,
`c += list((Z / SS).T)`), donc seul `gp0` manquait aux huit etats a l'origine. Accord du mandant
du 2026-12-26 sur ces trois points.
"""
import os
from commun6c import *                       # chemins de lecture, H, HK, WA, LONG, PARTS, SEEDS_5...
from commun6c import O as O6C, V as V6C, S as S6C, M as M6C, P as P6C

E6D = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6D'))         # lecture seule
E6E = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6E'))         # lecture seule

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_7'))
V = O / 'verrous'; S = O / 'sorties'; M = O / 'modeles'; P = O / 'donnees_privees'
for _d in (V, S, M, P, O / 'code'):
    _d.mkdir(parents=True, exist_ok=True)


# --- verrous : A REDEFINIR, et c'est une correction d'un incident -------------------------------
# `verrou()` et `verifier()` sont definies dans commun6c et se referment sur le `V` de CE module-la,
# c'est-a-dire les verrous de 6C. Redefinir `V` ici ne change rien a ce qu'elles voient : le premier
# passage de e_verrous7.py a donc ecrit les quatre verrous de l'etape 7 dans
# T1D_V6_ETAPE_6C\verrous, hors du dossier de l'etape. Les fichiers ont ete deplaces et les deux
# fonctions sont redefinies ci-dessous pour viser V explicitement. Aucun verrou de 6C n'a ete
# touche — `verrou()` refuse d'ecraser, et les empreintes de PROTOCOLE_6C et VERROU_6C ont ete
# reverifiees. L'incident est consigne dans sorties\INCIDENT_VERROUS_7.json.

def verrou(nom, x):
    f = V / f'{nom}.json'
    assert not f.exists(), f'{nom} deja verrouille'
    ecrire(f, x); (V / f'{nom}.sha256').write_text(sha(f))
    return sha(f)


def verifier(nom, racine=None):
    r = Path(racine) if racine is not None else V
    f = r / f'{nom}.json'
    assert sha(f) == (r / f'{nom}.sha256').read_text().strip(), f'{nom} modifie'
    return lire(f)


BRAS = ('D', 'Pcal', 'Pin')                  # Pord n'est pas un bras de l'etape 7
GRAINES = (149, 263, 397, 541, 659, 787, 101, 647, 673, 727, 829, 983)   # les 12 graines de 6C
N_PIN = 25                                   # colonnes de contexte ajoutees au bras Pin

# --- criteres preenregistres, arretes avec le mandant avant tout entrainement -------------------
MARGE_NI = 1.1375        # % : moitie EXACTE de la perte de Pcal contre D sur DEV a 12 graines
                         # (2,27501 %). Le mandat ecrivait 1,15, moitie du chiffre arrondi ; le
                         # mandant a tranche pour la moitie exacte, la plus severe des deux.
SEUIL_COURT = 5.6        # % : gain minimal de Pin contre D a 5 min, conserve tel quel
COUPES_PLACEBO = 462     # 6 contre 6, comme en 6C


def theta(bras, part):
    """Le fichier de parametres par sujet que le bras utilise. Pin emploie le prior de 3C, comme
    Pcal : le mandat impose le MEILLEUR prior disponible, pas le plus plausible (6E a etabli que
    celui de 6B predit moins bien, meme a son amplitude optimale)."""
    if bras in ('D', 'Pcal', 'Pin'):
        return C3 / 'donnees_privees' / f'{part}_CAL' / 'theta_PCAL.npy'
    if bras == 'Pord':
        return E6B / 'donnees_privees' / POIDS_ORDRE / f'{part}_CAL' / 'theta_SGFIXE.npy'
    raise ValueError(bras)


def garde_validation_7(part):
    """VALIDATION reste fermee tant que VERROU_7.json n'existe pas sous les verrous de l'etape 7."""
    if part == 'VALIDATION' and not (V / 'VERROU_7.json').exists():
        raise ValidationFermee(
            'VALIDATION est fermee pour l etape 7 : elle ne s ouvre qu une fois, apres le gel des '
            'empreintes consigne dans verrous\\VERROU_7.json')


def normes_pin():
    """Centre et echelle des 25 colonnes de Pin, apprises sur TRAIN SEULEMENT par la recette de 3B.
    Ecrites une fois par code\\c_normes_pin.py AVANT tout entrainement, et jamais recalculees."""
    f = S / 'NORMES_PIN.json'
    assert f.exists(), 'NORMES_PIN.json absent : lancer code\\c_normes_pin.py avant d entrainer'
    n = lire(f)
    assert len(n['mu']) == N_PIN and len(n['sd']) == N_PIN
    assert n['source'] == 'TRAIN, origines retenues, poids egal par sujet'
    return n
