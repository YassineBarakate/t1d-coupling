"""Centre et echelle des 25 colonnes du bras Pin, apprises sur TRAIN SEULEMENT.
python c_normes_pin.py

A LANCER AVANT TOUT ENTRAINEMENT, et une seule fois. Le fichier produit est scelle par empreinte
dans VERROU_7.json et n'est jamais recalcule ensuite.

Recette : exactement celle que `modeles6c.normes()` applique aux 23 colonnes de contexte deja
presentes, c'est-a-dire celle de 3B — moyenne et ecart-type ponderes par sujet (poids egal par
sujet, `poids(pat)`), sur les origines RETENUES de TRAIN, ecart-type borne par le bas a 0,05.
Aucune statistique n'est calculee sur DEV ni sur VALIDATION.

Les 25 colonnes, dans l'ordre :
    0..23 : (prior @ A + g0*rho)_j - g0  pour j = 1..24, le mouvement du prior nu dans l'espace
            capteur, pas par pas sur les deux heures de prevision ;
       24 : gp0 - g0, l'ecart entre le glucose plasmatique extrapole et la mesure du capteur a
            l'origine. C'est le seul des huit etats a l'origine qui n'entrait pas deja : les six
            etats de cascade sont dans c.npy depuis 3B et g0 est le multiplicateur de la tete.

Le prior est calcule par `modeles7.physique`, la fonction de 6C inchangee, en blocs de 100 000
origines, sur le CPU. Ce chemin a ete valide en 6E : sa verification de continuite contre 6D, qui
passait par le `Jeu` sur GPU, donnait un ecart maximal de 0,00e+00.

Sortie : sorties\\NORMES_PIN.json
"""
from commun7 import *
from modeles7 import physique, charge, poids
import v5_final as v5, v3_core as core

BLOC = 100000


def colonnes_brutes(part):
    """Les 25 colonnes, non normalisees, aux origines retenues. CPU, float64."""
    garde_validation_7(part)
    pat = charge(part, 'pat').astype(int)
    z = charge(part, 'z'); u = charge(part, 'u')
    gp0 = charge(part, 'gp0').astype(float); g0 = charge(part, 'g0').astype(float)
    th = np.load(theta('Pin', part))[pat]
    A, rho = v5.sensor_matrix(core.K.tauC)
    n = len(g0); out = np.empty((n, N_PIN), float)
    for a in range(0, n, BLOC):
        j = slice(a, a + BLOC)
        _, pr = physique(z[j], u[j], gp0[j], th[j])
        nu = pr @ A + g0[j][:, None] * rho                    # (b, 24), espace capteur
        out[j, :24] = nu - g0[j][:, None]
        out[j, 24] = gp0[j] - g0[j]
    return out, pat


if __name__ == '__main__':
    f = S / 'NORMES_PIN.json'
    assert not f.exists(), 'NORMES_PIN.json existe deja : il ne se calcule qu une fois'
    brut, pat = colonnes_brutes('TRAIN')
    w = poids(pat).astype(float); w /= w.sum()
    mu = w @ brut
    sd = np.sqrt(w @ (brut - mu) ** 2).clip(.05)
    print(f'TRAIN : {len(brut)} origines, {len(np.unique(pat))} sujets')
    print(f'{"col":>4s} {"mu":>10s} {"sd":>10s}   (col 0..23 = mouvement du prior nu, 24 = gp0 - g0)')
    for i in range(N_PIN):
        print(f'{i:>4d} {mu[i]:10.5f} {sd[i]:10.5f}')
    ecrire(f, dict(date=maintenant(), source='TRAIN, origines retenues, poids egal par sujet',
                   recette='moyenne et ecart-type ponderes par sujet, ecart-type borne a 0.05 ; '
                           'identique a modeles6c.normes() pour les 23 colonnes existantes',
                   colonnes='0..23 : (prior @ A + g0*rho)_j - g0, j = 1..24 ; 24 : gp0 - g0',
                   origines=int(len(brut)), sujets=int(len(np.unique(pat))),
                   mu=mu.tolist(), sd=sd.tolist()))
    print()
    print('ecrit :', f, sha(f)[:16])
