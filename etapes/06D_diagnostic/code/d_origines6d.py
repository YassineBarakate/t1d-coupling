"""Test 3 : le basal futur des pompes automatiques. python d_origines6d.py

EXPLORATOIRE. Aucun seuil n'est preenregistre et rien n'est conclu ici.

Le prior suppose le basal futur CONSTANT : `c_series.variables` ne lui passe que `u = bk[k-1]/5`, le
basal du pas precedant l'origine, et `v5.quadrature_components` le tient constant sur les 24 pas. Chez un
sujet en boucle fermee, le basal futur est une loi de retroaction sur la glycemie, donc cette hypothese
est fausse et son erreur croit avec l'horizon.

RESERVE, a lire avant les chiffres : l'origine d'etude confond le dispositif, l'epoque, le protocole et la
population. Un ecart entre origines SUGGERE sans etablir. Pire, sur DEV la modalite d'administration est
TOTALEMENT confondue avec l'etude (Loop : 61 sujets sur 61 en AID ; ReplaceBG : 14 sur 15 en SAP), donc
stratifier par modalite ne distingue rien de plus que stratifier par etude. C'est pourquoi la variable
continue ci-dessous compte davantage.

VARIABLE CONTINUE, moins confondue : le nombre de changements de basal par jour, mesure sur la serie
(canal 5 = basal[t-1] * 12), et la correlation entre basal et glycemie. Ces deux variables separent les
sujets A L INTERIEUR du groupe en boucle fermee, ce que l'origine d'etude ne fait pas.

Source de l'origine d'etude : `patients.pkl` de l'etape 5, dont l'ordre de lignes EST l'index `pat`.
`DENSITE_ORIGINES.csv`, que le mandat cite, ne porte pas cet index et ne permet donc pas l'appariement
sujet par sujet ; patients.pkl en est la source.

Aucun identifiant n'est ecrit : seuls un indice de sujet et des agregats figurent.

Sorties : ORIGINES_6D.csv, sorties\\ORIGINES_6D.json
"""
from commun6d import *


def basal_par_sujet(part):
    """Changements de basal par jour, part de pas a basal nul, correlation basal-glycemie."""
    s = serie(part); b = bornes(part); m = patients(part)
    out = []
    for p in range(len(m)):
        d0, d1 = int(b[p]), int(b[p + 1])
        bas = np.asarray(s[d0:d1, 5], float) / 12.
        g = np.asarray(s[d0:d1, 0], float); ok = np.asarray(s[d0:d1, 1], float) > .5
        jours = (d1 - d0) / 288.
        chg = int(np.count_nonzero(np.diff(bas) != 0))
        r = float('nan')
        if ok.sum() > 100 and np.std(bas[ok]) > 0 and np.std(g[ok]) > 0:
            r = float(np.corrcoef(bas[ok], g[ok])[0, 1])
        out.append(dict(indice=p, etude=m.etude.iloc[p], jours=round(jours, 2),
                        changements_basal_par_jour=round(chg / jours, 3) if jours > 0 else None,
                        valeurs_basal_distinctes=int(len(np.unique(np.round(bas, 6)))),
                        part_basal_nul=round(float((bas == 0).mean()), 4),
                        corr_basal_glycemie=round(r, 4) if np.isfinite(r) else None))
    return pd.DataFrame(out)


def gains_par_sujet(part):
    """Gain relatif par sujet de chaque bras contre D, moyenne sur les douze graines de 6C."""
    det = mard_6c(part)
    Mo = {b: np.mean([g[s] for s in sorted(g)], 0) for b, g in det.items() if b in BRAS}
    out = {}
    for bras in ('Pcal', 'Pord'):
        for j, h in enumerate([*H, 'long']):
            sel = LONG if h == 'long' else slice(j, j + 1)
            a = Mo[bras][:, sel].mean(1); d = Mo['D'][:, sel].mean(1)
            out[(bras, str(h))] = 100 * (1 - a / d)
    return out, Mo


def rho(u, v):
    u = np.asarray(u, float); v = np.asarray(v, float)
    msk = np.isfinite(u) & np.isfinite(v)
    if msk.sum() < 3:
        return None, None, int(msk.sum())
    pe = float(np.corrcoef(u[msk], v[msk])[0, 1])
    sp = float(np.corrcoef(pd.Series(u[msk]).rank(), pd.Series(v[msk]).rank())[0, 1])
    return round(pe, 4), round(sp, 4), int(msk.sum())


