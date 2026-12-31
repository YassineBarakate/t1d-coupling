"""Chemins, constantes et outils de l'etape 8. L'etape 8 N'ECRIT QUE sous T1D_V6_ETAPE_8.

Reprend `commun6c` sans rien changer au regime ni au decoupage, et ne deplace que les racines
d'ECRITURE. Sont ouverts en LECTURE SEULE : 3A, 3B, 3C, l'etape 5 (series preparees, normes), 6B, 6C,
6D, 6E, les etapes 7 et 7B, et le tableau consolide des horizons.

test.parquet, PEDAP, OhioT1DM et T1D-UOM restent scelles : aucun chemin de ce module n y mene.

VALIDATION N'EST PAS OUVERTE DANS CETTE ETAPE. `garde_validation_8` refuse toute lecture des tableaux
de VALIDATION, sans condition : il n'y a pas de verrou qui l'ouvre, contrairement a 7B. Une ouverture
serait la SEPTIEME du projet et demanderait l'accord explicite du mandant.

L'OBJET, en un paragraphe. Le prior Phi initialise le seul etat gp0 par extrapolation des QUATRE
dernieres mesures CGM — `c_series.variables` ligne 142-143, et `v5.initial_states` ligne 196-199 :
`pente = y[k-3:k+1] @ [-.06, -.02, .02, .06]` puis `gp0 = clip(y[k] + tauC * pente, .1, 30)`. Les six
etats de cascade, eux, viennent de la recursion deterministe `cascade5` sur TOUT l'historique declare,
et le huitieme (Gs) est la mesure elle-meme. L'UKF remplace cette initialisation-la, et elle seule, par
l'estimee d'un filtre qui voit toute la fenetre d'observation. Memes theta, meme EDO, meme operateur
capteur, meme propagation sur 24 pas, memes repas et bolus futurs supposes nuls.

LES VERROUS VONT ICI, ET C'EST VERIFIE, comme en 7B : `verrou()` et `verifier()` sont definies dans
commun6c et se referment sur le `V` de ce module-la, donc elles sont redefinies ci-dessous pour viser
le `V` de l'etape 8, elles impriment le chemin absolu de ce qu'elles ecrivent, et
`verrous_bien_places()` verifie qu'aucun fichier *_8.* ne se trouve ailleurs.
"""
import os
from commun6c import *
from commun6c import O as O6C, V as V6C, S as S6C, M as M6C, P as P6C

E6D = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6D'))              # lecture seule
E6E = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6E'))              # lecture seule
E7 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_7'))                # lecture seule
E7B = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_7B'))              # lecture seule
TAB = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_TABLEAU_HORIZONS'))      # lecture seule

O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_8'))
V = O / 'verrous'; S = O / 'sorties'; M = O / 'modeles'; P = O / 'donnees_privees'
for _d in (V, S, M, P, O / 'code'):
    _d.mkdir(parents=True, exist_ok=True)


# --- verrous : REDEFINIS pour viser le V de l'etape 8 ------------------------------------------
def verrou(nom, x, bavard=True):
    f = V / f'{nom}.json'
    assert not f.exists(), f'{nom} deja verrouille'
    ecrire(f, x); (V / f'{nom}.sha256').write_text(sha(f))
    if bavard:
        print(f'    verrou ecrit : {f}')          # chemin ABSOLU, comme a l etape 7B
    return sha(f)


def verifier(nom, racine=None):
    r = Path(racine) if racine is not None else V
    f = r / f'{nom}.json'
    assert sha(f) == (r / f'{nom}.sha256').read_text().strip(), f'{nom} modifie'
    return lire(f)


