"""Complement 4 : part de sujets ameliores dans les contrastes PLACEBO, aux sept horizons.

PLACEBO_APPARIE_5.csv ne donnait le placebo que sur la fenetre 60/90/120, et sans la part de sujets
ameliores. Ici chaque contraste placebo - graines contre graines, sous les deux temoins - est repris aux
sept horizons avec cette part.

Le sens du contraste placebo est arbitraire : echanger les deux groupes remplace x par 100 - x. On rapporte
donc aussi l ECART A 50 %, max(x, 100 - x), qui ne depend pas de l orientation, et c est lui qu on compare
a la part du contraste reel.

Aucun verdict preenregistre n est touche : ce script n ecrit que PLACEBO_SUJETS_5.csv et
sorties\\PLACEBO_SUJETS.json.

python r_placebo_sujets.py
"""
from commun5 import *
from o_placebo_apparie import mard_dev, mard_validation, coupes
from itertools import combinations

TRANCHES = [(str(h), slice(j, j + 1)) for j, h in enumerate(H)] + [('60-90-120', slice(4, 7))]


def part(u, v):
    """Part de sujets ou u est inferieur a v, en %."""
    return 100 * float((u < v).mean())


if __name__ == '__main__':
    p = verifier('PROTOCOLE_5_PHASE2')
    reg = {r['role']: (int(r['nt']), int(r['w'])) for r in p['regimes']}
    c3c, cret = reg['configuration de 3C'], reg['cellule retenue en phase 1']

    L = []
    for partition, det in (('DEV', mard_dev()), ('VALIDATION', mard_validation())):
        if not det:
            print('absent, ignore :', partition); continue
        for role, c in (('cellule retenue', cret), ('configuration de 3C', c3c)):
            gD, gP = det[('D', *c)], det[('Pcal', *c)]
            for b, g in (('D', gD), ('Pcal', gP)):
                assert len(g) == len(SEEDS), f'{partition} {b} {c} : graines manquantes'
                for nom, sel in TRANCHES:
                    # --- temoin par paires de graines
                    for a1, a2 in combinations(sorted(g), 2):
                        x = part(g[a1][:, sel].mean(1), g[a2][:, sel].mean(1))
                        L.append(dict(partition=partition, regime=role, nt=c[0], largeur=c[1],
                                      contraste='placebo', temoin='paires', bras=b, horizon=nom,
                                      groupe_a=str(a1), groupe_b=str(a2),
                                      sujets_ameliores_pct=round(x, 2),
                                      ecart_a_50=round(max(x, 100 - x), 2)))
                    # --- temoin apparie : trois graines contre trois
                    for A, B in coupes(g):
                        x = part(np.mean([g[s] for s in A], 0)[:, sel].mean(1),
                                 np.mean([g[s] for s in B], 0)[:, sel].mean(1))
                        L.append(dict(partition=partition, regime=role, nt=c[0], largeur=c[1],
                                      contraste='placebo', temoin='apparie_3c3', bras=b, horizon=nom,
                                      groupe_a='-'.join(map(str, A)), groupe_b='-'.join(map(str, B)),
                                      sujets_ameliores_pct=round(x, 2),
                                      ecart_a_50=round(max(x, 100 - x), 2)))
            # --- le contraste REEL, pour comparaison sur la meme ligne de lecture
            MD = np.mean([gD[s] for s in sorted(gD)], 0)
            MP = np.mean([gP[s] for s in sorted(gP)], 0)
            for nom, sel in TRANCHES:
                x = part(MP[:, sel].mean(1), MD[:, sel].mean(1))
                L.append(dict(partition=partition, regime=role, nt=c[0], largeur=c[1],
                              contraste='reel', temoin='Pcal contre D', bras='Pcal-D', horizon=nom,
                              groupe_a='Pcal 6 graines', groupe_b='D 6 graines',
                              sujets_ameliores_pct=round(x, 2),
                              ecart_a_50=round(max(x, 100 - x), 2)))
    T = pd.DataFrame(L)
    T.to_csv(O / 'PLACEBO_SUJETS_5.csv', index=False, encoding='utf-8-sig')

    # ---- comparaison : ecart a 50 % des placebos contre celui du contraste reel
    res = {}
    for partition in sorted(T.partition.unique()):
        for role in ('cellule retenue', 'configuration de 3C'):
            q = T[(T.partition == partition) & (T.regime == role)]
            bloc = {}
            for nom, _ in TRANCHES:
                pl = q[(q.contraste == 'placebo') & (q.horizon == nom)]
                pa = pl[pl.temoin == 'paires'].ecart_a_50
                ap = pl[pl.temoin == 'apparie_3c3'].ecart_a_50
                rl = q[(q.contraste == 'reel') & (q.horizon == nom)]
                bloc[nom] = dict(
                    reel_sujets_ameliores_pct=float(rl.sujets_ameliores_pct.iloc[0]),
                    reel_ecart_a_50=float(rl.ecart_a_50.iloc[0]),
                    placebo_paires_max=round(float(pa.max()), 2),
                    placebo_paires_median=round(float(pa.median()), 2),
                    placebo_apparie_max=round(float(ap.max()), 2),
                    placebo_apparie_median=round(float(ap.median()), 2),
                    reel_depasse_tous_les_placebos=bool(float(rl.ecart_a_50.iloc[0]) > float(pa.max())
                                                        and float(rl.ecart_a_50.iloc[0]) > float(ap.max())),
                    placebos=int(len(pl)))
            res[f'{partition} | {role}'] = bloc
    res['lecture'] = ('un contraste placebo ne differe de zero que par l initialisation ; si son ecart a 50 % '
                      'atteint celui du contraste reel, la part de sujets ameliores ne distingue pas le '
                      'prior du bruit, et la constance du signe ne prouve rien de plus que le plancher')
    res['avertissement'] = ('aucun verdict preenregistre n est modifie : JUGEMENT_5.json et CONTRASTES_5.csv '
                            'restent tels quels')
    ecrire(S / 'PLACEBO_SUJETS.json', res)

    for cle, bloc in res.items():
        if not isinstance(bloc, dict):
            continue
        print(f'--- {cle}')
        print(f"{'h':>9} | {'reel %':>7} | {'ecart reel':>10} | {'placebo paires max':>18} | "
              f"{'median':>7} | {'apparie max':>11} | {'median':>7} | depasse")
        for nom, d in bloc.items():
            print(f"{nom:>9} | {d['reel_sujets_ameliores_pct']:7.1f} | {d['reel_ecart_a_50']:10.1f} | "
                  f"{d['placebo_paires_max']:18.1f} | {d['placebo_paires_median']:7.1f} | "
                  f"{d['placebo_apparie_max']:11.1f} | {d['placebo_apparie_median']:7.1f} | "
                  f"{'oui' if d['reel_depasse_tous_les_placebos'] else 'NON'}")
        print()
