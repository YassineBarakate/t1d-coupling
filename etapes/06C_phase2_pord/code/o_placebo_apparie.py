"""Complement 1 : placebo APPARIE a la facon dont les contrastes sont calcules.

Le placebo de la phase 2 comparait deux graines isolees. Mais un contraste Pcal contre D compare deux
MOYENNES de six graines. Le temoin qui lui correspond est donc : couper les six graines en deux groupes
de trois, moyenner chaque groupe par sujet, et contraster les deux moyennes. Il y a 10 coupes distinctes
(20 ordonnees, deux a deux symetriques) ; on les parcourt toutes.

Rien n'est modifie au verdict prealablement enregistre dans sorties\\JUGEMENT_5.json : ce script ecrit un
fichier a part et dit, separement, ce que la lecture deviendrait sous le plancher apparie.

python o_placebo_apparie.py   ->  PLACEBO_APPARIE_5.csv et sorties\\PLACEBO_APPARIE.json
"""
from commun5 import *
from m_contrastes import contraste, lecture, NB, LONG
from itertools import combinations


def mard_dev():
    """MARD par sujet et par graine, sur DEV, depuis les fichiers de i_evaluer.py."""
    det = {}
    for b in ('D', 'Pcal'):
        Z = np.load(D / 'DEV' / f'mard_sujets_{b}.npz')
        for key in Z.files:
            bras, nt, w, s = key.split('|')
            det.setdefault((bras, int(nt), int(w)), {})[int(s)] = Z[key]
    return det


def mard_validation():
    """Idem sur VALIDATION, depuis metriques_sujets.npz de n_validation.py."""
    det = {}
    f = D / 'VALIDATION' / 'metriques_sujets.npz'
    if not f.exists():
        return det
    Z = np.load(f)
    for key in Z.files:
        bras, nt, w, s, q = key.split('|')
        if q != 'MARD' or bras == 'persistance':
            continue
        det.setdefault((bras, int(nt), int(w)), {})[int(s)] = Z[key]
    return det


def coupes(graines):
    """Les 10 coupes distinctes de six graines en deux groupes de trois."""
    g = sorted(graines); out = []
    for a in combinations(g, 3):
        b = tuple(x for x in g if x not in a)
        if a < b:
            out.append((a, b))
    return out