def verrous_bien_places():
    """Aucun fichier *_8.* ne doit se trouver hors de V."""
    dehors = []
    for racine in (O6C, E7, E7B, Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3B')),
                   Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C')), E5, E6B, E6D, E6E, TAB):
        if racine.exists():
            dehors += [str(f) for f in racine.rglob('*_8.*')]
    assert not dehors, f'fichiers de l etape 8 hors de son dossier : {dehors}'
    return dict(hors_du_dossier=dehors, dans_les_verrous_de_8=sorted(f.name for f in V.glob('*')))


def garde_validation_8(part):
    """VALIDATION n'est PAS ouverte a l'etape 8. Aucun verrou ne l'ouvre : c'est sans condition."""
    if part == 'VALIDATION':
        raise ValidationFermee(
            'VALIDATION n est pas ouverte a l etape 8. Le mandat l exclut explicitement (§9) ; une '
            'ouverture serait la SEPTIEME du projet et demande l accord ecrit du mandant.')


# --- le vecteur d'echelle des six etats de cascade, verrouille depuis 3B ------------------------
# Identique a l octet pres dans 3B\code\b_origines.py:7, 3C\code\a_origines3c.py:24,
# etape 5\code\c_series.py:37, et a STATE_SCALE de ETAPES_1_2\code2\sources\g2\data_g2.py:8.
SS = np.array([1., 1., 1., .10, 50., 50.])

# Ordre des six etats de cascade, celui de `cascade_matrix` : z = (S1, S2, I, X/kI, Q1/Ag, Q2/Ag).
NOMS_Z = ('S1', 'S2', 'I', 'X_sur_kI', 'Q1_sur_Ag', 'Q2_sur_Ag')
# Les huit etats du filtre, dans l ordre de `v5.initial_states` : (Gp, z, Gs).
NOMS_X = ('Gp', *NOMS_Z, 'Gs')

GRAINE_8 = 20261228          # graine unique de l etape 8 (tirages d echantillons, rien d autre)

# --- la grille, arretee avec le mandant le 2026-12-28, AVANT tout balayage ----------------------
GRILLE_SG = (.075, .15, .30, .60, 1.20)          # mmol/L par pas de 5 min, sur Gp et Gs
GRILLE_SZ = (.005, .010, .020, .040, .080)       # avant mise a l echelle par SS
GRILLE_R = (1.129e-03, 9.024e-03)                # MAD et ecart-type, estimes sur TRAIN
N_GRILLE = len(GRILLE_SG) * len(GRILLE_SZ) * len(GRILLE_R)     # 50
W_GRILLE = 144               # 12 h : le Gp posterieur y est a 1,5e-04 mmol/L de celui a 288
W_DEV = 288                  # 24 h : exactement la fenetre que voient les reseaux
N_SOUS_ECH = 100_000         # origines de TRAIN pour la grille, stratifiees par sujet
# P0 diffus : large sur Gp et Gs, large sur la cascade a l echelle de SS
P0_DIAG = np.r_[25., (2. * SS) ** 2, 25.]
ALPHA, BETA, KAPPA = 1., 2., 0.     # lambda = 0 : tous les poids de covariance positifs


def bord_de_grille(sg, sz, r):
    """Quels axes du couple retenu touchent un BORD de la grille. Vide = optimum interieur.

    Le mandant (ajout 2) : un point de bord n'est pas un optimum, c'est la limite de la grille. On
    etend d'un cran dans cette direction, on relance, et on consigne les deux grilles.
    """
    b = []
    if sg == min(GRILLE_SG): b.append('sigma_G bas')
    if sg == max(GRILLE_SG): b.append('sigma_G haut')
    if sz == min(GRILLE_SZ): b.append('sigma_z bas')
    if sz == max(GRILLE_SZ): b.append('sigma_z haut')
    if r == min(GRILLE_R): b.append('R bas')
    if r == max(GRILLE_R): b.append('R haut')
    return b


# --- la regle de lecture, ECRITE AVANT TOUT CONTRASTE -------------------------------------------
BANDE_C = .10        # demi-largeur de la bande « au niveau de D », en fraction de l ecart Phi -> D


def part_comblee(mard_phi, mard_ukf, mard_D):
    """f = part de l ecart Phi -> D que l UKF comble, sur la fenetre 60-90-120.

    C'est le chiffre que le mandant designe comme celui qui ferme l'attaque du §Objet et que
    l'article citera : si f est petit, le handicap du prior n'est pas un probleme d'estimation.
    """
    return (mard_phi - mard_ukf) / (mard_phi - mard_D)


def lecture_du_resultat(f):
    """A / B / C / D, par la seule part comblee f. Ecrite AVANT tout calcul de contraste.

    A : f <= 0            -> l UKF ne fait pas mieux que Phi sur la fenetre longue
    B : 0 < f < 0,90      -> entre Phi et D, encore moins bon que D
    C : 0,90 <= f <= 1,10 -> au niveau de D
    D : f > 1,10          -> meilleur que D aux horizons longs

    La bande de C vaut +-10 % de l ecart Phi -> D, soit +-0,165 point de MARD sur DEV. Elle est du
    meme ordre que la dispersion de D entre ses douze graines sur cette fenetre (ecart-type 0,147),
    donc « au niveau de D » veut dire « dans le bruit de D », et non « egal au chiffre pres ».
    """
    if f <= 0:
        return 'A'
    if f < 1 - BANDE_C:
        return 'B'
    if f <= 1 + BANDE_C:
        return 'C'
    return 'D'
