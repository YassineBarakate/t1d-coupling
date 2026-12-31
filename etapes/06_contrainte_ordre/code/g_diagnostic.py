"""DIAGNOSTIC du NO-GO : d ou vient l amplitude ? python g_diagnostic.py [partition]

Hors verrou. Ne revise aucun seuil, ne produit aucun bras : explique seulement par quel levier le
prior sous contrainte obtient son amplitude, puisque c est ce levier qui fait echouer la condition 2.

Trois lectures, toutes sur les parametres DEJA calibres, sans reoptimisation :

  1. Substitution de SG. On remplace SG par sa valeur physiologique par defaut (Kinetics.SG = 0,02,
     soit dix fois la borne basse) en gardant kappa_I, kappa_M et Gref du prior contraint, et on
     remesure. Si l amplitude s effondre, elle venait de SG et non des deux gains.
  2. Substitution reciproque. On prend le prior de 3C et on lui impose le SG du prior contraint.
     Si l amplitude apparait, SG suffit a lui seul.
  3. Balayage de SG a parametres figes, pour la forme de la dependance.

Ecrit sorties\\DIAGNOSTIC_SG.json et sorties\\DIAGNOSTIC_SG.csv.
"""
from commun6 import *
from b_mesures import trajectoire, reponses_signees, defauts_ordre, SENS_OK
import v3_core as v3, v5_final as v5
import sys

SG_PHYSIO = .02            # valeur par defaut de Kinetics, employee par tout le code de reference
BALAYAGE = (.002, .004, .008, .012, .02, .03, .04)
MARGE = .30                # celle du verrou ; relue et verifiee ci-dessous


def mesure(theta, basal):
    """Sensibilite a 1 U et reponse signee a 50 g, par le chemin de mesure de l etape."""
    kin = v5.replace(v3.K, SG=float(theta[3]))
    b, _ = trajectoire(theta, kin, basal, minutes=300.)
    u, _ = trajectoire(theta, kin, basal, bolus=1., minutes=300.)
    r = reponses_signees(theta, basal)
    return float((b - u).max()), float(r['glucides_50g_a_120min'])


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'TRAIN'
    p = verifier('PROTOCOLE_6_PHASE1')
    assert abs(float(p['contrainte']['marge_mmol_par_L']) - MARGE) < 1e-12
    assert abs(v3.K.SG - SG_PHYSIO) < 1e-12, v3.K.SG

    tag = f"r{float(p['poids']['principal']):g}"
    thC = np.asarray(np.load(D / tag / f'{part}_CAL' / 'theta_ORDRE.npy'), float)   # sous contrainte
    th3 = np.asarray(np.load(cal_3c(part) / 'theta_PCAL.npy'), float)              # 3C
    bas = pd.read_pickle(cal_3c(part) / 'patients.pkl').basal_median_U_par_min.to_numpy(float)
    n = len(thC)
    assert len(th3) == n == len(bas)

    L = []
    for i in range(n):
        a = thC[i].copy()
        b = a.copy(); b[3] = SG_PHYSIO                    # (1) contraint, SG remis a 0,02
        c = th3[i].copy()
        d = c.copy(); d[3] = a[3]                         # (2) 3C, SG du prior contraint
        row = dict(indice=i)
        for nom, t in (('contraint', a), ('contraint_SG_physio', b), ('troisC', c),
                       ('troisC_SG_contraint', d)):
            s, g = mesure(t, float(bas[i]))
            row[f'sens_{nom}'] = round(s, 6)
            row[f'g50_{nom}'] = round(g, 6)
            row[f'defaut_{nom}'] = round(float(defauts_ordre(t, float(bas[i]), MARGE).sum()), 6)
        L.append(row)
    T = pd.DataFrame(L)
    T.to_csv(S / 'DIAGNOSTIC_SG.csv', index=False, encoding='utf-8-sig')

    def bloc(nom):
        s = T[f'sens_{nom}']
        return dict(mediane_sensibilite_1U=round(float(s.median()), 4),
                    part_dans_0p5_6=round(float(((s >= SENS_OK[0]) & (s <= SENS_OK[1])).mean()), 4),
                    mediane_glucides_50g_a_120min=round(float(T[f'g50_{nom}'].median()), 4),
                    mediane_defaut_ordre=round(float(T[f'defaut_{nom}'].median()), 4))

    # (3) Balayage a kappa_I, kappa_M, Gref figes au prior contraint, sur le sujet median de SG.
    med = int(np.argsort(thC[:, 0])[n // 2])
    bal = []
    for sg in BALAYAGE:
        t = thC[med].copy(); t[3] = sg
        s, g = mesure(t, float(bas[med]))
        bal.append(dict(SG=sg, sensibilite_1U=round(s, 4), glucides_50g_a_120min=round(g, 4),
                        defaut_ordre=round(float(defauts_ordre(t, float(bas[med]), MARGE).sum()), 4)))

    bascontr = thC[:, 3] <= BORNES[3, 0] * 1.01
    j = dict(date=maintenant(), partition=part, sujets=n, poids=tag, marge=MARGE,
             SG_physiologique=SG_PHYSIO, borne_basse_SG=float(BORNES[3, 0]),
             avertissement='diagnostic hors verrou : aucun seuil revise, aucun bras entraine',
             prior_contraint=bloc('contraint'),
             prior_contraint_SG_remis_a_0p02=bloc('contraint_SG_physio'),
             prior_3C=bloc('troisC'),
             prior_3C_avec_SG_du_contraint=bloc('troisC_SG_contraint'),
             SG_a_la_borne_basse=dict(
                 part=round(float(bascontr.mean()), 4),
                 Gref_median_si_a_la_borne=round(float(np.median(thC[bascontr, 2])), 4),
                 Gref_median_sinon=round(float(np.median(thC[~bascontr, 2])), 4)),
             balayage_sujet_median=bal)
    ecrire(S / 'DIAGNOSTIC_SG.json', j)
    print(json.dumps(j, ensure_ascii=False, indent=1))
