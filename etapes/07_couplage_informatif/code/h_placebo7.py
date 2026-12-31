"""Placebo APPARIE, lu AVANT tout contraste entre bras. python h_placebo7.py

Le contraste principal compare deux MOYENNES de douze graines. Le temoin qui lui correspond est donc :
couper les douze graines d'un MEME bras en deux groupes de six, moyenner chaque groupe par sujet, et
contraster les deux moyennes. Rien ne distingue les deux groupes que l'initialisation, donc tout gain
mesure la est du bruit. C(12,6)/2 = 462 coupes non ordonnees, nombre declare dans
CONTRASTES_PREVUS_7.json AVANT le premier entrainement. Le temoin par PAIRES, celui de la phase 2 de
l'etape 5, est calcule a cote pour que les deux planchers soient rapportes ensemble.

UNE DIFFERENCE AVEC 6C, DECLAREE ICI AVANT TOUTE LECTURE. 6C ne calculait le plancher que sur la
fenetre 60-90-120 et l'appliquait tel quel aux sept horizons. L'etape 7 a un contraste principal A
5 MINUTES (le no 2), ou un plancher mesure sur la fenetre longue n'a pas de sens : le plancher est
donc calcule POUR CHACUNE des huit fenetres. Les deux colonnes figurent dans le CSV et dans le JSON
— `plancher_fenetre`, employe par i_contrastes7.py, et `plancher_long`, celui de 6C — et le rapport
dira si une ligne change de verdict selon l'un ou l'autre.

Ce script n'ouvre aucun contraste entre bras : il s'arrete avant. i_contrastes7.py refuse de tourner
tant que sorties\\PLANCHER_7.json n'existe pas.

Sorties : PLACEBO_APPARIE_7.csv, sorties\\PLANCHER_7.json
"""
from commun7 import *
from stat6c import contraste, verifier_identite, NB
from itertools import combinations

FEN = [('60-90-120', LONG), *[(str(h), slice(j, j + 1)) for j, h in enumerate(H)]]


def coupes(graines, taille):
    """taille = 1 : les C(12,2) = 66 paires. taille = 6 : les C(12,6)/2 = 462 coupes non ordonnees."""
    g = sorted(graines); out = []
    if taille == 1:
        return [((a,), (b,)) for a, b in combinations(g, 2)]
    assert 2 * taille == len(g), 'une coupe en deux groupes egaux exige 2 * taille = len(graines)'
    for a in combinations(g, taille):
        b = tuple(x for x in g if x not in a)
        if a < b:
            out.append((a, b))
    return out


def mard(part):
    """MARD par sujet et par graine, par bras, depuis les npz de l'etape 7."""
    garde_validation_7(part)
    det = {}
    for b in BRAS:
        f = P / part / f'mard_sujets_{b}.npz'
        if not f.exists():
            continue
        Z = np.load(f)
        for cle in Z.files:
            bras, nt, w, s = cle.split('|')
            assert (int(nt), int(w)) == (NT, W), f'regime inattendu : {cle}'
            det.setdefault(bras, {})[int(s)] = Z[cle]
    return det


