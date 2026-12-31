"""Verrou de preenregistrement de l'etape 6B. python a_verrou_6b.py

A executer AVANT tout recalibrage. Fige : le protocole, les cinq conditions et leurs seuils, la regle
de choix du poids principal, la valeur imposee a SG, et les empreintes SHA-256 de tous les scripts.

Le verrou n'est jamais reecrit. Toute correction posterieure est consignee dans
verrous\\CORRECTIONS_APRES_VERROU_6B.json avec les deux empreintes.
"""
from commun6b import *
from b_mesures import INSTANTS as INSTANTS_DOC, GLUCIDES as GLUCIDES_DOC, INSULINE as INSULINE_DOC

MARGE = .30                    # identique a la phase 1 de l'etape 6, non rediscutee
POIDS = (1., 10., 100.)          # les trois rapports de la phase 1 ; le principal est choisi par regle
FICHIERS = ('commun6.py', 'commun6b.py', 'b_mesures.py', 'c_calibrer_sg_fixe.py', 'd_mesurer6b.py',
            'e_verdict6b.py', 'f_recalcul6b.py', 'v3_core.py', 'v5_final.py')

CONDITIONS = {
    '1': dict(libelle='part des sujets respectant l ordre, tolerance 1e-3 mmol/L sur la somme des '
                      '12 defauts a charnieres', seuil=.95, sens='>=', grandeur='part_ordre_respecte_tol'),
    '2': dict(libelle='part des sujets de sensibilite a 1 U dans [0,5 ; 6] mmol/L/U', seuil=.90,
              sens='>=', grandeur='part_sensibilite_dans_0p5_6'),
    '3': dict(libelle='part a une borne, pour kappa_I ET pour kappa_M, chacun', seuil=.10, sens='<',
              grandeur=['kappa_I', 'kappa_M']),
    '4': dict(libelle='part a une borne, pour Gref', seuil=.10, sens='<', grandeur='Gref'),
    '4bis': dict(libelle='Gref median dans [5 ; 12] mmol/L ET au moins 90 % des sujets dans [4 ; 16]',
                 seuil_mediane=[5., 12.], seuil_part=.90, domaine_large=[4., 16.],
                 sens='les deux', grandeur='Gref'),
    '5': dict(libelle='reponse mediane a 50 g de glucides, a 120 min, dans [1,7 ; 6,8] mmol/L',
              seuil=[1.7, 6.8], sens='dans', grandeur='glucides_50g_a_120min'),
}

REGLE_POIDS = dict(
    enonce='le poids principal est le PLUS FAIBLE des trois rapports qui satisfait la condition 1, '
           'evaluee sur TRAIN. Les conditions 2 a 5 sont ensuite jugees sur ce poids-la, et sur lui '
           'seul.',
    si_aucun='NO-GO sur la condition 1 ; le rapport le dit et nomme l ecart du meilleur des trois.',
    ordre_d_examen=[1., 10., 100.],
    non_renegociable=True,
    motif='la phase 1 a montre que le rapport 1 donne la meilleure amplitude (3,4747 mmol/L a 50 g '
          'contre 3,41 attendu) mais un defaut d ordre residuel de 0,1481, et ne satisfait la '
          'condition 1 qu a 3,30 %. Avec SG fixe la contrainte a moins de travail : un poids plus '
          'faible pourrait suffire. Le choix est pose avant de lire les autres conditions.')

# Chiffres du mandat 6B confrontes aux livrables de la phase 1, AVANT tout calcul de cette etape.
CONTROLE_DU_MANDAT = [
    dict(enonce='100 % des sujets respectent l ordre a 1e-3 contre 0,86 % sans contrainte',
         mesure='100,00 % contre 1,01 % a la tolerance 1e-3 ; 0,86 % est la part aux tolerances 0 et '
                '1e-4, non a 1e-3', statut='ecart mineur, sans consequence'),
    dict(enonce='part de sensibilite 22,84 % -> 100,00 % sur les trois partitions',
         mesure='identique', statut='confirme'),
    dict(enonce='kappa_I 17,39 % -> 0,00 % et kappa_M 21,26 % -> 0,29 %',
         mesure='identique', statut='confirme'),
    dict(enonce='SG 19,83 % -> 78,45 %, aux trois poids 73,85 / 79,60 / 78,45',
         mesure='identique', statut='confirme'),
    dict(enonce='remettre SG a 0,02 conserve 100 % de sensibilite plausible, annule exactement le '
                'defaut d ordre, et donne 2,56 mmol/L a 50 g',
         mesure='identique (DIAGNOSTIC_SG.json de l etape 6)', statut='confirme'),
    dict(enonce='la phase 1 a vu Gref deriver a une mediane de 20,7 mmol/L dans le run a budget serre',
         mesure='20,73 sur DEV, run nfev55', statut='confirme'),
    dict(enonce='rapport 1 : 3,4747 mmol/L a 50 g, defaut d ordre 0,1481',
         mesure='identique', statut='confirme'),
    dict(enonce='[fait non releve par le mandat] le deplacement de la phase 1 touche DEJA Gref : '
                'mediane 7,286 -> 25,179 mmol/L et part dans [4 ; 16] 95,55 % -> 19,54 %, sans qu aucune '
                'borne soit touchee (1,29 %). La condition 4bis echoue donc deja pour le prior '
                'contraint a SG libre, et elle est satisfaite par le prior de 3C (mediane 7,286, '
                '95,55 % dans [4 ; 16]) : elle n est ni impossible d avance, ni acquise d avance.',
         mesure='mesure sur les CSV par sujet de l etape 6', statut='signale au rapport de phase 1'),
]

