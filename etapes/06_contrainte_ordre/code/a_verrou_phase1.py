"""Preenregistrement de la phase 1 : contrainte d'ordre, marge, poids, seuils GO / NO-GO.

A LANCER AVANT TOUT RECALIBRAGE. verrou() refuse une seconde ecriture. Tout ce qui pourrait etre
ajuste apres coup est fige ici : la marge, le ou les poids, les instants, les doses, et les deux seuils
du verrou GO / NO-GO.

python a_verrou_phase1.py
"""
from commun6 import *
from b_mesures import INSTANTS, GLUCIDES, INSULINE, SENS_OK

MARGE = 0.30                 # mmol/L par pas d'ordre, propose par le mandat
POIDS = (100., 1., 10.)      # rapport de poids ordre / donnees ; le PREMIER est le run principal
FICHIERS = ('commun6.py', 'b_mesures.py', 'c_calibrer_ordre.py', 'd_mesurer.py', 'e_verdict.py',
            'v3_core.py', 'v5_final.py')

if __name__ == '__main__':
    verrou_3b('DECOUPAGE_3B_LOCK'); verrou_3b('PARAMETRES_POPULATION_LOCK')
    d = decoupage()
    x = dict(
        etape='6', phase='1', date=maintenant(),
        question='la contrainte d ordre rend-elle le prior physiologiquement plausible ?',
        reference_litterature='Zou et al., ICML 2024 ; Cai et al. 2026 : ces travaux contraignent '
                              'l ORDRE des effets et ne fournissent aucune valeur cible',
        contrainte=dict(
            forme='penalite a charnieres sur l ordre des reponses, sans aucune valeur cible',
            marge_mmol_par_L=MARGE,
            motif_marge='un dixieme de la reponse clinique attendue a 50 g (+3,41 mmol/L), valeur '
                        'proposee par le mandat et declaree avant tout calcul',
            instants_min=list(INSTANTS),
            doses_glucides_g=list(GLUCIDES), ordre_glucides='Gp(100) > Gp(50) > Gp(0)',
            doses_insuline_U=list(INSULINE), ordre_insuline='Gp(3) < Gp(1) < Gp(0)',
            defauts=12, formule='somme des max(0, marge - ecart) sur les paires consecutives et les '
                               'trois instants',
            etat_initial='Gp = Gs = 9 mmol/L, cascades vides, basal constant au debit median du patient '
                         '- identique au protocole de plausibilite de 3C',
            trajectoire='reference_solution (DOP853), le meme solveur que la mesure : la penalite porte '
                        'donc exactement sur la grandeur mesuree',
            aucun_terme_d_amplitude=True),
        poids=dict(
            rapports=list(POIDS), principal=POIDS[0],
            definition='residu de charniere = w * defaut / marge, avec w = sqrt(r * n_donnees / 12), '
                       'de sorte que le rapport r soit le poids total de l ordre rapporte a celui des '
                       'donnees, independamment du nombre d origines du patient',
            motif_du_principal='la phase 1 demande si la contrainte PEUT rendre le prior plausible : '
                               'c est une question de faisabilite dans les bornes de P5, donc le run '
                               'principal laisse l ordre dominer. Les rapports 1 et 10 sont rapportes '
                               'a titre de sensibilite, et tous trois figureront au rapport.',
            perte='huber, f_scale 0.15, inchangee par rapport a 3C ; elle s applique aussi aux residus '
                  'de charniere, ce qui les adoucit sans en changer le sens'),
        calibration=dict(
            base='3C\\code\\b_calibration.py, repris sans modification sauf le terme d ordre',
            objectif='I0 de P5, least_squares, Huber 0.15 sur l erreur relative, 7 horizons',
            fenetre_jours_valides=JOURS_CAL, bornes=dict(zip(NOMS, BORNES.tolist())),
            departs='trois, dont les valeurs de population de 3B',
            sujets={p: int(sum(d['effectifs'][p].values())) for p in ('TRAIN', 'DEV', 'VALIDATION')},
            donnees='3C\\donnees_privees\\<PART>_CAL, en LECTURE SEULE'),
        mesure=dict(
            chemin_unique='b_mesures.py mesure les DEUX priors, sans contrainte et avec : c est la '
                          'condition pour que l ecart entre les deux colonnes veuille dire quelque chose',
            protocole_3c='reference_solution depuis Gp=Gs=9 mmol/L, basal median, cascades vides ; '
                         'ecart maximal NON SIGNE a la trajectoire sans evenement',
            reponses_signees='Gp(dose, t) - Gp(0, t) aux instants 60, 90 et 120 min',
            bornes_sensibilite=list(SENS_OK),
            reproduction_3c='verifiee avant ce verrou : part de sensibilite 22,84 %, mediane de la part '
                            'des evenements 1,0544, kappa_I 17,39 % et kappa_M 21,26 % a une borne sur '
                            'TRAIN, identiques au chiffre pres aux valeurs de 3C'),
        verrou_go_nogo=dict(
            GO='part de sensibilite dans [0,5 ; 6] mmol/L/U > 50 % ET part a une borne < 10 % pour '
               'kappa_I, kappa_M et SG, simultanement',
            seuil_sensibilite=0.50, seuil_borne=0.10,
            partition_de_reference='TRAIN, comme les chiffres de 3C repris par le mandat',
            NO_GO='ecrire DECISION_6.md, livrer la phase 1, et S ARRETER. Ne pas lancer la phase 2.',
            non_renegociables=True),
        ecarts_au_mandat=[
            'Le mandat annonce SG a une borne 19,40 % ; la valeur du projet est 19,83 % (rapport de 3C) '
            'et elle est reproduite ici au chiffre pres. Les six autres chiffres du tableau concordent.',
            'Le mandat annonce une reponse a 50 g de +0,63 mmol/L et a 1 U de -0,17 mmol/L. Ces deux '
            'valeurs ne figurent nulle part dans le depot et ne peuvent pas etre reproduites : 3C ne '
            'simule jamais 50 g et mesure un maximum NON SIGNE sur 300 min. Les reponses signees '
            'mesurees ici sont rapportees en regard, avec leur protocole.',
            'Le mandat annonce TRAIN 774 sujets ; le verrou de 3B donne TRAIN 696, DEV 77, '
            'VALIDATION 137. Decoupage de l etape 5 conserve, sur decision de l utilisateur.',
            'Le poids du terme d ordre n est pas fixe par le mandat : il est declare ici.'],
        code_sha256={f: sha(O / 'code' / f) for f in FICHIERS if (O / 'code' / f).exists()},
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'])
    print(verrou('PROTOCOLE_6_PHASE1', x))
    print(json.dumps(x, ensure_ascii=False, indent=1))
