"""Les trois verrous de l'etape 8, ecrits AVANT le balayage. python d_verrous8.py

Ecrits sous T1D_V6_ETAPE_8\\verrous, chemin absolu imprime, et `verrous_bien_places()` verifie qu'aucun
fichier *_8.* ne se trouve ailleurs — l'incident de l'etape 7, ou verrou() se refermait sur le V de 6C,
ne doit pas se repeter.

  REGLAGE_PREVU_8      la grille des 50 points, le critere, le sous-echantillon, R, P0, Q, alpha/beta/
                       kappa, les deux fenetres, la regle de bord et les trois ajouts du mandant
  CONTRASTES_PREVUS_8  les quatre contrastes, les quatre lectures, et le CODE SOURCE de la regle de
                       decision et de la part comblee
  PROTOCOLE_8          les empreintes du code, l'heritage, les ecarts au mandat, les scelles

Sortie : verrous\\{REGLAGE_PREVU_8, CONTRASTES_PREVUS_8, PROTOCOLE_8}.json
"""
from commun8 import *
import inspect
import ukf8 as F
import serie8

CODE = ('commun8.py', 'ukf8.py', 'serie8.py', 'a_controle8.py', 'b_verifier8.py', 'c_sanite8.py',
        'd_verrous8.py')

if __name__ == '__main__':
    print(verrous_bien_places())
    ver = lire(S / 'VERIFICATION_8.json'); san = lire(S / 'SANITE_8.json')
    ctl = lire(S / 'CONTROLE_MANDAT_8.json')
    assert ctl['ecarts'] == 0, 'le controle du mandat signale des ecarts'
    assert ver['preuve_1_un_pas_est_phi']['verdict'] == 'IDENTIQUE'
    assert ver['preuve_2_entrees']['verdict'] == 'CONVENTION JUSTE'

    pts = [dict(sigma_G=sg, sigma_z=sz, R=r)
           for r in GRILLE_R for sg in GRILLE_SG for sz in GRILLE_SZ]
    assert len(pts) == N_GRILLE == 50

    h1 = verrou('REGLAGE_PREVU_8', dict(
        date=maintenant(), etape='8', ecrit_avant='tout balayage',
        objet='UKF a huit etats : la seule chose qui change par rapport a Phi est l etat a l origine',
        grille=dict(
            sigma_G=list(GRILLE_SG), sigma_z=list(GRILLE_SZ), R=list(GRILLE_R),
            points=N_GRILLE, echelle='logarithmique de raison 2 sur les trois axes',
            centre='le couple provisoire (0,30 ; 0,020) de SANITE_8, au centre des deux axes de Q',
            liste=pts,
            R_axe_de_la_grille='CHANGEMENT du mandant le 2026-12-28 contre la proposition de '
                               'l assistant, qui proposait d estimer R puis de l adopter. Motif : R '
                               'est un reglage, pas une constante de la nature, et un facteur 8 '
                               'separe les deux estimateurs. Regle avec Q, il ne se discute plus.',
            R_origine={'1.129e-03': 'MAD x 1,4826 / sqrt(6) de la difference seconde, 3 309 370 '
                                    'triplets de TRAIN, graine 20261228 (a_controle8)',
                       '9.024e-03': 'ecart-type / sqrt(6) des memes triplets'}),
        critere='MARD par sujet sur la fenetre 60-90-120, SUR TRAIN SEULEMENT. Il donne au filtre sa '
                'meilleure chance sur la grandeur meme ou il est compare : c est voulu, le mandat '
                'veut une reference forte et non commode.',
        sous_echantillon=dict(origines=N_SOUS_ECH, parmi=885890,
                              regle='stratifie par sujet, part proportionnelle, au moins une origine '
                                    'par sujet', graine=GRAINE_8,
                              environ_par_sujet=round(N_SOUS_ECH / 690, 1)),
        fenetres=dict(grille=W_GRILLE, DEV=W_DEV,
                      pourquoi='CHANGEMENT du mandant : la grille a 144 pas, l evaluation finale de '
                               'DEV a 288. 288 est exactement ce que voient les reseaux, ce qui '
                               'retire a un rapporteur la phrase « votre filtre a vu moins de '
                               'donnees que votre reseau ». Le partage est justifie par la mesure : '
                               'le Gp posterieur a 144 et a 288 pas differe d au plus 1,5e-04 mmol/L.',
                      controle='au couple retenu, verifier sur 20 000 origines de TRAIN que le '
                               'classement ne change pas a W = 288'),
        filtre=dict(etats=list(NOMS_X), points_sigma=2 * 8 + 1,
                    alpha=ALPHA, beta=BETA, kappa=KAPPA,
                    pourquoi_alpha='alpha = 1 donne lambda = 0, wm[0] = 0 et TOUS les poids de '
                                   'covariance positifs, donc P semi-definie positive par '
                                   'construction. alpha = 1e-3, le choix « scaled UKF » de la '
                                   'litterature, donne wm[0] = -1e6 et rend P indefinie : essaye le '
                                   '2026-12-28, Cholesky echoue des le premier lot.',
                    forme='Joseph : P = (I-KH) P (I-KH)^T + K R K^T. Jamais P - K S K^T.',
                    P0_diagonale=P0_DIAG.tolist(),
                    P0_pourquoi='diffus, pour que la trace DESCENDE vers son plateau au lieu d y '
                                'monter, et pour que le plateau ne depende pas de l initialisation',
                    Q='diagonale, DEUX scalaires : sigma_G^2 sur Gp et Gs, (sigma_z * SS)^2 sur les '
                      'six etats de cascade',
                    SS=SS.tolist(),
                    positivite='ecretage a zero des huit etats sur les points sigma, avant et apres '
                               'propagation',
                    ancrage='le Gs DU FILTRE, choix du mandant : Gs est l un des huit etats, et '
                            'garder g0 reviendrait a remplacer un etat du filtre par la mesure '
                            'brute. La variante ancree sur g0 est rapportee a cote. Le choix honnete '
                            'est aussi le legerement moins bon : 1,9894 contre 1,9842 a 5 min sur '
                            'TRAIN.'),
        regle_de_bord=dict(code=inspect.getsource(bord_de_grille),
                           consigne='ajout 2 du mandant : un point de bord n est pas un optimum mais '
                                    'la limite de la grille. Etendre d un cran dans cette direction, '
                                    'relancer, consigner LES DEUX grilles. Ne jamais retenir un '
                                    'point de bord en silence.'),
        ecretage=dict(consigne='ajout 1 du mandant : l ecretage biaise la moyenne et la covariance '
                               'reconstruites. DIAGNOSTIC_FILTRE_8.json doit porter la part '
                               'd origines ou au moins un point sigma a ete ecrete, la part de '
                               'points sigma ecretes, et quels etats sont concernes.',
                      seuil_d_alerte='au-dessus de quelques pour cent : prevenir le mandant AVANT de '
                                     'rapporter le verdict'),
        anomalie_30_min=dict(constat='au couple provisoire sur TRAIN, l UKF est a -0,35 % sous Phi a '
                                     '30 min, seul horizon negatif (11,9366 contre 11,8951)',
                             consigne='ajout 3 du mandant : si elle persiste au couple retenu, ne pas '
                                      'la lisser ; la rapporter et dire si elle tient sur DEV'),
        controle_de_validite=dict(
            regle='§5 du mandat : aux horizons courts l erreur est dominee par l etat present, que le '
                  'filtre estime mieux que quatre points. L UKF DOIT battre Phi a 5 et a 10 minutes '
                  'sur DEV.',
            seuils_DEV=dict(h5=2.1059, h10=4.2033),
            si_echec='ARRETER et le dire au mandant avant de rapporter quoi que ce soit aux horizons '
                     'longs : ce ne serait pas un resultat mais le signe d un filtre mal implemente '
                     'ou mal regle'),
        preuves_deja_faites=dict(
            un_pas_est_phi=ver['preuve_1_un_pas_est_phi']['ecart_Gp'],
            convention_des_entrees=ver['preuve_2_entrees']['ecart_relatif'],
            cout_mesure={str(k): v['heures_DEV_complet'] for k, v in san['fenetres'].items()}),
        validation='FERMEE, sans condition. Aucun verrou de cette etape ne l ouvre. Une ouverture '
                   'serait la SEPTIEME du projet et demande l accord ecrit du mandant.'))

    h2 = verrou('CONTRASTES_PREVUS_8', dict(
        date=maintenant(), etape='8', ecrit_avant='tout contraste',
        determinisme='l UKF est DETERMINISTE : pas de graines, donc pas de test t par graine sur lui, '
                     'et le plancher de placebo entre graines ne s applique pas a lui',
        contrastes=[
            dict(no=1, contraste='UKF contre Phi', fenetre='les 7 horizons et 60-90-120',
                 role='principal', nature='bootstrap apparie PAR SUJET, 5 000 tirages, convention 3B',
                 quoi='c est le contraste qui isole l estimation d etat : tout le reste est identique'),
            dict(no=2, contraste='UKF contre D', fenetre='60-90-120', role='situe l UKF',
                 nature='l UKF est une seule valeur, D en a douze. On compare l UKF a CHACUNE des '
                        'douze, ce qui donne douze differences appariees par sujet, et on applique le '
                        'test t dessus.',
                 aussi='bootstrap par sujet contre la moyenne des douze'),
            dict(no=3, contraste='UKF contre la persistance', fenetre='les 7 horizons',
                 role='controle de sante', reference_DEV_60_90_120=25.827594),
            dict(no=4, contraste='sensibilite de tau', fenetre='les 7 horizons',
                 role='la defense directe de la figure centrale',
                 formule='tau = (MARD_bras - MARD_D) / (MARD_reference - MARD_D), pour Pcal, Pcal0 et '
                         'Pin, avec MARD_reference = Phi puis UKF',
                 consigne='imprimer LES DEUX denominateurs cote a cote. Si les signes de tau tiennent '
                          'avec le meilleur prior disponible, l objection du §Objet tombe.')],
        part_comblee=dict(
            formule='f = (MARD_Phi - MARD_UKF) / (MARD_Phi - MARD_D) sur 60-90-120',
            code=inspect.getsource(part_comblee),
            role='LE chiffre qui ferme l attaque, designe comme tel par le mandant, et celui que '
                 'l article citera',
            provisoire_sur_TRAIN='0,0043 / 0,0304 / 0,0233 point de gain a 60, 90 et 120 min pour un '
                                 'ecart Phi -> D de 1,654 point sur la fenetre longue, soit 1,17 % '
                                 'comble. A NE PAS ECRIRE comme un resultat avant DEV.'),
        lectures={
            'A': 'f <= 0 : l UKF ne fait pas mieux que Phi sur la fenetre longue -> le handicap du '
                 'prior n est PAS un probleme d estimation. La premisse tient, le denominateur de tau '
                 'est equitable, et l article gagne une defense forte.',
            'B': '0 < f < 0,90 : l UKF est entre Phi et D, encore moins bon que D -> le filtrage '
                 'ameliore le predicteur mecaniste sans combler l ecart. L article rapporte tau avec '
                 'les deux denominateurs.',
            'C': '0,90 <= f <= 1,10 : l UKF est au niveau de D -> le modele mecaniste bien estime '
                 'egale le reseau. L affirmation sur le couplage survit, mais « la physique seule est '
                 'moins bonne » tombe, et l introduction doit etre reecrite.',
            'D': 'f > 1,10 : l UKF est meilleur que D aux horizons longs -> non prevu. L article '
                 'change de forme, et il vaut infiniment mieux l apprendre maintenant qu apres '
                 'soumission.',
            'bande_de_C': f'+-{BANDE_C:.2f} de l ecart Phi -> D, soit +-0,165 point de MARD sur DEV, '
                          f'du meme ordre que la dispersion de D entre ses douze graines sur cette '
                          f'fenetre (ecart-type 0,147). « Au niveau de D » veut donc dire « dans le '
                          f'bruit de D », et non « egal au chiffre pres ».',
            'code': inspect.getsource(lecture_du_resultat)},
        attendu_par_le_mandant=dict(
            lecture='B',
            texte='UKF nettement meilleur que Phi aux horizons courts et seulement un peu meilleur '
                  'aux longs, donc plus pres de Phi que de D sur 60-90-120',
            raison='a 120 minutes l erreur dominante vient des glucides et de l insuline FUTURS, que '
                   'l EDO ignore et qu aucun filtre ne devine. Un filtre corrige l etat present, pas '
                   'l avenir non observe.',
            dementi='un UKF qui gagne plus de la moitie de l ecart Phi -> D sur la fenetre longue, '
                    'c est-a-dire f > 0,5. A dire sans l attenuer.'),
        reference_Phi_DEV={'5': 2.1059, '10': 4.2033, '15': 6.2806, '30': 11.6779, '60': 18.7961,
                           '90': 22.5307, '120': 24.6251, '60-90-120': 21.984},
        reference_D_DEV={'60-90-120': 20.329747367690995},
        denominateur_actuel_de_tau=ctl['denominateurs_de_tau_DEV']))

    h3 = verrou('PROTOCOLE_8', dict(
        date=maintenant(), etape='8',
        objet='UKF, l alternative classique a l estimation d etat : fermer l attaque selon laquelle le '
              'prior serait artificiellement faible parce que gp0 vient de quatre mesures CGM',
        heritage=dict(
            regime='etape 5 : contexte 288 pas, largeur 64, lot 2048 — pour D seulement ; l UKF n a '
                   'pas de reseau',
            decoupage='DECOUPAGE_3B_LOCK : TRAIN 696 sujets (691 avec origine), DEV 77, VALIDATION 137',
            theta='theta_PCAL.npy de 3C, le MEME fichier que Phi, D, Pcal, Pcal0 et Pin',
            EDO='official_rhs de v3_core, par la quadrature exacte de v5 ; un pas du filtre reproduit '
                'un pas de Phi a 8,882e-15',
            capteur='v5.sensor_matrix(tauC), relu et non reinvente'),
        reglage_sha256=h1, contrastes_sha256=h2,
        code_sha256={n: sha(O / 'code' / n) for n in CODE if (O / 'code' / n).exists()},
        ecarts_au_mandat=[
            dict(piece='§4, le cout', constat='le mandat annonce « des milliards d evaluations de '
                                              'l EDO » et envisage un sous-echantillon d origines. Il '
                                              'n y a AUCUNE evaluation d EDO : la dynamique de Phi est '
                                              'analytique. DEV complet coute 0,92 h a W = 288.',
                 decision='prémisse reconnue fausse par le mandant le 2026-12-28 ; son §4(b) tombe. '
                          'Aucun sous-echantillon sur DEV. A consigner au rapport.'),
            dict(piece='§Objet, l etendue de l attaque',
                 constat='le mandat ecrit que « le prior initialise l etat glycemique par '
                         'extrapolation des quatre dernieres mesures ». En realite SEUL gp0 vient de '
                         'quatre points ; les six etats de cascade viennent de cascade5 sur tout '
                         'l historique declare, et Gs est la mesure elle-meme.',
                 decision='correction acceptee par le mandant : l attaque porte sur UN etat sur HUIT. '
                          'A ecrire ainsi dans le rapport.'),
            dict(piece='§3, R', constat='le mandat propose d estimer R puis de l adopter ; l assistant '
                                        'a mesure deux estimateurs separes par un facteur 8',
                 decision='CHANGEMENT du mandant : R devient un AXE de la grille, 50 points au lieu '
                          'de 25, pour pouvoir ecrire « R et Q ont ete regles ensemble sur TRAIN »'),
            dict(piece='§4(a), la fenetre', constat='l assistant proposait 144 pas',
                 decision='CHANGEMENT du mandant : 288 pour l evaluation de DEV, 144 pour la grille, '
                          'plus un controle de classement a 288'),
            dict(piece='defauts de l assistant, consignes',
                 constat='(a) « + Qd » ajoutait le bruit de processus a chaque LIGNE de P au lieu de '
                         'sa diagonale : la trace passait de 19,5 a 2,6e6 en 288 pas et le filtre '
                         'divergeait. (b) alpha = 1e-3 donnait wm[0] = -1e6 et rendait P indefinie.',
                 decision='les deux corriges avant tout balayage, et consignes dans les docstrings '
                          'de ukf8.py comme dans le rapport')],
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'],
        validation='FERMEE sans condition. garde_validation_8 refuse toute lecture, et aucun verrou de '
                   'cette etape ne l ouvre.',
        aucun_paquet_installe='l UKF est ecrit ici, en numpy ; ni filterpy ni rien d autre'))

    print(f'\nREGLAGE_PREVU_8     {h1}')
    print(f'CONTRASTES_PREVUS_8 {h2}')
    print(f'PROTOCOLE_8         {h3}')
    print(f'\ngrille : {N_GRILLE} points | fenetre grille {W_GRILLE}, DEV {W_DEV} | '
          f'sous-echantillon {N_SOUS_ECH}')
    print(verrous_bien_places())
