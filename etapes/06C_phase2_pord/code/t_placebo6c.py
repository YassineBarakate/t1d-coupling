"""Placebo APPARIE, lu AVANT tout contraste. python t_placebo6c.py

Le contraste principal compare deux MOYENNES de douze graines. Le temoin qui lui correspond est donc :
couper les douze graines d'un MEME bras en deux groupes de six, moyenner chaque groupe par sujet, et
contraster les deux moyennes. Rien ne distingue les deux groupes que l'initialisation, donc tout gain
mesure la est du bruit. C(12,6)/2 = 462 coupes non ordonnees, toutes parcourues, nombre declare dans
CONTRASTES_PREVUS_6C.json AVANT le premier entrainement.

Le temoin par PAIRES de graines, celui de la phase 2 de l'etape 5, est calcule aussi, pour que les deux
planchers soient rapportes cote a cote comme au complement 1 de l'etape 5. Le VERDICT OFFICIEL est celui
du plancher apparie, declare rang 1 dans les criteres preenregistres.

Ce script n'ouvre aucun contraste entre bras : il s'arrete avant. u_contrastes6c.py refuse de tourner
tant que sorties\\PLANCHER_6C.json n'existe pas.

Sorties : PLACEBO_APPARIE_6C.csv, sorties\\PLANCHER_6C.json
"""
from commun6c import *
from stat6c import contraste, verifier_identite, NB
from itertools import combinations


def coupes(graines, taille):
    """Les groupes a contraster deux a deux.

    taille = 1 : toutes les PAIRES de graines, une contre une — le temoin de la phase 2 de l'etape 5,
                 C(12,2) = 66 comparaisons.
    taille > 1 : les coupes NON ORDONNEES de l'ensemble en deux groupes de `taille`, ce qui exige
                 2 * taille == len(graines) — le temoin apparie, C(12,6)/2 = 462 comparaisons.
    """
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
    """MARD par sujet et par graine, par bras, depuis les npz de 6C."""
    det = {}
    for b in BRAS:
        f = (P / part / f'mard_sujets_{b}.npz')
        if not f.exists():
            continue
        Z = np.load(f)
        for key in Z.files:
            bras, nt, w, s = key.split('|')
            assert (int(nt), int(w)) == (NT, W), f'regime inattendu : {key}'
            det.setdefault(bras, {})[int(s)] = Z[key]
    return det


if __name__ == '__main__':
    p = verifier('PROTOCOLE_6C'); verifier_identite()
    prev = lire(O / 'CONTRASTES_PREVUS_6C.json')
    assert sha(O / 'CONTRASTES_PREVUS_6C.json') == p['contrastes_sha256'], 'les contrastes ont change'
    attendu = int(prev['criteres'][0]['coupes_a_parcourir'])
    assert int(p['coupes_placebo']) == attendu, 'le protocole et les contrastes ne declarent pas le meme nombre'
    graines = [int(s) for s in prev['graines']]
    nc = len(coupes(graines, len(graines) // 2))
    assert nc == attendu, f'{nc} coupes, {attendu} declarees'
    print(f'coupes appariees declarees : {attendu} | calculees : {nc} | graines : {len(graines)}')

    L = []; res = {}
    for part in ('DEV', 'VALIDATION'):
        det = mard(part)
        if not det:
            continue
        k = len(next(iter(next(iter(det.values())).values())))
        ix = np.random.default_rng(G).integers(0, k, (NB, k))     # memes tirages que les contrastes
        for bras in sorted(det):
            g = det[bras]
            assert sorted(g) == sorted(graines), f'{part}/{bras} : graines manquantes'
            for nom, taille in (('paires', 1), ('apparie_6c6', len(graines) // 2)):
                for A, B in coupes(graines, taille):
                    u = np.mean([g[s] for s in A], 0)[:, LONG].mean(1)
                    v = np.mean([g[s] for s in B], 0)[:, LONG].mean(1)
                    gg, lo, hi, pv, _ = contraste(u, v, ix)
                    L.append(dict(partition=part, temoin=nom, bras=bras, nt=NT, largeur=W,
                                  groupe_a='-'.join(map(str, A)), groupe_b='-'.join(map(str, B)),
                                  MARD_a=round(float(u.mean()), 5), MARD_b=round(float(v.mean()), 5),
                                  gain_relatif_pct=round(float(gg), 5), abs_gain_pct=round(abs(float(gg)), 5),
                                  IC_bas=round(float(lo), 5), IC_haut=round(float(hi), 5),
                                  nul_dans_IC=bool(lo <= 0 <= hi), sujets=k, tirages=NB))
            print(f'  {part} {bras} : {len(coupes(graines, 1))} paires et {nc} coupes 6c6', flush=True)
        res[part] = k

    T = pd.DataFrame(L)
    T.to_csv(O / 'PLACEBO_APPARIE_6C.csv', index=False, encoding='utf-8-sig')
    agr = T.groupby(['partition', 'temoin', 'bras']).abs_gain_pct.agg(
        plancher='max', mediane='median', q90=lambda v: float(np.percentile(v, 90)),
        comparaisons='count').reset_index()
    print()
    print(agr.to_string(index=False))

    out = dict(quand=maintenant(), lu_avant='tout contraste entre bras', sujets=res, tirages=NB,
               coupes_declarees=attendu, coupes_parcourues=nc,
               regle=prev['criteres'][0]['regle'], statut=prev['criteres'][0]['statut'],
               planchers={})
    for _, r in agr.iterrows():
        out['planchers'][f'{r.partition}|{r.temoin}|{r.bras}'] = dict(
            plancher=round(float(r.plancher), 5), mediane=round(float(r.mediane), 5),
            q90=round(float(r.q90), 5), comparaisons=int(r.comparaisons))
    for part in res:
        for tem in ('paires', 'apparie_6c6'):
            s = agr.query('partition == @part and temoin == @tem')
            out[f'plancher_retenu_{part}_{tem}'] = round(float(s.plancher.max()), 5)
    ecrire(S / 'PLANCHER_6C.json', out)
    print()
    print('plancher retenu (le pire des trois bras), en points de % de gain relatif :')
    for c, v in out.items():
        if c.startswith('plancher_retenu_'):
            print(f'  {c[16:]:22s} {v:.5f}')
