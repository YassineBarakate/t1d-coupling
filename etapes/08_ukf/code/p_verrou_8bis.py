"""VERROU_8BIS.json : le verrou de cloture des cinq reprises. python p_verrou_8bis.py

IL S'ECRIT EN DERNIER, apres tous les scripts qui tournent, comme le mandat 8-bis l'exige. Il scelle
l'etat final et, surtout, il consigne LES FICHIERS MODIFIES APRES VERROU_8 : pour chacun, l'empreinte
que VERROU_8 portait, celle d'aujourd'hui, et ce qui a change. Un verrou ne se reecrit pas ; les
ecarts se declarent.

Sortie : verrous\\VERROU_8BIS.json (+ .sha256)
"""
from commun8 import *

NOUVEAUX_LIVRABLES = ('IC_F_8.json', 'BOOTSTRAP_F_8.csv', 'FENETRE_ECRETAGE_8.json',
                      'UNITES_BASAL_8.json', 'DOP853_CONTRE_4A_8.json')
CHANGEMENTS = {
    'i_tables8.py': 'ajout des tables T11 a T15 (IC de f, incertitudes, decomposition du 4,25, '
                    'chaine d unites, DOP853 contre 4A) ; les tables T1 a T10 sont inchangees',
    'k_verifie_rapport8.py': 'ajout des chiffres de 8-bis a la confrontation texte / livrable',
    'z_recalcul8.py': 'correction du SG du controle DOP853 (consignee dans RECALCUL_8.json) et '
                      'ajout des deux variantes libres a la liste des predicteurs relus',
}

