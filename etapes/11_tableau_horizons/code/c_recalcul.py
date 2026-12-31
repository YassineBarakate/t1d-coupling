"""Recalcul INDEPENDANT de chaque chiffre du tableau. python c_recalcul.py

Trois passes, aucune ne reutilise une fonction de a_tableau.py :

(a) Chaque ligne de TABLEAU_HORIZONS.csv est re-derivee depuis son fichier source. Les quartiles sont
    recalcules par un TRI EXPLICITE avec interpolation lineaire, pas par np.percentile ; la moyenne
    entre sujets par une boucle, pas par .mean() sur l axe. Tolerance 1e-12 : meme donnee, chemin
    distinct.

(b) Chaque ligne de TABLEAU_GAINS.csv : gain, test t, IC de Student et Holm reecrits a la main.

(c) CHAQUE NOMBRE IMPRIME DANS TABLEAU_HORIZONS.md est relu dans le markdown et compare au CSV a LA
    DECIMALE D ECRITURE — trois decimales au tableau 1, deux au tableau 2. C est cette passe-la qui
    repond a la regle du mandat, et elle attrape une erreur de mise en page, pas seulement de calcul.

Sortie : sorties\\RECALCUL_TABLEAU.json
"""
import os
import json
import re
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import stats

B = Path(os.environ['T1D_SORTIES'])
O = B / 'T1D_V6_TABLEAU_HORIZONS'
S = O / 'sorties'
E6C, E6E, E7 = (B / f'T1D_V6_ETAPE_{x}' for x in ('6C', '6E', '7'))
GRAINES = (101, 149, 263, 397, 541, 647, 659, 673, 727, 787, 829, 983)
ORD = ['5', '10', '15', '30', '60', '90', '120', '60-90-120']
H = [5, 10, 15, 30, 60, 90, 120]
L = []


def ctrl(nom, ecrit, lu, tol):
    e = abs(float(ecrit) - float(lu))
    L.append(dict(controle=nom, ecrit=float(ecrit), recalcule=float(lu), ecart=e, tolerance=tol,
                  marge=e / tol if tol else 0., accord=bool(e <= tol)))


def quantile_a_la_main(v, q):
    """Tri explicite + interpolation lineaire, comme la methode 'linear' : independant de np.percentile."""
    x = sorted(float(t) for t in v)
    if len(x) == 1:
        return x[0]
    pos = q * (len(x) - 1)
    i = int(pos); r = pos - i
    return x[i] if i >= len(x) - 1 else x[i] * (1 - r) + x[i + 1] * r


def moyenne_a_la_main(v):
    t = 0.
    for x in v:
        t += float(x)
    return t / len(v)


def et_a_la_main(v):
    m = moyenne_a_la_main(v)
    t = 0.
    for x in v:
        t += (float(x) - m) ** 2
    return (t / (len(v) - 1)) ** .5


def colonnes(m, fen):
    """(sujets, 7) -> (sujets,) pour la fenetre demandee, par indexation explicite."""
    if fen == '60-90-120':
        return np.array([(r[4] + r[5] + r[6]) / 3 for r in m])
    return np.array([r[H.index(int(fen))] for r in m])


def charge(bras, part):
    f = ((E6C if bras == 'Pord' else E7) / 'donnees_privees' / part /
         f'mard_sujets_{bras}.npz')
    Z = np.load(f)
    return np.stack([Z[f'{bras}|288|64|{s}'] for s in GRAINES])


