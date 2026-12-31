"""TEST B, stratification : le degat de `Pord` se concentre-t-il la ou l'insuline active est forte ?
python e_insuline6e.py [DEV|VALIDATION]

A NE LANCER QU'APRES d_premisse6e.py : la stratification n'a de sens que si la premisse tient.

EXPLORATOIRE. Aucun seuil n'est preenregistre et rien n'est conclu ici.

Deux stratifications, celles du mandat :
  * TERCILES de l'action insulinique a l'origine, c'est-a-dire l'etat X, qui est z[:, 3] et non
    z[:, 0] (voir l'en-tete de commun6e.py sur l'ordre des etats de cascade). Bornes calculees sur
    la partition, consignees par d_premisse6e.py.
  * CROISEMENT tercile x realite : hausse observee, y(t+h) - y(t) > 3 mmol/L, contre le reste.
    Six cases, dont celle qui porte l'hypothese : tercile HAUT et HAUSSE OBSERVEE.

Par case et par horizon : le gain de `Pord` contre `D`, celui de `Pcal` contre `D` (temoin, qui doit
etre plus plat), le rapport d'amplitude du prior nu et la part de mouvement de mauvais sens.

Le gain est compare A L'INTERIEUR de chaque case, jamais entre cases : une fenetre a hausse observee
est plus difficile pour tous les bras. Les MARD sont agregees par sujet puis moyennees sur les sujets,
comme en 6C, et moyennees sur trois graines (149, 397, 101), comme en 6D. L'etendue entre graines est
rapportee a chaque ligne : une difference entre cases qui tombe sous elle n'est pas lisible.

AUCUN RESEAU N'EST ENTRAINE : les reseaux de 6C sont lus tels quels, en lecture seule.

Sorties : INSULINE_STRATES_6E.csv, sorties\\INSULINE_STRATES_6E_<partition>.json
"""
from commun6e import *
from modeles6c import Jeu, creer, prevoir, DEV as CARTE
import v5_final as v5, v3_core as core, torch, sys

TER = ('X bas', 'X moyen', 'X haut')
CAS = tuple(f'{t} | {r}' for t in TER for r in ('hausse', 'reste'))
# Trois graines suffisent a un diagnostic, dit le mandat, Â« les douze ne sont necessaires que si une
# difference entre strates est de l'ordre du bruit entre graines â€” dans ce cas, le dire et etendre Â».
# Le premier passage a trois graines a montre que les cellules a HAUSSE OBSERVEE, qui portent 2,7 %
# des origines a 30 min, ont une etendue entre graines de 2,4 a 3,4 points de MARD, superieure au
# degat mesure. Elles ne sont donc pas lisibles a trois graines, et le script se lance aux DOUZE.
# `python e_insuline6e.py <partition> 3` revient au passage a trois graines.
TOUTES = (149, 263, 397, 541, 659, 787, 101, 647, 673, 727, 829, 983)


def cellules(part, base):
    """base = 'par_sujet' (principale) ou 'global' (lecture litterale du mandat)."""
    Z = np.load(S6 / f'STRATES_INSULINE_{part}.npz')
    cle = 'tercile_X_par_sujet' if base == 'par_sujet' else 'tercile_X'
    ter = Z[cle].astype(np.int64); hau = Z['hausse'].astype(np.int64)
    # croisement : 0..5 = tercile * 2 + (0 si hausse, 1 sinon), un tableau par horizon
    cro = {h: (ter * 2 + (1 - hau[:, j])).astype(np.int8) for j, h in enumerate(H)}
    return ter.astype(np.int8), cro, Z['bornes_X'], hau