if __name__ == '__main__':
    for n in ('REGLAGE_PREVU_8', 'CONTRASTES_PREVUS_8', 'PROTOCOLE_8', 'VERROU_8'):
        verifier(n)
    print('  les quatre verrous de l etape 8 sont intacts')
    verrous_bien_places()

    V8 = lire(V / 'VERROU_8.json')
    ic = lire(O / 'IC_F_8.json'); fw = lire(O / 'FENETRE_ECRETAGE_8.json')
    ub = lire(O / 'UNITES_BASAL_8.json'); d4 = lire(O / 'DOP853_CONTRE_4A_8.json')
    rc = lire(S / 'RECALCUL_8.json'); vr = lire(S / 'VERIFIE_RAPPORT_8.json')
    it = lire(S / 'INTEGRITE_8.json'); jd = lire(S / 'JUGEMENT_DEV_8.json')

    # --- ce qui a bouge depuis VERROU_8, fichier par fichier
    avant = V8['code_sha256']; apres = {f.name: sha(f) for f in sorted((O / 'code').glob('*.py'))}
    modifies, ajoutes = [], []
    for n, h in apres.items():
        if n not in avant:
            ajoutes.append(dict(fichier=n, sha256=h,
                                role=CHANGEMENTS.get(n, 'script de 8-bis, ecrit apres VERROU_8')))
        elif h != avant[n]:
            modifies.append(dict(fichier=n, sha256_au_VERROU_8=avant[n], sha256_aujourd_hui=h,
                                 ce_qui_a_change=CHANGEMENTS.get(n, 'NON DOCUMENTE — a expliquer')))
    disparus = [n for n in avant if n not in apres]
    print(f'  depuis VERROU_8 : {len(modifies)} fichiers modifies, {len(ajoutes)} ajoutes, '
          f'{len(disparus)} disparus')
    for m in modifies:
        print(f'    modifie : {m["fichier"]} — {m["ce_qui_a_change"]}')
    assert not disparus, f'des scripts du verrou ont disparu : {disparus}'
    assert all('NON DOCUMENTE' not in m['ce_qui_a_change'] for m in modifies), \
        'un fichier scelle a change sans que le changement soit documente'

    # --- les livrables de l etape 8 que VERROU_8 scellait : intacts ?
    inchanges = {n: dict(attendu=h, obtenu=sha(O / n), intact=bool(sha(O / n) == h))
                 for n, h in V8['livrables_sha256'].items() if (O / n).exists()}
    n_int = sum(1 for d in inchanges.values() if d['intact'])
    print(f'  livrables scelles par VERROU_8 : {n_int} / {len(inchanges)} intacts')
    assert n_int == len(inchanges), 'un livrable scelle a ete modifie par 8-bis'

    rc_ = ic['variantes']['UKF_contraint']
    V8B = dict(
        quand=maintenant(),
        nature='verrou de CLOTURE des cinq reprises de 8-bis ; il ne preenregistre rien et ne '
               'remplace pas VERROU_8, qui reste la reference de l etape 8',
        verrou_8=dict(sha256=(V / 'VERROU_8.sha256').read_text().strip(),
                      verrous_de_prevision=V8['verrous_de_prevision']),

        reprise_1_intervalle_de_f=dict(
            f_point=rc_['f_point'], f_point_pct=rc_['f_point_pct'],
            IC95=rc_['IC95'], IC95_pct=rc_['IC95_pct'], enjambe_zero=rc_['enjambe_zero'],
            distance_borne_haute_au_seuil_C=rc_['distance_borne_haute_au_seuil_C'],
            difference_Phi_moins_UKF=rc_['difference_Phi_moins_UKF'],
            denominateur=ic['denominateur'],
            controle_a_reponse_connue=rc_['controle_a_reponse_connue'],
            sensibilite_aux_graines={k_: rc_['sensibilite_aux_graines'][k_]
                                    for k_ in ('etendue', 'attendu_par_le_mandant',
                                               'MARD_long_de_D_etendue',
                                               'MARD_long_de_D_ecart_type', 'transposition')},
            variante_libre={k_: ic['variantes']['UKF_libre'][k_]
                            for k_ in ('f_point_pct', 'IC95_pct', 'enjambe_zero')},
            conclusion=ic['conclusion']),

        reprise_2_fenetre=dict(
            premisse_du_mandat=fw['premisse_du_mandat'],
            decomposition=fw['decomposition'], verdict=fw['verdict'],
            controle_de_reprise=fw['controle_de_reprise'],
            phrase_retiree=dict(
                quoi='« deplacement de f : 0,171 »',
                ou='dite au mandant le 2026-12-28, jamais ecrite dans RAPPORT_8.md',
                pourquoi='elle etait calculee depuis le chiffre TRAIN ; sur la partition mesuree, la '
                         f'contrainte deplace f de '
                         f'{round(ic["intervalle_du_choix_d_implementation"]["haut"] - ic["intervalle_du_choix_d_implementation"]["bas"], 4)}')),

        reprise_3_unites_du_basal=dict(
            chaine=[f'{c["fichier"]}:{c["ligne"]}' for c in ub['chaine']],
            conclusion=ub['conclusion'], pas_deux_conventions=ub['pas_deux_conventions'],
            facteurs_en_accord=ub['verification_sur_le_chemin_du_modele']['facteurs_en_accord'],
            ordre_de_grandeur=ub['ordre_de_grandeur_du_basal']),

        reprise_4_dop853_contre_4A=dict(
            erreur_d_attribution=d4['erreur_d_attribution_du_rapport_8'],
            meme_grandeur=d4['meme_grandeur']['accord'],
            meme_tolerance=d4['meme_tolerance']['accord'],
            meme_convention=d4['meme_convention_d_entree']['accord'],
            rapports=d4['rapports'], verdict=d4['verdict']),

        reprise_5_denominateur=dict(
            passage_du_rapport=('il vaut 1,654253 depuis les MARD publiees de TABLEAU_HORIZONS '
                                '(arrondies a quatre decimales) et 1,654224 depuis les MARD par '
                                'sujet ; l ecart, 2,9e-05 point, est celui de l arrondi de '
                                'publication'),
            ou='§2 du rapport'),

        reprise_6_conclusion=dict(
            section='§15, « Ce que ce resultat etablit »',
            these='le deficit de Phi aux horizons longs n est pas un probleme d estimation d etat',
            trois_mesures=['deplacement de gp0 : 0,156 mmol/L en moyenne',
                           'ecart de 7e-06 point entre W = 144 et W = 288',
                           'a sigma_z = 0,32 les horizons courts s ameliorent pendant que la fenetre '
                           'longue se degrade de 0,178 point'],
            ajout='a 5 minutes, Pcal bat encore l UKF : 1,804921 contre 1,880515, soit 4,0 %'),

        reprise_7_incertitudes=dict(section='§8, « Toutes les incertitudes, dans la meme unite »'),

        reprise_8_methode=dict(
            constat='toutes les erreurs de l etape 8 sont dans le code auxiliaire ; rien ne verifiait '
                    'les verificateurs',
            applique_des_8bis=['l_icf8.py : controle a reponse connue, l IC annonce par le mandant '
                               'avant le calcul',
                               'm_fenetre_ecretage8.py : rejoue la configuration d origine et '
                               's arrete si elle ne revient pas',
                               'n_unites_basal8.py : verifie que chaque ligne citee contient le '
                               'motif attendu'],
            pour_la_suite='un controle a reponse connue pour chaque script de controle'),

        etat_du_code=dict(modifies_depuis_VERROU_8=modifies, ajoutes_depuis_VERROU_8=ajoutes,
                          disparus=disparus,
                          regle='un verrou ne se reecrit pas ; les ecarts se declarent'),
        livrables_de_l_etape_8_intacts=inchanges,
        nouveaux_livrables_sha256={n: sha(O / n) for n in NOUVEAUX_LIVRABLES if (O / n).exists()},
        rapport_sha256=sha(O / 'RAPPORT_8.md'),
        gabarit_sha256=sha(O / 'code' / 'RAPPORT_8_gabarit.md'),
        tables_sha256=sha(S / 'TABLES_8.md'),
        code_sha256=apres,
        controles=dict(recalcul=rc['verdict'], recalcul_controles=rc['controles'],
                       recalcul_hors_tolerance=rc['hors_tolerance'],
                       integrite=it['verdict'],
                       chiffres_du_texte=dict(cites=vr['cites'], absents=vr['absents'],
                                              verdict=vr['verdict'])),
        validation=dict(ouverte=False, lue=False,
                        note='VALIDATION n a pas ete ouverte, ni a l etape 8 ni a 8-bis. Aucune '
                             'septieme ouverture n a ete demandee.'),
    )

    verrou('VERROU_8BIS', V8B)
    print(f'  f = {rc_["f_point_pct"]:.3f} %, IC95 [{rc_["IC95_pct"][0]:+.3f} ; '
          f'{rc_["IC95_pct"][1]:+.3f}] %, distance a 0,90 '
          f'{rc_["distance_borne_haute_au_seuil_C"]:.4f}')
    print(f'  recalcul {rc["verdict"]} | integrite {it["verdict"]} | chiffres du texte '
          f'{vr["cites"]} cites, {vr["absents"]} absents')
    print(f'  {len(apres)} fichiers de code, {len(V8B["nouveaux_livrables_sha256"])} nouveaux '
          f'livrables scelles')