ECARTS = [
    dict(point='« 0,86 % sans contrainte » pour l ordre a 1e-3',
         constat='la part sans contrainte vaut 1,01 % a cette tolerance ; 0,86 % est celle des '
                 'tolerances 0 et 1e-4',
         suite='le chiffre de la phase 1 est repris, l ecart est signale'),
    dict(point='SG fixe et vecteur estime',
         constat='le mandat retire SG du vecteur estime sans dire comment le representer',
         suite='decision technique : le theta ecrit garde quatre composantes, la quatrieme valant '
               '0,02 pour tous, afin que le chemin de mesure de l etape 6 s applique sans '
               'modification. Verifie par assertion a l ecriture.'),
    dict(point='les trois departs de 3C portent sur quatre parametres',
         constat='trois seulement sont desormais estimes',
         suite='les departs sont tronques aux composantes estimees ; aucun autre changement'),
    dict(point='ordre des calculs impose par la regle de choix du poids',
         constat='la condition 1 doit etre connue pour les TROIS poids avant de designer le principal',
         suite='les trois poids sont calibres sur TRAIN d abord ; seul le poids principal est ensuite '
               'etendu a DEV et VALIDATION, qui ne portent aucun verdict'),
]

if __name__ == '__main__':
    dec = decoupage()
    eff = {p: int(sum(dec['effectifs'][p].values())) for p in PARTS}
    assert eff == dict(TRAIN=696, DEV=77, VALIDATION=137), eff

    x = dict(
        date=maintenant(), etape='6B', objet='variante a SG fixe : la contrainte d ordre est-elle '
                                            'atteignable sans deplacer l implausibilite ?',
        ecrit_avant='tout recalibrage de l etape 6B',
        heritage=dict(
            verdict_phase_1='NO-GO, preenregistre, NON REVISE par cette etape',
            verrou_phase_1=sha(E6 / 'verrous' / 'PROTOCOLE_6_PHASE1.json'),
            jugement_phase_1=sha(E6 / 'JUGEMENT_6.json'),
            nature='6B est une variante declaree, pas une relecture de la phase 1'),
        contrainte=dict(marge_mmol_par_L=MARGE, charnieres=12, instants_min=list(INSTANTS_DOC),
                        glucides_g=list(GLUCIDES_DOC), insuline_U=list(INSULINE_DOC),
                        SG_fixe=SG_FIXE, parametres_estimes=[NOMS[q] for q in ESTIMES],
                        bornes_des_estimes={NOMS[q]: BORNES[q].tolist() for q in ESTIMES},
                        aucune_valeur_cible='le residu ne contient que les charnieres et les donnees ; '
                                            'SG fixe est une cinetique imposee, du meme genre que ke, '
                                            'p2, tauI, tauG et tauC, non une cible d amplitude'),
        inchange=dict(etat_initial='Gp = Gs = 9 mmol/L, cascades vides, basal median du sujet',
                      solveur='DOP853, rtol 1e-11, atol 1e-12 (reference_solution)',
                      perte='Huber, f_scale 0,15', budget_nfev=300,
                      filtre_acceptation='status > 0, comme 3C',
                      departs='population de 3B et les deux departs de P5, tronques aux estimes',
                      decoupage=eff, decoupage_verrou=sha(B3 / 'verrous' / 'DECOUPAGE_3B_LOCK.json')),
        poids=dict(rapports=list(POIDS), principal='choisi par regle, voir regle_du_poids'),
        regle_du_poids=REGLE_POIDS,
        conditions=CONDITIONS,
        verdict=dict(GO='les CINQ conditions satisfaites, sur TRAIN, au poids principal',
                     NO_GO='sinon ; nommer la condition et l ecart',
                     partition_de_reference=REF,
                     VALIDATION='mesuree en regard, ne porte aucun verdict',
                     non_renegociables=True,
                     apres='AUCUN reseau n est entraine dans cette etape. Meme en cas de GO, arret '
                           'sur les livrables.'),
        controle_du_mandat=CONTROLE_DU_MANDAT,
        ecarts_au_mandat=ECARTS,
        code_sha256={f: sha(O / 'code' / f) for f in FICHIERS},
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'])
    h = verrou('PROTOCOLE_6B', x)
    print(json.dumps(x, ensure_ascii=False, indent=1))
    print('\nempreinte du verrou :', h)