def mard_par_cellule(ard, pat, et, k, ns):
    cle = pat.astype(np.int64) * k + et.astype(np.int64)
    som = np.bincount(cle, ard, ns * k).reshape(ns, k)
    nb = np.bincount(cle, None, ns * k).reshape(ns, k)
    with np.errstate(all='ignore'):
        return np.where(nb > 0, 100 * som / np.maximum(nb, 1), np.nan), nb


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    assert (S6 / f'STRATES_INSULINE_{part}.npz').exists(), 'lancer d_premisse6e.py d abord'
    GR = GRAINES_DIAG if (len(sys.argv) > 2 and sys.argv[2] == '3') else TOUTES
    print(f'  {len(GR)} graines : {list(GR)}')
    BASES = ('par_sujet', 'global')
    CEL = {b: cellules(part, b) for b in BASES}
    ter = {b: CEL[b][0] for b in BASES}; cro = {b: CEL[b][1] for b in BASES}
    bx = CEL['global'][2]
    m = patients(part); ns = len(m)
    pat = index(part, 'pat').astype(int)
    print(f'{part} : {ns} sujets, {len(pat)} origines ; bornes globales de X '
          f'{bx[0]:.6f} / {bx[1]:.6f}')
    for b in BASES:
        for j, h in enumerate(H):
            if h not in (30, 60):
                continue
            c = np.bincount(cro[b][h], minlength=6)
            print(f'  {b:9s} h={h:>3} : ' + '  '.join(f'{CAS[i]} {c[i]:>7d}' for i in range(6)))

    A, rho = v5.sensor_matrix(core.K.tauC)
    res = {}; forme = {}
    jeu = None; src_en_cours = None
    for bras in BRAS:
        src = 'Pord' if bras == 'Pord' else 'Pcal'
        if src != src_en_cours:
            del jeu; jeu = None; torch.cuda.empty_cache()
            jeu = Jeu(part, NT, avec_q=False, bras=src); src_en_cours = src
            y = jeu.y.cpu().numpy().astype(float); g0 = jeu.g0.cpu().numpy().astype(float)
            nu = jeu.prior.cpu().numpy().astype(float) @ A[:, HK - 1] + g0[:, None] * rho[HK - 1]
            forme[src] = nu
        for g in GR:
            rd = M6C / bras / f'{NT}_{W}' / str(g)
            net = creer(bras, NT, W, g, jeu.c.shape[1])
            net.load_state_dict(torch.load(rd / 'meilleur.pt', map_location=CARTE, weights_only=True))
            pr = prevoir(jeu, net).cpu().numpy().astype(float)
            del net
            for j, h in enumerate(H):
                ard = np.abs(pr[:, j] - y[:, j]) / y[:, j]
                for b in BASES:
                    res[(bras, g, b, 'tercile', h)] = mard_par_cellule(ard, pat, ter[b], 3, ns)
                    res[(bras, g, b, 'croisement', h)] = mard_par_cellule(ard, pat, cro[b][h], 6, ns)
            print(f'  {bras:5s} graine {g:4d} fait', flush=True)
        torch.cuda.empty_cache()
    del jeu; torch.cuda.empty_cache()

    L = []; detail = {}
    for b in BASES:
      for typ, noms, lab in (('tercile', TER, ter[b]), ('croisement', CAS, None)):
        for j, h in enumerate(H):
            e = lab if lab is not None else cro[b][h]
            nb = res[('D', GR[0], b, typ, h)][1]
            for i, nom in enumerate(noms):
                sel = e == i
                ligne = dict(partition=part, base_terciles=b, stratification=typ, cellule=nom,
                             horizon=int(h),
                             sujets=int(np.isfinite(
                                 res[('D', GR[0], b, typ, h)][0][:, i]).sum()),
                             origines=int(nb[:, i].sum()), graines=len(GR))
                col = {}
                for bras in BRAS:
                    Z = np.stack([res[(bras, g, b, typ, h)][0][:, i] for g in GR])
                    col[bras] = np.nanmean(Z, axis=1)          # une valeur par graine
                    ligne[f'MARD_{bras}'] = round(float(np.mean(col[bras])), 4)
                    ligne[f'etendue_graines_{bras}'] = round(
                        float(col[bras].max() - col[bras].min()), 4)
                for bras in ('Pcal', 'Pord'):
                    pg = 100 * (1 - col[bras] / col['D'])
                    dp = col[bras] - col['D']            # degat en POINTS de MARD, par graine
                    ligne[f'gain_{bras}_pct'] = round(float(100 * (1 - np.mean(col[bras])
                                                                   / np.mean(col['D']))), 3)
                    ligne[f'gain_{bras}_etendue_graines'] = round(float(pg.max() - pg.min()), 3)
                    ligne[f'degat_{bras}_points'] = round(float(np.mean(dp)), 4)
                    # etendue de la DIFFERENCE entre graines : c'est elle qui dit si une case a
                    # faible effectif est lisible, et non l'etendue de chaque MARD prise a part
                    ligne[f'degat_{bras}_points_etendue_graines'] = round(
                        float(dp.max() - dp.min()), 4)
                # forme du prior nu DANS la cellule
                mr = y[sel, j] - g0[sel]
                for src in ('Pcal', 'Pord'):
                    mp = forme[src][sel, j] - g0[sel]
                    ligne[f'rapport_amplitude_{src}'] = round(
                        float(np.median(np.abs(mp)) / max(np.median(np.abs(mr)), 1e-12)), 4) \
                        if sel.any() else None
                    ligne[f'mauvais_sens_{src}_pct'] = round(
                        100 * float((np.sign(mp) != np.sign(mr)).mean()), 3) if sel.any() else None
                L.append(ligne)
                detail[(b, typ, int(h), nom)] = {x: col[x].tolist() for x in BRAS}
    T = pd.DataFrame(L)
    f = O6 / 'INSULINE_STRATES_6E.csv'
    if f.exists():
        anc = pd.read_csv(f, encoding='utf-8-sig')
        T = pd.concat([anc[anc.partition != part], T], ignore_index=True)
    T.to_csv(f, index=False, encoding='utf-8-sig')

    q = T[T.partition == part]
    for b in BASES:
        for typ, noms, val in (('tercile', TER, 'gain_Pord_pct'), ('tercile', TER, 'degat_Pord_points'),
                               ('croisement', CAS, 'gain_Pord_pct'),
                               ('croisement', CAS, 'degat_Pord_points'),
                               ('croisement', CAS, 'mauvais_sens_Pord_pct'),
                               ('croisement', CAS, 'degat_Pcal_points')):
            print()
            print(f'--- {part} / terciles {b} / {typ} : {val}')
            r = q[(q.base_terciles == b) & (q.stratification == typ)]
            print(r.pivot(index='horizon', columns='cellule',
                          values=val).reindex(list(H))[list(noms)].to_string())

    ecrire(S6 / f'MARD_PAR_CELLULE_6E_{part}.json', dict(
        quand=maintenant(), partition=part, graines=list(GR),
        contenu='MARD par sujet moyennee sur les sujets, UNE VALEUR PAR GRAINE, par cellule',
        detail={f'{b}|{t}|{h}|{n}': v for (b, t, h, n), v in detail.items()}))
    ecrire(S6 / f'INSULINE_STRATES_6E_{part}.json', dict(
        quand=maintenant(), partition=part, statut='EXPLORATOIRE, rien n est preenregistre',
        graines=list(GR), bornes_tercile_X_global=[float(v) for v in bx],
        definition=dict(
            action_insulinique='X = kappa_I * z[:, 3] ; kappa_I est constant dans un sujet, donc '
                               'les terciles PAR SUJET de z[:, 3] sont ceux de X',
            base_par_sujet='terciles dans chaque sujet : chaque sujet est dans les trois cellules',
            base_global='terciles sur toutes les origines : trie en partie les sujets',
            hausse=f'y(t+h) - y(t) > {HAUSSE} mmol/L'),
        lecture={f'{b}|{typ}|{bras}': {str(h): {nom: dict(
            gain=float(q[(q.base_terciles == b) & (q.stratification == typ)
                         & (q.horizon == int(h)) & (q.cellule == nom)][f'gain_{bras}_pct'].iloc[0]),
            degat_points=float(q[(q.base_terciles == b) & (q.stratification == typ)
                                 & (q.horizon == int(h))
                                 & (q.cellule == nom)][f'degat_{bras}_points'].iloc[0]),
            degat_points_etendue_graines=float(
                q[(q.base_terciles == b) & (q.stratification == typ) & (q.horizon == int(h))
                  & (q.cellule == nom)][f'degat_{bras}_points_etendue_graines'].iloc[0]),
            origines=int(q[(q.base_terciles == b) & (q.stratification == typ)
                           & (q.horizon == int(h)) & (q.cellule == nom)]['origines'].iloc[0]))
            for nom in noms} for h in H}
            for b in BASES for typ, noms in (('tercile', TER), ('croisement', CAS))
            for bras in ('Pcal', 'Pord')}))

