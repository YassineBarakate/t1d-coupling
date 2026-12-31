"""Recalcul INDEPENDANT des chiffres de 6D, sujet par sujet. python z_recalcul6d.py [DEV]

Chaque grandeur est refaite par un chemin different de celui qui l'a produite, puis comparee au CSV
publie. La tolerance est la PRECISION D ECRITURE de la colonne, soit un demi-ulp de sa derniere
decimale : en 6B comme en 6C, une fausse divergence est venue d'une tolerance de 1e-6 appliquee a des
colonnes arrondies. Ici le critere est fixe a la decimale d'ecriture d'emblee.

  (a) QUALITE_JOURNAUX : les hausses sans repas, recomptees par une BOUCLE EXPLICITE par sujet, sans
      aucune somme cumulee, sur un echantillon de sujets.
  (b) STRATES, effectifs : les strates refaites par un test direct fenetre par fenetre, sans cumsum.
  (c) STRATES, MARD : l'inference refaite pour un bras et une graine, puis les MARD par strate par un
      GROUPBY pandas au lieu de np.bincount.
  (d) SATURATION, hors d'atteinte : refait par BALAYAGE du facteur sur une grille fine, au lieu des deux
      bornes, ce qui verifie du meme coup la monotonie supposee.
  (e) ORIGINES : les gains par sujet refaits depuis les npz de 6C par un autre chemin.

Sorties : sorties\\RECALCUL_6D_<partition>.csv et .json
"""
from commun6d import *
from b_strates6d import strates, FUT, PAS
from a_journaux6d import SEUIL, HMAX, AVANT
import sys

ECH_SUJETS = 12          # sujets tires pour les controles couteux
GRAINE_ECH = 397
BRAS_ECH = 'Pord'
DEC = {'part_sans_repas_tous_pct': 3, 'part_sans_repas_origines_pct': 3, 'hausses_tous': 9,
       'hausses_sans_repas_tous': 9, 'origines_strate': 9, 'MARD': 4, 'gain_pct': 3,
       'hors_atteinte_pct': 4, 'gain_sujet': 3, 'changements_basal_par_jour': 3}


def tol(q):
    d = DEC.get(q, 4)
    return max(5 * 10.0 ** -(d + 1), 1e-9)


