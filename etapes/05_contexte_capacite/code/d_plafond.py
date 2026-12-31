"""Phase 0b, decision : plafond d'origines par sujet pour l'etape 5, et masque `retenu.npy`.

3C a garde le plafond de 2000 de 3B alors que sa fenetre s'etait raccourcie de 365 a 259 jours medians :
la densite mediane est passee de 5,42 a 7,68 origines par jour, soit x1,42. L'etape 5 raccourcit encore
la fenetre (7 jours de contexte en plus), donc un plafond inchange densifierait davantage.
On choisit le plafond qui ramene la densite MEDIANE de TRAIN a celle de 3B.
DEV n'est pas plafonne, comme en 3B et 3C.
"""
from commun5 import *

CIBLE = 'densite mediane de 3B'


def densites(m, cap):
    n = np.minimum(m.origines_avant_plafond.to_numpy(), cap)
    j = np.maximum(m.jours_couverts.to_numpy(), 1.)
    v = n[n > 0] / j[n > 0]
    return v, int(n.sum())


if __name__ == '__main__':
    ref = lire(S / 'DENSITE.json')['TRAIN_3B']['densite_med']
    m = pd.read_pickle(D / 'TRAIN' / 'patients.pkl')
    grille = np.arange(200, 2501, 5)
    med = np.array([np.median(densites(m, c)[0]) for c in grille])
    cap = int(grille[np.argmin(abs(med - ref))])
    v, tot = densites(m, cap)
    v2000, tot2000 = densites(m, 2000)
    # masque des origines retenues : sous-echantillonnage regulier par sujet, comme 3B et 3C
    pat = np.load(D / 'TRAIN' / 'pat.npy'); ret = np.zeros(len(pat), bool)
    for p in np.unique(pat):
        i = np.flatnonzero(pat == p)
        ret[i if len(i) <= cap else i[np.linspace(0, len(i) - 1, cap).round().astype(int)]] = True
    np.save(D / 'TRAIN' / 'retenu.npy', ret)
    np.save(D / 'DEV' / 'retenu.npy', np.ones(len(np.load(D / 'DEV' / 'pat.npy')), bool))
    mD = pd.read_pickle(D / 'DEV' / 'patients.pkl'); vD, _ = densites(mD, 10 ** 9)
    out = dict(cible=CIBLE, densite_mediane_3B=ref, plafond_retenu=cap, origines_TRAIN=int(ret.sum()),
               TRAIN=dict(densite_med=round(float(np.median(v)), 3), densite_q25=round(float(np.percentile(v, 25)), 3),
                          densite_q75=round(float(np.percentile(v, 75)), 3), densite_max=round(float(v.max()), 3),
                          au_plafond=int((m.origines_avant_plafond >= cap).sum()), sujets=len(m),
                          sans_origine=int((m.origines_avant_plafond == 0).sum()),
                          jours_couverts_med=round(float(m.jours_couverts.median()), 1)),
               si_plafond_2000=dict(densite_med=round(float(np.median(v2000)), 3), origines=tot2000),
               DEV=dict(sujets=len(mD), origines=int(mD.n.sum()), sans_plafond=True,
                        densite_med=round(float(np.median(vD)), 3),
                        jours_couverts_med=round(float(mD.jours_couverts.median()), 1)),
               ecart_3C=dict(origines_3C_TRAIN=1328106, origines_3C_DEV=899138,
                             sujets_TRAIN_sans_origine=int((m.origines_avant_plafond == 0).sum()),
                             cause='k >= 2016 et toute la fenetre d une semaine apres le 14e jour valide'))
    ecrire(S / 'PLAFOND.json', out)
    d5 = pd.DataFrame(dict(etape='5', etude=m.etude, n=np.minimum(m.origines_avant_plafond, cap),
                           jours_total=m.jours_total.astype(float), jours_couverts=m.jours_couverts,
                           densite=np.minimum(m.origines_avant_plafond, cap) / np.maximum(m.jours_couverts, 1.),
                           au_plafond=m.origines_avant_plafond >= cap))
    pd.concat([pd.read_csv(O / 'DENSITE_ORIGINES.csv', encoding='utf-8-sig'), d5]) \
        .to_csv(O / 'DENSITE_ORIGINES.csv', index=False, encoding='utf-8-sig')
    print(json.dumps(out, indent=1, ensure_ascii=False))