if __name__ == '__main__':
    p = verifier('PROTOCOLE_7'); verifier_identite()
    prev = lire(V / 'CONTRASTES_PREVUS_7.json')
    assert sha(V / 'CONTRASTES_PREVUS_7.json') == p['contrastes_sha256'], 'les contrastes ont change'
    graines = sorted(GRAINES)
    nc = len(coupes(graines, len(graines) // 2))
    assert nc == COUPES_PLACEBO == int(p['coupes_placebo']), f'{nc} coupes, {COUPES_PLACEBO} declarees'
    print(f'coupes appariees declarees : {COUPES_PLACEBO} | calculees : {nc} | graines : {len(graines)}')

    L = []; res = {}
    for part in ('DEV', 'VALIDATION'):
        try:
            det = mard(part)
        except ValidationFermee as e:
            print(f'  {part} : {e}')
            continue
        if not det:
            continue
        k = len(next(iter(next(iter(det.values())).values())))
        ix = np.random.default_rng(G).integers(0, k, (NB, k))     # memes tirages que les contrastes
        for bras in sorted(det):
            g = det[bras]
            assert sorted(g) == graines, f'{part}/{bras} : graines manquantes'
            for nom, taille in (('paires', 1), ('apparie_6c6', len(graines) // 2)):
                for A, B in coupes(graines, taille):
                    uA = np.mean([g[s] for s in A], 0); uB = np.mean([g[s] for s in B], 0)
                    for fn, sel in FEN:
                        u, v = uA[:, sel].mean(1), uB[:, sel].mean(1)
                        gg, lo, hi, pv, _ = contraste(u, v, ix)
                        L.append(dict(partition=part, temoin=nom, bras=bras, fenetre=fn,
                                      nt=NT, largeur=W,
                                      groupe_a='-'.join(map(str, A)), groupe_b='-'.join(map(str, B)),
                                      MARD_a=round(float(u.mean()), 5), MARD_b=round(float(v.mean()), 5),
                                      gain_relatif_pct=round(float(gg), 5),
                                      abs_gain_pct=round(abs(float(gg)), 5),
                                      IC_bas=round(float(lo), 5), IC_haut=round(float(hi), 5),
                                      nul_dans_IC=bool(lo <= 0 <= hi), sujets=k, tirages=NB))
            print(f'  {part} {bras} : 66 paires et {nc} coupes 6c6 sur {len(FEN)} fenetres', flush=True)
        res[part] = k

    T = pd.DataFrame(L)
    cf = O / 'PLACEBO_APPARIE_7.csv'
    if cf.exists():
        anc = pd.read_csv(cf, encoding='utf-8-sig')
        T = pd.concat([anc[~anc.partition.isin(res)], T], ignore_index=True)
    T.to_csv(cf, index=False, encoding='utf-8-sig')

    agr = T.groupby(['partition', 'temoin', 'bras', 'fenetre']).abs_gain_pct.agg(
        plancher='max', mediane='median', q90=lambda v: float(np.percentile(v, 90)),
        comparaisons='count').reset_index()
    print()
    print(agr[agr.temoin == 'apparie_6c6'].to_string(index=False))

    out = dict(quand=maintenant(), lu_avant='tout contraste entre bras', sujets=res, tirages=NB,
               coupes_declarees=COUPES_PLACEBO, coupes_parcourues=nc,
               regle=prev['analyse']['un'],
               difference_avec_6C='6C ne calculait le plancher que sur la fenetre 60-90-120 et '
                                  'l appliquait aux sept horizons. L etape 7 ayant un contraste '
                                  'principal a 5 min, le plancher est calcule pour chacune des huit '
                                  'fenetres. Les deux sont rapportes : plancher_fenetre (employe) et '
                                  'plancher_long (celui de 6C).',
               planchers={})
    for _, r in agr.iterrows():
        out['planchers'][f'{r.partition}|{r.temoin}|{r.bras}|{r.fenetre}'] = dict(
            plancher=round(float(r.plancher), 5), mediane=round(float(r.mediane), 5),
            q90=round(float(r.q90), 5), comparaisons=int(r.comparaisons))
    for part in res:
        for tem in ('paires', 'apparie_6c6'):
            for fn, _ in FEN:
                s = agr.query('partition == @part and temoin == @tem and fenetre == @fn')
                out[f'plancher_retenu|{part}|{tem}|{fn}'] = round(float(s.plancher.max()), 5)
    ecrire(S / 'PLANCHER_7.json', out)
    print()
    print('plancher retenu (le pire des trois bras), en points de % de gain relatif :')
    for c, v in out.items():
        if c.startswith('plancher_retenu|'):
            print(f'  {c[16:]:28s} {v:.5f}')
