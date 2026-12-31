"""Tire et consigne les douze graines, AVANT le premier entrainement. python b_graines.py

Les six graines de l'etape 5 sont reprises telles quelles. Les six nouvelles sont tirees par un
procede entierement determine et ecrit ici : nombres premiers a trois chiffres, tires sans remise par
le generateur PCG64 de numpy initialise par G, en excluant les six de l'etape 5. Le tirage n'est pas
rejouable autrement : relancer ce script redonne les memes six, et il refuse d'ecraser le fichier.

Ecrit GRAINES_6C.json.
"""
from commun6c import *

N_NEUVES = 6


def premiers(lo=100, hi=999):
    return [n for n in range(lo, hi + 1)
            if all(n % d for d in range(2, int(n ** .5) + 1))]


if __name__ == '__main__':
    f = O / 'GRAINES_6C.json'
    assert not f.exists(), 'GRAINES_6C.json existe deja : les graines ne se retirent pas'

    bassin = [n for n in premiers() if n not in SEEDS_5]
    rng = np.random.default_rng(G)
    neuves = sorted(int(x) for x in rng.choice(bassin, size=N_NEUVES, replace=False))
    assert not set(neuves) & set(SEEDS_5)

    toutes = sorted(SEEDS_5) + neuves
    assert len(toutes) == len(set(toutes)) == 12

    j = dict(
        date=maintenant(), etape='6C',
        ecrit_avant='le premier entrainement de l etape 6C ; aucun reseau de 6C n existe a cette date',
        procede=dict(
            bassin='nombres premiers de 100 a 999, prives des six graines de l etape 5',
            taille_du_bassin=len(bassin),
            generateur='numpy.random.default_rng(G).choice(bassin, 6, replace=False)',
            G=G,
            note='G est la constante de graine de l etape 6C, 20261225, fixee dans commun6c.py'),
        graines_etape_5=list(SEEDS_5),
        graines_neuves=neuves,
        toutes=toutes,
        emploi={
            'D': dict(graines=toutes, deja_entrainees=list(SEEDS_5), a_entrainer=neuves),
            'Pcal': dict(graines=toutes, deja_entrainees=list(SEEDS_5), a_entrainer=neuves),
            'Pord': dict(graines=toutes, deja_entrainees=[], a_entrainer=toutes)},
        entrainements_neufs=len(neuves) * 2 + len(toutes),
        ecart_au_mandat=(
            'Le mandat ecrit en §2 "Les 12 graines neuves sont tirees", alors que son propre tableau '
            'donne 6 entrainements neufs pour D et 6 pour Pcal, soit 6 graines neuves partagees par '
            'les trois bras, et un total de 6 + 6 + 12 = 24 entrainements neufs qu il annonce aussi. '
            'Douze graines neuves donneraient 18 graines par bras et 12 + 12 + 12 = 36 entrainements. '
            'Les deux chiffres du tableau concordent ; le "12" du texte est donc lu comme un lapsus '
            'pour 6, et six graines neuves sont tirees.'),
        regime=dict(nt=NT, w=W, lot=LOT, source='regime retenu de l etape 5, inchange'),
        lambda_par_bras={'D': 0., 'Pcal': .003, 'Pord': .003},
        lambda_motif=(
            'Le mandat ne donne pas lambda pour Pord. Il est pris egal a celui de Pcal, 0,003, parce '
            'que le contraste principal Pord contre Pcal ne doit differer que par le CONTENU du prior '
            'et jamais par la force du couplage ; un autre lambda confondrait les deux effets.'))
    ecrire(f, j)
    (V / 'GRAINES_6C.sha256').write_text(sha(f))
    print(json.dumps(j, ensure_ascii=False, indent=1))