if __name__ == '__main__':
    T = pd.read_csv(S / 'TABLEAU_MARD.csv', encoding='utf-8-sig')
    G = pd.read_csv(S / 'TABLEAU_GAINS.csv', encoding='utf-8-sig')
    T6E = pd.read_csv(E6E / 'BALAYAGE_AMPLITUDE_6E.csv', encoding='utf-8-sig')
    NU = T6E[np.isclose(T6E.alpha, 1.0)].copy()
    NU['fen'] = NU.horizon.astype(int).map(lambda h: '60-90-120' if h == -1 else str(h))

    # ---------------------------------------------------------------- (a)
    cache = {}
    for _, r in T.iterrows():
        part, fen, b = r.partition, str(r.horizon), r.predicteur
        tag = f'(a) {part} | {fen} | {b}'
        if b.startswith('prior nu'):
            q = NU[(NU.partition == part) & (NU.bras == b.split()[-1]) & (NU.fen == fen)]
            assert len(q) == 1
            ctrl(tag + ' | moyenne', r.moyenne, float(q.MARD_par_sujet.iloc[0]), 1e-12)
            for c in ('mediane', 'q1', 'q3', 'et_graines'):
                assert pd.isna(r[c]), f'{tag} : {c} devrait etre vide'
            continue
        if b == 'persistance':
            if (part, b) not in cache:
                f = E7 / 'donnees_privees' / part / 'mard_sujets_persistance.npz'
                Z = np.load(f); cache[(part, b)] = Z[Z.files[0]][None, :, :]
            M = cache[(part, b)]
        else:
            if (part, b) not in cache:
                cache[(part, b)] = charge(b, part)
            M = cache[(part, b)]
        # moyenne des graines, sujet par sujet, a la main
        moy_gr = np.array([[moyenne_a_la_main([M[g][i][j] for g in range(len(M))])
                            for j in range(7)] for i in range(M.shape[1])])
        v = colonnes(moy_gr, fen)
        ctrl(tag + ' | moyenne', r.moyenne, moyenne_a_la_main(v), 1e-12)
        ctrl(tag + ' | mediane', r.mediane, quantile_a_la_main(v, .5), 1e-12)
        ctrl(tag + ' | q1', r.q1, quantile_a_la_main(v, .25), 1e-12)
        ctrl(tag + ' | q3', r.q3, quantile_a_la_main(v, .75), 1e-12)
        ctrl(tag + ' | min', r['min'], min(v), 1e-12)
        ctrl(tag + ' | max', r['max'], max(v), 1e-12)
        if len(M) > 1:
            par_g = [moyenne_a_la_main(colonnes(M[g], fen)) for g in range(len(M))]
            ctrl(tag + ' | et_graines', r.et_graines, et_a_la_main(par_g), 1e-12)
        else:
            assert pd.isna(r.et_graines), f'{tag} : et_graines devrait etre vide'
    print(f'  (a) {len(T)} lignes du tableau 1 re-derivees')

    # ---------------------------------------------------------------- (b)
    cacheD = {}
    for part in ('DEV', 'VALIDATION'):
        M = charge('D', part)
        cacheD[part] = (np.array([[moyenne_a_la_main([M[g][i][j] for g in range(12)])
                                   for j in range(7)] for i in range(M.shape[1])]), M)
    for b in ('persistance', 'Pcal', 'Pord', 'Pin', 'prior nu Pcal', 'prior nu Pord'):
        for part in ('DEV', 'VALIDATION'):
            bloc = G[(G.partition == part) & (G.contraste == f'{b} contre D')]
            ps = []
            for _, r in bloc.iterrows():
                fen = str(r.horizon)
                tag = f'(b) {part} | {b} contre D | {fen}'
                Dmoy, Dgr = cacheD[part]
                d = moyenne_a_la_main(colonnes(Dmoy, fen))
                if b.startswith('prior nu'):
                    q = NU[(NU.partition == part) & (NU.bras == b.split()[-1]) & (NU.fen == fen)]
                    a = float(q.MARD_par_sujet.iloc[0])
                elif b == 'persistance':
                    Z = np.load(E7 / 'donnees_privees' / part / 'mard_sujets_persistance.npz')
                    a = moyenne_a_la_main(colonnes(Z[Z.files[0]], fen))
                else:
                    Mb = charge(b, part)
                    am = np.array([[moyenne_a_la_main([Mb[g][i][j] for g in range(12)])
                                    for j in range(7)] for i in range(Mb.shape[1])])
                    a = moyenne_a_la_main(colonnes(am, fen))
                ctrl(tag + ' | MARD_a', r.MARD_a, a, 1e-12)
                ctrl(tag + ' | MARD_D', r.MARD_D, d, 1e-12)
                ctrl(tag + ' | gain', r.gain_relatif_pct, 100 * (1 - a / d), 1e-12)
                if b in ('Pcal', 'Pord', 'Pin'):
                    Mb = charge(b, part)
                    ga = [100 * (1 - moyenne_a_la_main(colonnes(Mb[g], fen))
                                 / moyenne_a_la_main(colonnes(Dgr[g], fen))) for g in range(12)]
                    m = moyenne_a_la_main(ga); sd = et_a_la_main(ga)
                    se = sd / 12 ** .5; tc = float(stats.t.ppf(.975, 11))
                    pv = float(2 * stats.t.sf(abs(m / se), 11))
                    ctrl(tag + ' | t_gain', r.t_gain_moyen_pct, m, 1e-12)
                    ctrl(tag + ' | t_ecart_type', r.t_ecart_type, sd, 1e-12)
                    ctrl(tag + ' | t_IC_bas', r.t_IC_bas, m - tc * se, 1e-12)
                    ctrl(tag + ' | t_IC_haut', r.t_IC_haut, m + tc * se, 1e-12)
                    ctrl(tag + ' | t_p_brut', r.t_p_brut, pv, 1e-12)
                    ctrl(tag + ' | t_positives', r.t_graines_positives,
                         sum(1 for x in ga if x > 0), 0.5)
                    ctrl(tag + ' | t_negatives', r.t_graines_negatives,
                         sum(1 for x in ga if x < 0), 0.5)
                    if fen != '60-90-120':
                        ps.append((fen, pv, float(r.t_p_holm)))
            if ps:
                pv = [x[1] for x in ps]; o = sorted(range(len(pv)), key=lambda i: pv[i])
                c = [0.] * len(pv); courant = 0.
                for rang, i in enumerate(o):
                    courant = max(courant, (len(pv) - rang) * pv[i])
                    c[i] = min(1., courant)
                for (fen, _, ecrit), calc in zip(ps, c):
                    ctrl(f'(b) {part} | {b} contre D | {fen} | t_p_holm', ecrit, calc, 1e-12)
    print(f'  (b) {len(G)} lignes du tableau 2 re-derivees')

    # ---------------------------------------------------------------- (c) le markdown lui-meme
    md = (O / 'TABLEAU_HORIZONS.md').read_text(encoding='utf-8').splitlines()
    COURT = {'persistance': 'persistance', 'D': 'D', 'Pcal': 'Pcal', 'Pord': 'Pord', 'Pin': 'Pin',
             'prior nu Pcal': 'prior nu Pcal', 'prior nu Pord': 'prior nu Pord'}
    inv = {v: k for k, v in COURT.items()}
    MOTS = {'—', 'non calculé', 'sans objet', 'sans graine', ''}

    def nb(t):
        t = t.replace('**', '').strip()
        if t in MOTS:
            return None
        return float(t.replace(',', '.').replace('+', ''))

    part = None; section = 0; lus = 0
    for ligne in md:
        if ligne.startswith('## 1.'):
            section = 1
        elif ligne.startswith('## 2.'):
            section = 2
        elif ligne.startswith('## 3.'):
            section = 0
        if ligne.startswith('### '):
            part = ligne[4:].strip()
        if not (section and ligne.startswith('| ') and part in ('DEV', 'VALIDATION')):
            continue
        ch = [x.strip() for x in ligne.strip().strip('|').split('|')]
        if section == 1:
            if len(ch) != 7 or ch[0] not in ORD or ch[1] not in inv:
                continue
            b = inv[ch[1]]
            r = T[(T.partition == part) & (T.horizon.astype(str) == ch[0])
                  & (T.predicteur == b)].iloc[0]
            for col, txt in zip(('moyenne', 'et_graines', 'mediane', 'q1', 'q3'), ch[2:]):
                v = nb(txt)
                if v is None:
                    continue
                ctrl(f'(c) md T1 {part} | {ch[0]} | {b} | {col}', v, r[col], 0.0005 + 1e-9)
                lus += 1
        else:
            if len(ch) != 7 or not ch[0].endswith(' contre D') or ch[1] not in ORD:
                continue
            b = inv[ch[0][:-len(' contre D')].strip()]
            r = G[(G.partition == part) & (G.contraste == f'{b} contre D')
                  & (G.horizon.astype(str) == ch[1])].iloc[0]
            for col, txt in zip(('gain_relatif_pct', 't_gain_moyen_pct'), ch[2:4]):
                v = nb(txt)
                if v is None:
                    continue
                ctrl(f'(c) md T2 {part} | {ch[1]} | {b} | {col}', v, r[col], 0.005 + 1e-9)
                lus += 1
            m = re.match(r'\[([^;]+);([^\]]+)\]', ch[4])
            if m:
                ctrl(f'(c) md T2 {part} | {ch[1]} | {b} | IC bas', nb(m.group(1)), r.t_IC_bas,
                     0.005 + 1e-9)
                ctrl(f'(c) md T2 {part} | {ch[1]} | {b} | IC haut', nb(m.group(2)), r.t_IC_haut,
                     0.005 + 1e-9)
                lus += 2
            m = re.match(r'^(\d+) / (\d+)$', ch[6])
            if m:
                ctrl(f'(c) md T2 {part} | {ch[1]} | {b} | graines +', int(m.group(1)),
                     r.t_graines_positives, 0.5)
                ctrl(f'(c) md T2 {part} | {ch[1]} | {b} | graines -', int(m.group(2)),
                     r.t_graines_negatives, 0.5)
                lus += 2
    print(f'  (c) {lus} nombres relus dans le markdown et compares au CSV')

    # ---------------------------------------------------------------- (d) le livrable, forme longue
    LG = pd.read_csv(O / 'TABLEAU_HORIZONS.csv', encoding='utf-8-sig')
    vus = 0
    for _, r in LG.iterrows():
        src = T if r.tableau.startswith('1') else G
        if r.tableau.startswith('1'):
            q = src[(src.partition == r.partition) & (src.horizon.astype(str) == str(r.horizon))
                    & (src.predicteur == r.predicteur)]
        else:
            q = src[(src.partition == r.partition) & (src.horizon.astype(str) == str(r.horizon))
                    & (src.contraste == f'{r.predicteur} contre D')]
        assert len(q) == 1, f'(d) {r.tableau} {r.partition} {r.horizon} {r.predicteur} : {len(q)}'
        att = q[r.mesure].iloc[0]
        if pd.isna(att) and pd.isna(r.valeur):
            assert r.statut in ('non calcule', 'sans objet', 'hors correction de Holm'), \
                f'(d) case vide sans statut : {r.predicteur} {r.mesure}'
            vus += 1
            continue
        ctrl(f'(d) long | {r.tableau[0]} | {r.partition} | {r.horizon} | {r.predicteur} | {r.mesure}',
             r.valeur, att, 1e-12)
        vus += 1
    print(f'  (d) {vus} cases du livrable TABLEAU_HORIZONS.csv confrontees aux tableaux larges')

    R = pd.DataFrame(L)
    mauvais = R[~R.accord]
    json.dump(dict(quand=pd.Timestamp.now().isoformat(timespec='seconds'),
                   controles=len(R), hors_tolerance=len(mauvais),
                   pire_marge=round(float(R.marge.max()), 6),
                   nombres_relus_dans_le_markdown=lus,
                   regle='(a) et (b) : chemin de code distinct, tolerance 1e-12. (c) : tolerance a la '
                         'decimale d ecriture du markdown, 3 decimales au tableau 1 et 2 au tableau 2.',
                   verdict='ACCORD' if mauvais.empty else 'DIVERGENCE',
                   divergences=[dict(x) for _, x in mauvais.iterrows()][:40]),
              open(S / 'RECALCUL_TABLEAU.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print()
    print(f'{len(R)} controles, {len(mauvais)} hors tolerance, pire marge {R.marge.max():.4f} '
          f'-> {"ACCORD" if mauvais.empty else "DIVERGENCE"}')
    if not mauvais.empty:
        print(mauvais[['controle', 'ecrit', 'recalcule', 'ecart', 'tolerance']].to_string(index=False))
