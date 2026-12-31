"""Les quatre verrous de l'etape 7B, ecrits AVANT le premier entrainement. python e_verrous7b.py

GRAINES_7B, CONTRASTES_PREVUS_7B, CAPACITE_7B, PROTOCOLE_7B.

verrou() est celle de commun7b, redefinie pour viser le V de l'etape 7B et pour imprimer le chemin
ABSOLU de ce qu'elle ecrit. verrous_bien_places() verifie qu'aucun fichier *_7B.* ne se trouve
ailleurs : c'est l'incident de l'etape 7, ou les quatre verrous etaient partis dans le dossier de 6C.
"""
from commun7b import *
import modeles7b as M
import inspect

if __name__ == '__main__':
    verrous_bien_places()
    der = lire(S / 'DERIVATION_MODELES_7B.json')
    assert sha(O / 'code' / 'modeles7b.py') == der['sha256_destination'], 'modeles7b.py a change'
    rep = lire(S / 'REPRISE_6C_SOUS_7B.json')
    assert rep['verdict'] == 'REGIME INCHANGE', 'le controle 2.1 n est pas passe : ne pas verrouiller'
    ctl = lire(S / 'CONTROLE_MANDAT_7B.json')

    # ---------------------------------------------------------------- GRAINES
    h_gr = verrou('GRAINES_7B', dict(
        date=maintenant(), etape='7B',
        graines=list(GRAINES),
        ordre="celui du verrou de 6C : les 6 graines de l etape 5 (149, 263, 397, 541, 659, 787) puis "
              "les 6 ajoutees en 6C (101, 647, 673, 727, 829, 983). Le mandat les donnait triees en "
              "les presentant comme l ordre employe depuis 6C ; le mandant a reconnu l erreur le "
              "2026-12-27 et demande l ordre du verrou, pour que ce fichier soit comparable aux "
              "precedents. Sans consequence : les tests sont apparies par graine.",
        emploi={'Pcal0': dict(graines=list(GRAINES), entrainements=12, role='Pcal a lambda = 0'),
                'D': dict(graines=list(GRAINES), entrainements=0, role='repris de 6C, non reentraine'),
                'Pcal': dict(graines=list(GRAINES), entrainements=0,
                             role='repris de 6C, non reentraine')},
        graines_6C_sha256=sha(O6C / 'GRAINES_6C.json')))

    # ---------------------------------------------------------------- CONTRASTES PREVUS
    h_co = verrou('CONTRASTES_PREVUS_7B', dict(
        date=maintenant(), etape='7B', ecrit_avant='tout entrainement du bras Pcal0',
        question="le terme de physique dans la perte, ou la facon dont le prior entre : lequel des deux "
                 "produit le gain de Pin mesure a l etape 7 ? Pcal0 ne change QU UNE des deux choses.",
        pourquoi_pas_l_autre_coupe=
            "« Pin avec lambda = 0,003 » n est pas implementable « tout le reste identique » : la tete "
            "de Pin est celle de D, sept sorties, un seul retour, sans residu physique a penaliser ; "
            "lui en ajouter un changerait l architecture et detruirait la propriete qui porte l "
            "argument de l etape 7 (poids nuls sur les 25 colonnes => Pin EST D au bit pres).",
        contrastes=[
            dict(no=1, contraste='Pcal0 contre D', fenetre='60-90-120', role='declare',
                 nature='NON-INFERIORITE', marge_pct=MARGE_NI,
                 regle="non-inferiorite ETABLIE si la borne basse de l IC 95 % des douze gains, par le "
                       "test t apparie par graine, est strictement superieure a -1.1375 ; NON ETABLIE "
                       "sinon",
                 origine_de_la_marge="LA MEME QU A L ETAPE 7, pour que les deux resultats soient "
                                     "comparables : moitie exacte de la perte de Pcal contre D sur DEV "
                                     "a 12 graines, 2.27501 %",
                 statut="RAPPORTE SEPAREMENT, comme un fait declare, etabli ou non. Le mandant a "
                        "retire le 2026-12-27 la double condition qui liait ce contraste aux lectures : "
                        "il n est la condition d AUCUNE lecture."),
            dict(no=2, contraste='Pcal0 contre Pcal', fenetre='60-90-120', role='principal',
                 nature='mesure directe de ce que vaut lambda', seuil=None,
                 regle='pas de seuil : l effet et son IC 95 %'),
            dict(no=3, contraste='profil aux sept horizons, Pcal0 contre D et Pcal0 contre Pcal',
                 fenetre='les 7 horizons', role='secondaire', nature='description',
                 question="retirer lambda DEPLACE-t-il la bascule — le changement de signe du gain, "
                          "entre 15 et 30 min pour Pcal, verifie comme seul changement de signe aux "
                          "deux partitions — ou ne fait-il que decaler le niveau ?"),
            dict(no=4, contraste='Pcal contre D', fenetre='60-90-120', role='continuite',
                 nature='reprise', attendu=dict(DEV_bootstrap=-2.27501, VALIDATION_bootstrap=-2.69843,
                                                DEV_test_t=-2.28229, VALIDATION_test_t=-2.70561),
                 regle='doit redonner ces quatre valeurs ; tout ecart est a signaler')],
        partage=dict(
            formule="part de lambda = (MARD_Pcal - X) / exces ; part du couplage = (X - MARD_D) / exces, "
                    "ou X est la MARD de Pcal0 sur 60-90-120 et l exces est la CONSTANTE declaree",
            exces_en_points_de_MARD={k: round(v, 9) for k, v in EXCES.items()},
            exces_verifie="aux neuf decimales contre RESULTATS_7.csv et VALIDATION_7.csv, "
                          "code\\a_controle7b.py",
            somme="les deux parts sommentyes a 1 exactement, par construction, sur l estimation ponctuelle",
            troncature="AUCUNE : une part negative ou superieure a 100 % est un resultat",
            IC_principal=dict(
                nom='(i) denominateur fixe',
                formule="part_lambda(s) = (Pcal_s - X_s) / exces, l exces restant la constante declaree ; "
                        "IC 95 % de Student sur les 12 valeurs",
                porte_le_verdict=True,
                pourquoi="arbitrage du mandant du 2026-12-27, CONTRE la proposition de l assistant. "
                         "L IC vient alors de la seule dispersion de Pcal0 entre graines, qui est ce "
                         "qu on veut mesurer. Par graine les deux parts sommentyes a (Pcal_s - D_s)/exces, "
                         "qui ne vaut 1 qu en moyenne : exact et sans consequence, puisque c est "
                         "l estimation ponctuelle que l article rapporte et que le partage par graine "
                         "n a aucun usage."),
            IC_secondaire=dict(
                nom='(ii) denominateur apparie',
                formule="part_lambda(s) = (Pcal_s - X_s) / (Pcal_s - D_s)",
                porte_le_verdict=False,
                pourquoi_ecarte="PROBLEME DE FIELLER : le denominateur traverse zero. Sur DEV, les douze "
                                "Pcal_s - D_s valent de -0.029329 (graine 829) a +0.850500 (graine 101), "
                                "soit 11 positifs et 1 negatif, et un rapport de 29 entre la plus grande "
                                "et la valeur absolue de la plus petite. Simulation verifiee par "
                                "l assistant : un Pcal0 ameliorant chaque graine de 0,2313 point, donc "
                                "de part exactement 0,500, donne par (ii) une moyenne de -0,195, un "
                                "ecart-type de 2,427 et un IC 95 % de [-1,74 ; +1,35]. Une seule graine "
                                "suffit a rendre l IC inutilisable.",
                rapporte="les 12 valeurs par graine sont ecrites dans PARTAGE_LAMBDA_7B.json, pour que "
                         "l outlier de la graine 829 soit lisible et non masque dans une moyenne")),
        lectures=dict(
            regle="LA PART DE LAMBDA SEULE. Le mandant a reecrit le §5 le 2026-12-27 pour fermer le "
                  "trou que l assistant avait signale : aucun resultat ne peut sortir des quatre.",
            A='part < 25 % -> le couplage etait la cause ; le §8 de l etape 7 est ferme et le resultat '
              'de Pin s attribue a la facon dont le prior entre',
            C='part entre 25 et 75 % -> les deux contribuent ; l article rapporte le partage avec son IC',
            B='part > 75 % -> lambda etait la cause ; le resultat de l etape 7 doit etre reattribue',
            D='part < 0 % ou > 100 % -> non prevu, a rapporter tel quel, sans chercher a le ramener '
              'dans une des trois autres',
            code=inspect.getsource(lecture_du_partage)),
        analyse=dict(
            ordre='les deux criteres dans cet ordre, sans en choisir un apres lecture',
            un='plancher de placebo apparie 6 contre 6, 462 coupes, calcule POUR CHACUNE DES HUIT '
               'FENETRES comme a l etape 7, et LU AVANT tout contraste entre bras',
            deux='test t apparie par graine sur les 12 gains, IC 95 %, correction de Holm sur les sept '
                 'horizons, la fenetre 60-90-120 hors correction, comptes de signes. C est lui qui '
                 'porte le verdict.',
            bootstrap='rapporte a cote, jamais substitue'),
        tau=dict(
            formule='tau = (MARD_bras - MARD_D) / (MARD_prior_nu_Pcal - MARD_D)',
            prior_nu='repris de TABLEAU_HORIZONS.csv, predicteur = "prior nu Pcal", mesure = "moyenne", '
                     'verifie inchange contre BALAYAGE_AMPLITUDE_6E.csv aux 16 cases : AUCUN recalcul',
            denominateur_imprime=True,
            phrase_exigee="LE SIGNE DE TAU EST LISIBLE AUX SEPT HORIZONS, SA VALEUR SEULEMENT A PARTIR "
                          "DE 30 MINUTES. A 5 minutes le meme tau vaut -3,0859 sur DEV et -1,8580 sur "
                          "VALIDATION pour la meme quantite, parce que le denominateur y vaut 0,0737 et "
                          "0,1108 point. Ni filtre, ni tronque.",
            bras_rapportes=['Pcal', 'Pord', 'Pin', 'Pcal0'])))

    # ---------------------------------------------------------------- CAPACITE
    nc = M.dim_contexte()
    par = {b: M.nb_parametres(b, NT, W, nc) for b in ('D', 'Pcal', 'Pord', 'Pcal0')}
    h_ca = verrou('CAPACITE_7B', dict(
        date=maintenant(), etape='7B', mesure_avant='tout entrainement',
        contexte={b: nc for b in par},
        parametres=par,
        ecart_a_D_pct={b: round(100 * (v / par['D'] - 1), 3) for b, v in par.items()},
        Pcal0_identique_a_Pcal=bool(par['Pcal0'] == par['Pcal']),
        detail="l encodeur est identique au bit pour les quatre bras (94 336 parametres). Pcal0 recoit "
               "la tete de Pcal (h = 128, 24 sorties) sans aucune substitution d architecture, parce "
               "que les trois branches de Reseau testent l egalite a 'D'. lambda n est pas un "
               "parametre : il n apparait que dans perte() et dans (ob + LAM[bras]*ph).backward().",
        controle_du_mandat="le §1 dit que c est un controle a passer, pas une question ouverte : il est "
                           "passe, et mesure"))

    # ---------------------------------------------------------------- PROTOCOLE
    code = {f.name: sha(f) for f in sorted((O / 'code').glob('*.py'))}
    h_pr = verrou('PROTOCOLE_7B', dict(
        date=maintenant(), etape='7B',
        objet="Pcal0 = Pcal a l identique, avec lambda = 0. Une seule des deux choses que l etape 7 "
              "avait changees ensemble.",
        ecrit_avant='le premier entrainement du bras Pcal0',
        heritage=dict(
            regime='etape 5 : contexte 288 pas, largeur 64, patch 12, 24 jetons, lot 2048, 25 epoques',
            decoupage='DECOUPAGE_3B_LOCK : TRAIN 696, DEV 77, VALIDATION 137',
            epoque='choisie sur DEV, MARD 60/90/120 a poids egal par sujet',
            normes='NORMES.json reprise de 6C, elle-meme reprise de l etape 5, empreinte '
                   + sha(S / 'NORMES.json'),
            reseaux_repris='les 12 de D et les 12 de Pcal, geles en 6C, non reentraines'),
        bras={b: dict(lam=M.LAM[b], prior=str(theta(b, 'TRAIN')), role=r) for b, r in (
            ('D', 'sans physique'),
            ('Pcal', 'couplage contraint, prior de 3C, lambda = 0,003'),
            ('Pcal0', 'couplage contraint, prior de 3C, lambda = 0 — le bras de cette etape'))},
        avec_q=dict(Pcal0=False, raison="perte() renvoie obs, zeros(()) des lam == 0 sans toucher J.q, "
                                       "et entrainer() ne lit J.q nulle part ailleurs ; "
                                       "v5.integral_defect n est donc jamais appelee"),
        graines_sha256=h_gr, contrastes_sha256=h_co, capacite_sha256=h_ca,
        coupes_placebo=COUPES_PLACEBO,
        derivation_du_code=der['sha256_destination'],
        substitutions=4,
        reprise_6C=rep['verdict'],
        controle_du_mandat=ctl['verdict'],
        ecarts_au_mandat=[
            dict(piece='§1, ordre des graines',
                 constat="le mandat donne les 12 graines triees ; l ordre employe depuis 6C est "
                         "149, 263, 397, 541, 659, 787, 101, 647, 673, 727, 829, 983",
                 decision="ordre du verrou conserve, sur accord du mandant du 2026-12-27 ; sans "
                          "consequence, les tests sont apparies par graine"),
            dict(piece='§11, duree annoncee',
                 constat="la mediane de Pcal en 6C vaut 2535,0 s sur 12 reseaux, soit 8,45 h pour 12, "
                         "et non 9 h",
                 decision='le rapport ecrit 8,45 h'),
            dict(piece='§6, la premisse de la prediction — DEUX VERSIONS FAUSSES',
                 version_1_du_mandat="« Aux horizons longs le prior derive dans le mauvais sens (6E) et "
                                     "un facteur borne ne peut pas le rattraper. »",
                 pourquoi_fausse_1="elle decrit Pord, pas Pcal. Mesure en 6D pour le prior de Pcal : "
                                   "rapport d amplitude median 0,55 a 0,63 — il SOUS-REAGIT — mauvais "
                                   "sens dans 34 a 36 % des origines a 60-120 min, et son prior nu bat "
                                   "la persistance aux sept horizons sur les deux partitions. C est le "
                                   "prior de Pord qui sur-reagit (rapport 1,42 a 1,45) et se trompe de "
                                   "sens avec une grande amplitude.",
                 version_2_de_l_assistant="« Un facteur borne ne peut pas transformer un predicteur "
                                          "inferieur en predicteur superieur. »",
                 pourquoi_fausse_2="contredite par TABLEAU_HORIZONS.csv, a 5 minutes : prior nu Pcal "
                                   "2,106 > D 2,032 (prior INFERIEUR) mais Pcal 1,805 < D 2,032 "
                                   "(hybride SUPERIEUR) ; et 2,139 > 2,028 contre 1,822 < 2,028 sur "
                                   "VALIDATION. C est le gain court de +11 % sur lequel l etape 7 a ete "
                                   "batie. Le facteur borne fait donc exactement ce que la phrase dit "
                                   "impossible.",
                 decision="le §6 est REMPLACE MOT POUR MOT par le mandant le 2026-12-27, AVANT la "
                          "campagne, par le texte ci-dessous. Les deux versions fausses sont consignees "
                          "pour que le lecteur voie que la prediction a ete AFFAIBLIE avant la "
                          "campagne, et pourquoi.",
                 version_3_retenue=
                     "J attends la lecture A ou C, avec Pcal0 entre Pcal et D, plus pres de Pcal. Je "
                     "n ai PAS d argument structurel pour la soutenir. Celui que le mandat donnait d "
                     "abord etait faux (il decrivait Pord), et sa reparation l est aussi (contredite "
                     "par le gain court de Pcal). Ce qui reste est plus faible : lambda vaut 0,003 sur "
                     "un terme secondaire, la ou la perte principale est le Huber sur les observations ; "
                     "et tau est positif et croissant aux horizons longs pour les DEUX bras contraints, "
                     "dont les priors different d un facteur 5 en handicap. C est une attente d ordre "
                     "de grandeur, pas une demonstration. Si Pcal0 atteint ou depasse D, elle est "
                     "fausse, et c est un resultat de plein droit — pas une surprise a expliquer apres "
                     "coup.")],
        code_sha256=code,
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'],
        validation="fermee ; garde_validation_7b refuse toute lecture tant que VERROU_7B.json n existe "
                   "pas. Ce sera la SIXIEME ouverture de VALIDATION du projet (3B, 3C, etape 5, 6C, "
                   "etape 7, puis 7B) : ce n est pas un test independant, c est une reproduction sur "
                   "d autres sujets."))

    bp = verrous_bien_places()
    print()
    print(f'  GRAINES_7B            {h_gr[:16]}')
    print(f'  CONTRASTES_PREVUS_7B  {h_co[:16]}')
    print(f'  CAPACITE_7B           {h_ca[:16]}')
    print(f'  PROTOCOLE_7B          {h_pr[:16]}')
    print(f'  parametres : {par} | Pcal0 identique a Pcal : {par["Pcal0"] == par["Pcal"]}')
    print(f'  fichiers *_7B.* hors du dossier de l etape : {bp["hors_du_dossier"]}')
    print(f'  verrous de l etape 7B : {bp["dans_les_verrous_de_7B"]}')