if __name__ == '__main__':
    L = []; res = dict(quand=maintenant(), statut='EXPLORATOIRE, rien n est preenregistre',
                       reserve='l origine d etude confond dispositif, epoque, protocole et population ; '
                               'sur DEV la modalite est totalement confondue avec l etude',
                       par_partition={})
    for part in ('DEV', 'VALIDATION'):
        B = basal_par_sujet(part); G, Mo = gains_par_sujet(part)
        m = patients(part)
        assert len(B) == len(Mo['D']), f'{part} : {len(B)} sujets de serie, {len(Mo["D"])} de 6C'
        mod = m.insulin_delivery_modality.to_numpy()
        for j, h in enumerate([*H, 'long']):
            sel = LONG if h == 'long' else slice(j, j + 1)
            for bras in ('Pcal', 'Pord'):
                g = G[(bras, str(h))]
                for grp, msk in [('toutes', np.ones(len(B), bool)),
                                 *[(f'etude {e}', (B.etude == e).to_numpy())
                                   for e in sorted(B.etude.unique())],
                                 *[(f'modalite {q}', mod == q) for q in sorted(set(mod))]]:
                    if msk.sum() == 0:
                        continue
                    a = Mo[bras][msk][:, sel].mean(1); d = Mo['D'][msk][:, sel].mean(1)
                    L.append(dict(partition=part, groupe=grp, bras=bras, horizon=str(h),
                                  sujets=int(msk.sum()),
                                  MARD_D=round(float(np.nanmean(d)), 4),
                                  MARD_bras=round(float(np.nanmean(a)), 4),
                                  gain_pct=round(100 * float(1 - np.nanmean(a) / np.nanmean(d)), 3),
                                  gain_median_par_sujet=round(float(np.nanmedian(g[msk])), 3),
                                  changements_basal_median=round(
                                      float(B.changements_basal_par_jour[msk].median()), 2)))
        # ---- correlations avec les variables continues
        c = {}
        for bras in ('Pcal', 'Pord'):
            for h in [*H, 'long']:
                g = G[(bras, str(h))]
                for var in ('changements_basal_par_jour', 'corr_basal_glycemie',
                            'valeurs_basal_distinctes'):
                    pe, sp, n = rho(B[var].to_numpy(float), g)
                    c[f'{bras}|{h}|{var}'] = dict(pearson=pe, spearman=sp, n=n)
                # dans le seul groupe en boucle fermee, ou l etude ne distingue plus rien
                msk = (mod == 'AID')
                pe, sp, n = rho(B.changements_basal_par_jour.to_numpy(float)[msk], g[msk])
                c[f'{bras}|{h}|changements_basal_AID_seuls'] = dict(pearson=pe, spearman=sp, n=n)
        res['par_partition'][part] = dict(
            sujets=len(B), par_etude=B.etude.value_counts().to_dict(),
            par_modalite=pd.Series(mod).value_counts().to_dict(),
            confusion_etude_modalite=pd.crosstab(B.etude, mod).to_dict(),
            basal=dict(changements_par_jour=dict(
                mediane=round(float(B.changements_basal_par_jour.median()), 2),
                min=round(float(B.changements_basal_par_jour.min()), 2),
                max=round(float(B.changements_basal_par_jour.max()), 2),
                par_etude={e: round(float(g.changements_basal_par_jour.median()), 2)
                           for e, g in B.groupby('etude')})),
            correlations=c)
        B.insert(0, 'partition', part)
        L2 = B
        fb = O6 / 'BASAL_SUJETS_6D.csv'
        if fb.exists():
            anc = pd.read_csv(fb, encoding='utf-8-sig')
            L2 = pd.concat([anc[anc.partition != part], B], ignore_index=True)
        L2.to_csv(fb, index=False, encoding='utf-8-sig')
        print(f'  {part} : {len(B)} sujets | changements de basal par jour, mediane '
              f'{B.changements_basal_par_jour.median():.2f} '
              f'[{B.changements_basal_par_jour.min():.2f} ; {B.changements_basal_par_jour.max():.2f}]')
    T = pd.DataFrame(L)
    T.to_csv(O6 / 'ORIGINES_6D.csv', index=False, encoding='utf-8-sig')
    ecrire(S6 / 'ORIGINES_6D.json', res)

    print()
    for part in ('DEV', 'VALIDATION'):
        print(f'--- {part} : gain de Pord contre D par groupe, en %')
        q = T[(T.partition == part) & (T.bras == 'Pord')]
        print(q.pivot(index='horizon', columns='groupe', values='gain_pct').reindex(
            [*[str(h) for h in H], 'long']).to_string())
        print()
    print('--- correlation du gain de Pord avec les changements de basal par jour')
    for part in ('DEV', 'VALIDATION'):
        c = res['par_partition'][part]['correlations']
        for h in ('30', '60', '120', 'long'):
            a = c[f'Pord|{h}|changements_basal_par_jour']; b = c[f'Pord|{h}|changements_basal_AID_seuls']
            print(f'  {part:11s} h={h:>4s} : tous {a["pearson"]} (n={a["n"]}) | '
                  f'AID seuls {b["pearson"]} (n={b["n"]})')