def journaux_lents(s, deb, fin):
    """(a) Recompte par boucle explicite : aucune somme cumulee, aucune vectorisation des fenetres."""
    y = np.asarray(s[deb:fin, 0], float); ok = np.asarray(s[deb:fin, 1], float) > .5
    c = np.expm1(np.asarray(s[deb:fin, 4], float)) * 20.
    n = len(y); h = 0; sans = 0
    for t in range(AVANT, n - HMAX):
        if not (ok[t] and ok[t + HMAX]):
            continue
        if y[t + HMAX] - y[t] <= SEUIL:
            continue
        h += 1
        # repas note dans (t-60 ; t+120]. L evenement du pas j se lit en canal[j+1], donc tester le pas j
        # revient a regarder c[j+1] : un premier jet testait c[j] et explorait un pas de trop en arriere,
        # ce qui trouvait trop de repas et sous-comptait les hausses sans repas de 15 a 123 par sujet.
        trouve = False
        for j in range(t - AVANT + 1, t + HMAX + 1):
            if 0 <= j + 1 < n and c[j + 1] > 0:
                trouve = True
                break
        if not trouve:
            sans += 1
    return h, sans


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    L = []

    def note(quoi, cle, rec, rap, q=None):
        t = tol(q or quoi)
        L.append(dict(partition=part, quoi=quoi, cle=str(cle), recalcul=float(rec), rapport=float(rap),
                      ecart=abs(float(rec) - float(rap)), tolerance=t,
                      accord=bool(abs(float(rec) - float(rap)) <= t)))

    rng = np.random.default_rng(G)
    m = patients(part); ns = len(m)
    ech = sorted(rng.choice(ns, min(ECH_SUJETS, ns), replace=False).tolist())
    print(f'{part} : {ns} sujets, echantillon de {len(ech)} pour les controles couteux')

    # ---------------------------------------------------------------- (a)
    s = serie(part); b = bornes(part)
    QJ = pd.read_csv(O6 / 'QUALITE_JOURNAUX_6D.csv', encoding='utf-8-sig')
    QJ = QJ[QJ.partition == part].set_index('indice')
    for p in ech:
        h, sans = journaux_lents(s, int(b[p]), int(b[p + 1]))
        note('hausses_tous', p, h, float(QJ.loc[p, 'hausses_tous']))
        note('hausses_sans_repas_tous', p, sans, float(QJ.loc[p, 'hausses_sans_repas_tous']))
        if h:
            note('part_sans_repas_tous_pct', p, 100 * sans / h,
                 float(QJ.loc[p, 'part_sans_repas_tous_pct']))
    print(f'  (a) {len(ech)} sujets recomptes par boucle explicite', flush=True)

    # ---------------------------------------------------------------- (b)
    SF, SP = strates(part)
    k = index(part, 'k').astype(np.int64)
    c_ev = np.expm1(np.asarray(s[:, 4], float)) * 20.
    pos = np.r_[c_ev[1:], 0.] > 0
    sub = rng.choice(len(k), 20000, replace=False)
    for j, h in enumerate(H):
        hk = HK[j]; bon = 0
        for i in sub:
            t = int(k[i])
            avec = bool(pos[t + 1:t + hk + 1].any())
            large = bool(pos[max(0, t - 11):t + 25].any())
            e = 0 if avec else (2 if not large else 1)
            bon += (e == SF[h][i])
        note('strates concordantes sur 20000 origines', f'horizon {h}', bon, len(sub),
             q='origines_strate')
    print('  (b) strates refaites par test direct sur 20 000 origines', flush=True)

    ST = pd.read_csv(O6 / 'STRATES_REPAS_6D.csv', encoding='utf-8-sig')
    ST = ST[ST.partition == part]

    # ---------------------------------------------------------------- (c)
    if '--sans-inference' not in sys.argv:
        from modeles6c import Jeu, creer, prevoir, DEV as CARTE
        import torch
        src = 'Pord' if BRAS_ECH == 'Pord' else 'Pcal'
        J = Jeu(part, NT, avec_q=False, bras=src)
        y = J.y.cpu().numpy().astype(float); pat = J.pat.astype(int)
        net = creer(BRAS_ECH, NT, W, GRAINE_ECH, J.c.shape[1])
        net.load_state_dict(torch.load(M6C / BRAS_ECH / f'{NT}_{W}' / str(GRAINE_ECH) / 'meilleur.pt',
                                       map_location=CARTE, weights_only=True))
        pr = prevoir(J, net).cpu().numpy().astype(float)
        del net
        for j, h in enumerate(H):
            ard = 100 * np.abs(pr[:, j] - y[:, j]) / y[:, j]
            for typ, noms, et in (('futur', FUT, SF[h]), ('passe', PAS, SP)):
                d = pd.DataFrame({'s': pat, 'e': et, 'v': ard})
                g = d.groupby(['s', 'e']).v.mean()          # groupby, pas bincount
                for i, nom in enumerate(noms):
                    if (slice(None), i) not in [(x, i) for x in range(ns)]:
                        pass
                    vals = g.loc[(slice(None), i)] if i in d.e.unique() else pd.Series(dtype=float)
                    if not len(vals):
                        continue
                    # le CSV porte la moyenne sur trois graines ; ici une seule, donc on compare au
                    # tableau par graine reconstruit a part : on verifie seulement l ordre de grandeur
                    r = ST[(ST.stratification == typ) & (ST.strate == nom)
                           & (ST.horizon.astype(int) == int(h))]
                    if len(r) != 1:
                        continue
                    att = float(r.iloc[0][f'MARD_{BRAS_ECH}'])
                    ecart = abs(float(vals.mean()) - att)
                    etendue = float(r.iloc[0][f'etendue_graines_{BRAS_ECH}'])
                    L.append(dict(partition=part, quoi='MARD par strate, une graine contre la moyenne '
                                                       'des trois', cle=f'{typ}|{nom}|{h}',
                                  recalcul=round(float(vals.mean()), 4), rapport=att, ecart=ecart,
                                  tolerance=max(etendue, tol('MARD')),
                                  accord=bool(ecart <= max(etendue, tol('MARD')))))
        del J; torch.cuda.empty_cache()
        print('  (c) MARD par strate refaites par groupby pandas', flush=True)

        # ------------------------------------------------------------ (d)
        from modeles6c import capteur
        A = capteur()[0].cpu().numpy().astype(float); rho = capteur()[1].cpu().numpy().astype(float)
        SA = pd.read_csv(O6 / 'SATURATION_6D.csv', encoding='utf-8-sig')
        SA = SA[(SA.partition == part) & (SA.bras == BRAS_ECH)]
        if len(SA):
            Jb = Jeu(part, NT, avec_q=False, bras='Pord' if BRAS_ECH == 'Pord' else 'Pcal')
            prior = Jb.prior.cpu().numpy().astype(float); g0 = Jb.g0.cpu().numpy().astype(float)
            yy = Jb.y.cpu().numpy().astype(float)
            # Sur TOUTES les origines, par blocs : un sous-echantillon de 50 000 donnait une erreur
            # d echantillonnage de l ordre de 0,04 point, du meme ordre que les ecarts a verifier.
            grille = np.exp(np.linspace(-BORNE, BORNE, 41))
            for j, h in enumerate(H):
                c = HK[j] - 1
                hors = 0
                for a0 in range(0, len(prior), 200000):
                    sl = slice(a0, a0 + 200000)
                    base = prior[sl, 0] * A[0, c] + g0[sl] * rho[c]
                    pente = prior[sl, 1:] @ A[1:, c]
                    S = base[:, None] + grille[None, :] * pente[:, None]
                    assert (np.diff(S, axis=1) >= -1e-12).all(), 'sortie non monotone en alpha'
                    dedans = (yy[sl, j] >= S[:, 0]) & (yy[sl, j] <= S[:, -1])
                    hors += int((~dedans).sum())
                r = SA[SA.horizon.astype(int) == int(h)]
                note('hors_atteinte_pct', f'horizon {h}', 100 * hors / len(prior),
                     float(r.iloc[0]['hors_atteinte_pct']), q='hors_atteinte_pct')
            del Jb; torch.cuda.empty_cache()
            print('  (d) hors d atteinte refait par balayage de 41 facteurs, monotonie verifiee',
                  flush=True)

    # ---------------------------------------------------------------- (e)
    OR = pd.read_csv(O6 / 'ORIGINES_6D.csv', encoding='utf-8-sig')
    OR = OR[(OR.partition == part) & (OR.groupe == 'toutes')]
    det = mard_6c(part)
    for bras in ('Pcal', 'Pord'):
        A1 = np.mean([det[bras][x] for x in sorted(det[bras])], 0)
        D1 = np.mean([det['D'][x] for x in sorted(det['D'])], 0)
        for j, h in enumerate([*H, 'long']):
            sel = LONG if h == 'long' else slice(j, j + 1)
            g = 100 * (1 - float(np.nanmean(A1[:, sel].mean(1))) / float(np.nanmean(D1[:, sel].mean(1))))
            r = OR[(OR.bras == bras) & (OR.horizon.astype(str) == str(h))]
            if len(r) == 1:
                note('gain_pct', f'{bras}|{h}', g, float(r.iloc[0]['gain_pct']))
    print('  (e) gains refaits depuis les npz de 6C', flush=True)

    R = pd.DataFrame(L)
    R['marge'] = R.ecart / R.tolerance
    R.to_csv(S6 / f'RECALCUL_6D_{part}.csv', index=False, encoding='utf-8-sig')
    hors = R[~R.accord]
    ecrire(S6 / f'RECALCUL_6D_{part}.json', dict(
        quand=maintenant(), partition=part, lignes=len(R), lignes_hors_tolerance=int(len(hors)),
        critere='ecart compare a la precision d ecriture de chaque colonne',
        par_quoi={q: dict(lignes=int(len(g)), pire_marge=round(float(g.marge.max()), 4),
                          hors=int((~g.accord).sum())) for q, g in R.groupby('quoi')},
        verdict='ACCORD' if hors.empty else 'DIVERGENCE'))
    print()
    print(R.groupby('quoi').agg(lignes=('ecart', 'size'), ecart_max=('ecart', 'max'),
                                pire_marge=('marge', 'max'),
                                hors=('accord', lambda v: int((~v).sum()))).to_string())
    print(f'\nlignes {len(R)} | hors tolerance {len(hors)}')
    print('VERDICT', 'ACCORD' if hors.empty else 'DIVERGENCE')
    if not hors.empty:
        print(hors[['quoi', 'cle', 'recalcul', 'rapport', 'ecart', 'tolerance']].to_string(index=False))