if __name__ == '__main__':
    verifier('PROTOCOLE_5_PHASE2')
    jug = lire(S / 'JUGEMENT_5.json')
    L = []
    for part, det in (('DEV', mard_dev()), ('VALIDATION', mard_validation())):
        cells = [c for c, g in det.items() if len(g) == len(SEEDS)]
        if not cells:
            continue
        k = len(det[cells[0]][SEEDS[0]])
        ix = np.random.default_rng(G).integers(0, k, (NB, k))   # memes tirages qu en phase 2
        for c in sorted(cells):
            g = det[c]
            # --- temoin par PAIRES de graines, comme en phase 2
            for a, b in combinations(sorted(g), 2):
                u, v = g[a][:, LONG].mean(1), g[b][:, LONG].mean(1)
                gg, lo, hi, pv, _ = contraste(u, v, ix)
                L.append(dict(partition=part, temoin='paires', bras=c[0], nt=c[1], largeur=c[2],
                              groupe_a='-'.join(map(str, [a])), groupe_b='-'.join(map(str, [b])),
                              MARD_a=round(float(u.mean()), 5), MARD_b=round(float(v.mean()), 5),
                              gain_relatif_pct=round(float(gg), 5), abs_gain_pct=round(abs(float(gg)), 5),
                              IC_bas=round(float(lo), 5), IC_haut=round(float(hi), 5),
                              nul_dans_IC=bool(lo <= 0 <= hi), sujets=k, tirages=NB))
            # --- temoin APPARIE : trois graines contre trois
            for A, B in coupes(g):
                u = np.mean([g[s] for s in A], 0)[:, LONG].mean(1)
                v = np.mean([g[s] for s in B], 0)[:, LONG].mean(1)
                gg, lo, hi, pv, _ = contraste(u, v, ix)
                L.append(dict(partition=part, temoin='apparie_3c3', bras=c[0], nt=c[1], largeur=c[2],
                              groupe_a='-'.join(map(str, A)), groupe_b='-'.join(map(str, B)),
                              MARD_a=round(float(u.mean()), 5), MARD_b=round(float(v.mean()), 5),
                              gain_relatif_pct=round(float(gg), 5), abs_gain_pct=round(abs(float(gg)), 5),
                              IC_bas=round(float(lo), 5), IC_haut=round(float(hi), 5),
                              nul_dans_IC=bool(lo <= 0 <= hi), sujets=k, tirages=NB))
    T = pd.DataFrame(L)
    T.to_csv(O / 'PLACEBO_APPARIE_5.csv', index=False, encoding='utf-8-sig')

    res = T.groupby(['partition', 'temoin', 'bras', 'nt', 'largeur']).abs_gain_pct.agg(
        plancher='max', median='median', n='count').reset_index()
    print(res.to_string(index=False))
    print()

    # ---- ce que la lecture deviendrait, a titre d information seulement
    pr = jug['contraste_principal']
    eff = abs(float(pr['gain_relatif_pct']))
    out = dict(
        regle='plancher compare a la moitie de l effet observe, comme en phase 2',
        contraste_principal=pr['contraste'], effet_observe_pct=float(pr['gain_relatif_pct']),
        moitie_de_l_effet=round(eff / 2, 5),
        verdict_preenregistre=dict(plancher=float(pr['plancher_graines_pct']),
                                   mesurable=pr['mesurable'], lecture=pr['lecture'],
                                   temoin='paires de graines'),
        planchers={})
    for (part, tem, b, nt, w), r in res.set_index(['partition', 'temoin', 'bras', 'nt', 'largeur']).iterrows():
        out['planchers'][f'{part}|{tem}|{b} {nt}/{w}'] = dict(plancher=round(float(r.plancher), 5),
                                                              median=round(float(r['median']), 5),
                                                              comparaisons=int(r.n))
    cr = [int(x) for x in jug['regimes']['cellule retenue']]
    for tem in ('paires', 'apparie_3c3'):
        sol = max(float(res.query("partition=='DEV' and temoin==@tem and bras==@b and nt==@cr[0] "
                                  "and largeur==@cr[1]").plancher.iloc[0])
                  for b in ('D', 'Pcal'))
        out[f'si_temoin_{tem}'] = dict(plancher_retenu=round(sol, 5),
                                       mesurable='NON MESURABLE' if sol > eff / 2 else 'mesurable',
                                       lecture=('NON MESURABLE' if sol > eff / 2
                                                else lecture(float(pr['gain_relatif_pct']),
                                                             float(pr['IC95_bas']), float(pr['IC95_haut']))))
    out['avertissement'] = ('ce bloc est informatif : le verdict de l etape 5 reste celui de '
                            'JUGEMENT_5.json, calcule avec le temoin par paires declare avant la lecture')
    ecrire(S / 'PLACEBO_APPARIE.json', out)
    print(json.dumps({k: v for k, v in out.items() if k != 'planchers'}, indent=1, ensure_ascii=False))

    # ---- relecture de TOUS les contrastes de la phase 2 sous le plancher apparie, a titre informatif.
    # CONTRASTES_5.csv, qui porte le verdict preenregistre, n est pas touche.
    pl = res.query("partition=='DEV' and temoin=='apparie_3c3'").set_index(
        ['bras', 'nt', 'largeur']).plancher.to_dict()

    def cle(txt):
        """'Pcal 288/64' -> ('Pcal', 288, 64)."""
        b, nw = txt.split(); nt, w = nw.split('/')
        return (b, int(nt), int(w))

    C = pd.read_csv(O / 'CONTRASTES_5.csv', encoding='utf-8-sig')
    sol, mes, lec = [], [], []
    for _, r in C.iterrows():
        if ' contre ' in str(r.contraste):
            a, b = (cle(x) for x in r.contraste.split(' contre '))
            s = max(pl.get(a, 0.0), pl.get(b, 0.0))
        else:                                   # la ligne d interaction : le plus mauvais plancher
            s = max(pl.values())
        g = float(r.gain_relatif_pct)
        m = 'NON MESURABLE' if s > abs(g) / 2 else 'mesurable'
        sol.append(round(s, 5)); mes.append(m)
        lec.append('NON MESURABLE' if m == 'NON MESURABLE' else
                   (lecture(g, float(r.IC95_bas), float(r.IC95_haut)) if r.role != 'interaction'
                    else 'difference de gains en points de %, non soumise aux regles de 3B'))
    C2 = C[['contraste', 'role', 'horizon', 'gain_relatif_pct', 'IC95_bas', 'IC95_haut',
            'plancher_graines_pct', 'mesurable', 'lecture']].copy()
    C2.columns = ['contraste', 'role', 'horizon', 'gain_relatif_pct', 'IC95_bas', 'IC95_haut',
                  'plancher_paires', 'mesurable_paires', 'lecture_paires']
    C2['plancher_apparie'] = sol; C2['mesurable_apparie'] = mes; C2['lecture_apparie'] = lec
    C2.to_csv(O / 'CONTRASTES_APPARIE_5.csv', index=False, encoding='utf-8-sig')
    # la ligne d interaction porte un texte explicatif dans 'lecture' : on compare donc 'mesurable'
    chg = C2[C2.mesurable_paires != C2.mesurable_apparie]
    print(f'\nlignes dont le verdict changerait sous le plancher apparie : {len(chg)} sur {len(C2)}')
    print(chg[['contraste', 'horizon', 'gain_relatif_pct', 'plancher_paires', 'plancher_apparie',
               'lecture_paires', 'lecture_apparie']].to_string(index=False))
