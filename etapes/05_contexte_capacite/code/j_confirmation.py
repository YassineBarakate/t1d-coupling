"""Phase 1d : confirmation des trois meilleures cellules avec la graine 397.

Les trois cellules sont choisies sur le MARD 60/90/120 de DEV COMPLET (i_evaluer.py), moyenne des
graines 149 et 263. Le choix est ecrit dans sorties\\TROIS_CELLULES.json avant tout entrainement,
pour qu il soit verifiable et non reconstruit apres coup.
Reprise par epoque : relancer le script reprend ou il s est arrete.
"""
from commun5 import *
from modeles5 import *
import time

PROTO = 'PROTOCOLE_5_PHASE1'


def trois():
    """Les trois meilleures cellules, et le lot de chacune d apres le verrou."""
    p = verifier(PROTO)
    lot = {(int(c['nt']), int(c['w'])): int(c['lot']) for c in p['grille']}
    T = pd.read_csv(S / 'DEV_COMPLET.csv', encoding='utf-8-sig')
    T = T[(T.bras == 'D') & (T.horizon == '60-90-120')]
    g = (T.groupby(['nt', 'w']).MARD.agg(moy='mean', mn='min', mx='max', n='count')
         .sort_values('moy').reset_index())
    assert (g.n == 2).all(), 'les deux graines du criblage ne sont pas toutes evaluees'
    trois = g.head(3)
    ecrire(S / 'TROIS_CELLULES.json', {
        'critere': 'MARD 60/90/120 sur DEV complet, moyenne des graines 149 et 263',
        'graine_ajoutee': int(p['entrainement']['graine_confirmation']),
        'classement': [dict(nt=int(r.nt), w=int(r.w), MARD_moyen=round(float(r.moy), 5),
                            MARD_min=round(float(r.mn), 5), MARD_max=round(float(r.mx), 5))
                       for r in g.itertuples()],
        'retenues': [dict(nt=int(r.nt), w=int(r.w)) for r in trois.itertuples()]})
    return ([(int(r.nt), int(r.w), lot[(int(r.nt), int(r.w))]) for r in trois.itertuples()],
            int(p['entrainement']['graine_confirmation']), float(p['entrainement']['taux']))


if __name__ == '__main__':
    cells, seed, lr = trois()
    print('trois cellules :', cells, 'graine', seed, flush=True)
    t0 = time.time()
    J = Jeu('TRAIN', 2016, avec_q=False)
    E = Jeu('DEV', 2016, sel=selection_dev())
    print(f'TRAIN {J.n} origines, DEV selection {E.n}', flush=True)
    for nt, w, lot in cells:
        rd = M / 'D' / f'{nt}_{w}' / str(seed)
        if (rd / 'fini.json').exists():
            print(f'deja fait : nt={nt} w={w} graine={seed}', flush=True); continue
        J.set_nt(nt); E.set_nt(nt)
        a = time.time()
        entrainer(J, E, 'D', nt, w, seed, lr, rd, batch=lot)
        f = lire(rd / 'fini.json')
        print(f"nt={nt:5d} w={w:4d} graine={seed} epoque={f['meilleure_epoque']:2d} "
              f"DEV={f['DEV_long']:.4f} {time.time() - a:.0f} s", flush=True)
    print('total', round(time.time() - t0), 's')
