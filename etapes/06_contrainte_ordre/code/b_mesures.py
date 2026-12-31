"""Mesures de plausibilite et contrainte d'ordre. Un SEUL chemin de calcul pour les deux priors.

Deux familles de mesures, volontairement distinctes :

 1. PROTOCOLE 3C, repris mot pour mot de 3C\\code\\c_plausibilite.py (fonctions trajectoire et controle) :
    reference_solution depuis Gp = Gs = 9 mmol/L, basal constant au debit median du patient, cascades
    vides ; ecarts MAXIMAUX et NON SIGNES a la trajectoire sans evenement. C'est ce protocole qui a produit
    les chiffres de 3C repris dans le mandat (part des evenements 1,0544, part de sensibilite 22,84 %).

 2. REPONSES SIGNEES, nouvelles ici : Gp(dose, t) - Gp(0, t) aux instants 60, 90 et 120 min apres
    l'evenement. C'est sur elles que porte la contrainte d'ordre, et elles sont signees, donc comparables
    aux valeurs cliniques (+3,41 mmol/L pour 50 g, -2 a -3 pour 1 U). Le protocole 3C, qui prend un
    maximum non signe sur 300 min, ne peut pas servir a cela.

Les deux familles sont mesurees pour le prior SANS contrainte (theta de 3C) et AVEC, par ce meme module :
c'est la condition pour que l'ecart entre les deux colonnes veuille dire quelque chose.

La contrainte elle-meme ne fournit AUCUNE valeur cible. Elle n'exige que l'ordre, a une marge pres.
"""
from commun6 import *
import v3_core as core, v5_final as v5

SENS_OK = (0.5, 6.0)                 # bornes cliniques, comme 3C
SEUIL_PART = .25                     # seuil d'inertie de 3C
INSTANTS = (60., 90., 120.)          # instants de la contrainte d'ordre
GLUCIDES = (0., 50., 100.)           # doses croissantes : Gp doit croitre
INSULINE = (0., 1., 3.)              # doses croissantes : Gp doit decroitre


def trajectoire(theta, kin, basal_u_min, bolus=0., repas=0., minutes=300., pas=5., g=9.):
    """Gp(t) par le solveur de reference. Identique a 3C\\code\\c_plausibilite.py."""
    t = np.arange(0., minutes + pas, pas)
    ev = [(0., bolus, repas)] if (bolus or repas) else []
    x0 = np.array([g, 0, 0, 0, 0, 0, 0, g], float)
    return core.reference_solution(t, ev, [(0., basal_u_min * 60.)], tuple(theta[:3]), kin, x0)[:, 0], t


def controle_3c(theta, basal_u_min, g=9.):
    """Les cinq quantites de 3C, plus leurs versions brutes. Identique a 3C."""
    kin = v5.replace(core.K, SG=float(theta[3]))
    b300, _ = trajectoire(theta, kin, basal_u_min, minutes=300.)
    u300, _ = trajectoire(theta, kin, basal_u_min, bolus=1., minutes=300.)
    m300, _ = trajectoire(theta, kin, basal_u_min, repas=10., minutes=300.)
    b120 = b300[:25]
    c120, _ = trajectoire(theta, kin, basal_u_min, bolus=6., repas=60., minutes=120.)
    derive = abs(b120[-1] - g)
    ecart = float(abs(c120 - b120).max())
    return dict(sensibilite_1U=float((b300 - u300).max()),
                repas_10g=float((m300 - b300).max()),
                evenements_60g_6U=ecart,
                derive_120min=float(derive),
                part_evenements=float(ecart / derive) if derive > 1e-9 else float('nan'),
                sensibilite_1U_brut=float(g - u300.min()),
                repas_10g_brut=float(m300.max() - g))


def _grille(theta, basal_u_min, g=9.):
    """Gp aux instants de la contrainte, pour chaque dose. Une seule integration par dose."""
    kin = v5.replace(core.K, SG=float(theta[3]))
    pas = 5.; mn = max(INSTANTS)
    idx = [int(round(t / pas)) for t in INSTANTS]
    out = {}
    for dose in sorted(set(GLUCIDES) | {0.}):
        y, _ = trajectoire(theta, kin, basal_u_min, repas=dose, minutes=mn, pas=pas, g=g)
        out[('g', dose)] = y[idx]
    for dose in sorted(set(INSULINE) - {0.}):
        y, _ = trajectoire(theta, kin, basal_u_min, bolus=dose, minutes=mn, pas=pas, g=g)
        out[('u', dose)] = y[idx]
    out[('u', 0.)] = out[('g', 0.)]                 # meme trajectoire de base
    return out


def reponses_signees(theta, basal_u_min, g=9.):
    """Gp(dose, t) - Gp(0, t), signe, aux instants de la contrainte."""
    Gq = _grille(theta, basal_u_min, g)
    r = {}
    for dose in GLUCIDES[1:]:
        for j, t in enumerate(INSTANTS):
            r[f'glucides_{dose:g}g_a_{t:g}min'] = float(Gq[('g', dose)][j] - Gq[('g', 0.)][j])
    for dose in INSULINE[1:]:
        for j, t in enumerate(INSTANTS):
            r[f'insuline_{dose:g}U_a_{t:g}min'] = float(Gq[('u', dose)][j] - Gq[('u', 0.)][j])
    return r


def defauts_ordre(theta, basal_u_min, marge, g=9.):
    """Les 12 defauts a charnieres max(0, marge - ecart), un par paire consecutive et par instant.

    Glucides : Gp(100) > Gp(50) > Gp(0). Insuline : Gp(3) < Gp(1) < Gp(0).
    Aucune valeur cible : seul l'ordre est exige, a la marge pres.
    """
    Gq = _grille(theta, basal_u_min, g)
    d = []
    for a, b in zip(GLUCIDES[:-1], GLUCIDES[1:]):          # (0,50) puis (50,100) : le suivant doit etre PLUS haut
        d += [max(0., marge - float(Gq[('g', b)][j] - Gq[('g', a)][j])) for j in range(len(INSTANTS))]
    for a, b in zip(INSULINE[:-1], INSULINE[1:]):          # (0,1) puis (1,3) : le suivant doit etre PLUS bas
        d += [max(0., marge - float(Gq[('u', a)][j] - Gq[('u', b)][j])) for j in range(len(INSTANTS))]
    return np.array(d, float)


def resume(df, col):
    """Quantiles, comme 3C."""
    v = df[col].to_numpy(float)
    v = v[np.isfinite(v)]
    q = np.percentile(v, [0, 25, 50, 75, 100]) if len(v) else [np.nan] * 5
    return dict(n=int(len(v)), min=round(float(q[0]), 4), q1=round(float(q[1]), 4),
                mediane=round(float(q[2]), 4), q3=round(float(q[3]), 4), max=round(float(q[4]), 4))
