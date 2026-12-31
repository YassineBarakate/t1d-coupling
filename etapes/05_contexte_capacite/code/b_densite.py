"""Phase 0b : densite des origines de 3B et 3C, et plafond a retenir pour l'etape 5.

Densite = origines du sujet / duree couverte par ses origines, en jours.
  3B : les origines vont du pas 12 a la fin ; la duree couverte est toute l'etendue de l'enregistrement.
  3C : les origines commencent APRES le 14e jour valide (jfin) ; la duree couverte est ce qui reste.
Le plafond de 2000 par sujet n'a pas ete abaisse en 3C alors que la fenetre se raccourcissait : c'est la
densification soupconnee par le mandat. On la mesure ici avant de fixer le plafond de l'etape 5.
"""
from commun5 import *

PLAFOND_3BC = 2000


def table(etape, racine, part='TRAIN'):
    m = pd.read_pickle(racine / 'donnees_privees' / part / 'patients.pkl')
    P = pd.read_pickle(A3 / 'sorties/passe1_train.pkl').set_index(['s', 'i'])
    q = P.loc[list(zip(m.etude, m.id))]
    jours_total = ((q.dmax - q.dmin).dt.total_seconds() / 86400).to_numpy() + 1 / 288
    if 'jfin' in m:                       # 3C : la fenetre de calibration est retiree
        couverte = np.maximum(jours_total - (m.jfin.to_numpy() + 1), 1 / 288)
    else:
        couverte = jours_total
    d = pd.DataFrame(dict(etape=etape, etude=m.etude.to_numpy(), n=m.n.to_numpy(),
                          jours_total=jours_total, jours_couverts=couverte,
                          densite=m.n.to_numpy() / couverte, au_plafond=m.n.to_numpy() >= PLAFOND_3BC))
    return d


def resume(d):
    v = d.densite[d.n > 0]
    return dict(sujets=len(d), sans_origine=int((d.n == 0).sum()), origines=int(d.n.sum()),
                au_plafond=int(d.au_plafond.sum()), part_au_plafond=round(float(d.au_plafond.mean()), 4),
                jours_couverts_med=round(float(d.jours_couverts.median()), 1),
                densite_q25=round(float(v.quantile(.25)), 3), densite_med=round(float(v.median()), 3),
                densite_q75=round(float(v.quantile(.75)), 3), densite_moy=round(float(v.mean()), 3),
                densite_max=round(float(v.max()), 3))


if __name__ == '__main__':
    D3B, D3C = table('3B', B3), table('3C', C3)
    out = dict(plafond_3B_3C=PLAFOND_3BC, TRAIN_3B=resume(D3B), TRAIN_3C=resume(D3C))
    cible = float(D3B.densite[D3B.n > 0].median())
    # plafond de l'etape 5 : il ramene la densite mediane de 3C a celle de 3B
    j3c = D3C.jours_couverts.median()
    out['cible'] = dict(densite_mediane_3B=round(cible, 3), jours_couverts_med_3C=round(float(j3c), 1),
                        plafond_pour_densite_3B=int(round(cible * j3c)),
                        densite_mediane_3C=round(float(D3C.densite[D3C.n > 0].median()), 3),
                        rapport_3C_sur_3B=round(float(D3C.densite[D3C.n > 0].median()) / cible, 2))
    pd.concat([D3B, D3C]).to_csv(O / 'DENSITE_ORIGINES.csv', index=False, encoding='utf-8-sig')
    ecrire(S / 'DENSITE.json', out)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    for n, d in (('3B', D3B), ('3C', D3C)):
        print(n, 'densite par etude :', d[d.n > 0].groupby('etude').densite.median().round(3).to_dict())
