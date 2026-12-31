"""VERROU_8.json : le verrou de CLOTURE de l'etape 8. python h_verrou_final8.py

CE QU'IL EST, ET CE QU'IL N'EST PAS. Les trois verrous de PREVISION — REGLAGE_PREVU_8,
CONTRASTES_PREVUS_8, PROTOCOLE_8 — ont ete poses le 2026-12-28 a 14:41, avant tout balayage et avant
toute lecture de DEV ; ce sont eux qui preenregistrent. VERROU_8 ne preenregistre rien : il scelle
l'etat FINAL, c'est-a-dire ce qui a effectivement ete fait, les ecarts a la lettre des trois premiers,
les empreintes du code qui a produit chaque chiffre, et celles des livrables. Il se lit a cote de
CORRECTIONS_APRES_VERROU_8.json, qui donne le detail de chaque ecart, code avant et apres.

Sortie : verrous\\VERROU_8.json (+ .sha256)
"""
from commun8 import *
from e_grille8 import nom_etage, etages_ecrits, R_PLANCHER

LIVRABLES = ('RESULTATS_UKF_8.csv', 'CONTRASTES_8.csv', 'TAU_SENSIBILITE_8.csv', 'REGLAGE_Q_8.json',
             'DIAGNOSTIC_FILTRE_8.json', 'ECRETAGE_8.json', 'CORRECTIONS_APRES_VERROU_8.json')
SORTIES = ('CONTROLE_MANDAT_8.json', 'VERIFICATION_8.json', 'SANITE_8.json', 'CONTROLE_FENETRE_8.json',
           'JUGEMENT_DEV_8.json', 'RECALCUL_8.json')

if __name__ == '__main__':
    for n in ('REGLAGE_PREVU_8', 'CONTRASTES_PREVUS_8', 'PROTOCOLE_8'):
        verifier(n)
    print(f'  les trois verrous de prevision sont intacts')
    verrous_bien_places()

    rq = lire(O / 'REGLAGE_Q_8.json'); jd = lire(S / 'JUGEMENT_DEV_8.json')
    rc = lire(S / 'RECALCUL_8.json'); cor = lire(O / 'CORRECTIONS_APRES_VERROU_8.json')
    ec = lire(O / 'ECRETAGE_8.json'); fe = lire(S / 'CONTROLE_FENETRE_8.json')
    reg = rq['retenu']

    epu = cor['epuisement_de_la_regle']
    etages = epu['etages']
    assert len(etages) == len(etages_ecrits(rq)), 'les etages du fichier de correction et ceux de ' \
                                                  'REGLAGE_Q_8 ne concordent pas'
    assert abs(min(rq[nom_etage(len(etages))]['R']) - R_PLANCHER) < 1e-12, \
        'le dernier etage ne descend pas au plancher de quantification'
    ecr = next(p for p in ec['par_point'] if p.get('retenu'))

    V8 = dict(
        quand=maintenant(),
        nature='verrou de CLOTURE : il scelle ce qui a ete fait, il ne preenregistre rien',
        verrous_de_prevision={n: (V / f'{n}.sha256').read_text().strip()
                              for n in ('REGLAGE_PREVU_8', 'CONTRASTES_PREVUS_8', 'PROTOCOLE_8')},

        couple_retenu=dict(sigma_G=reg['sigma_G'], sigma_z=reg['sigma_z'], R=reg['R'],
                           MARD_long_TRAIN=reg['MARD_long'],
                           critere='MARD sur la fenetre 60-90-120, sous-echantillon de '
                                   f'{N_SOUS_ECH} origines de TRAIN stratifiees par sujet, '
                                   f'fenetre {W_GRILLE} pas',
                           bords_restants=reg['bords'],
                           R_au_plancher_de_quantification=bool(
                               abs(reg['R'] - R_PLANCHER) < 1e-12),
                           plancher_de_quantification=R_PLANCHER),

        regle_de_bord=dict(
            etages=etages, nombre_d_etages=len(etages),
            epuisee=epu['epuisee'], verdict=epu['verdict'],
            bords_de_grille_restants=epu['bords_de_grille_restants'],
            retournement_de_sigma_z=epu['retournement_de_sigma_z'],
            note='la regle du verrou etend tout axe dont le point retenu touche un bord. Elle a ete '
                 'appliquee trois fois. Elle s arrete parce que le seul bord restant, R bas, est la '
                 'borne physique de quantification du capteur, et non une limite de grille.'),

        ecarts_a_la_lettre_des_verrous=dict(
            nombre=len(cor['corrections']),
            resume=[p['piece'] for p in cor['corrections']],
            fichier='CORRECTIONS_APRES_VERROU_8.json',
            fichiers_du_verrou_intacts=cor['fichiers_du_verrou_intacts']),

        mesure_sur_DEV=dict(
            partition='DEV', sujets=jd['sujets'], origines=853279, fenetre=jd['fenetre'],
            controle_de_validite=jd['controle_de_validite'],
            MARD_60_90_120=jd['MARD_60_90_120'],
            variante_principale=jd['variante_principale'],
            part_comblee=jd['part_comblee'], lecture=jd['lecture'],
            anomalie_30_min=jd['anomalie_30_min'],
            ecretage=dict(part_points_ecretes=jd['ecretage']['part_points_ecretes'],
                          part_origines_touchees=jd['ecretage']['part_origines_touchees'],
                          points_ecretes_apres_propagation=jd['ecretage'][
                              'points_ecretes_apres_propagation']),
            divergence=jd['divergence']),

        controle_de_fenetre=dict(
            meme_tete=fe['meme_tete_de_classement'], meme_ordre=fe['meme_ordre_complet'],
            verdict=fe['verdict'], origines=fe['origines'], graine=fe['graine'],
            note='doubler la fenetre de 144 a 288 pas ne change ni le classement ni les MARD '
                 'elles-memes ; le reglage a donc ete fait a 144 et mesure a 288, comme convenu'),

        contrainte_de_positivite=dict(
            TRAIN_au_point_retenu=dict(
                part_points_ecretes=ecr['part_sigma_ecretes'],
                part_par_etat=ecr['part_par_etat_avant'],
                ecretage_apres_propagation=ecr['part_par_etat_apres'],
                MARD_long_contraint=ec['sans_contrainte']['MARD_long_ecrete'],
                MARD_long_libre=ec['sans_contrainte']['MARD_long_libre'],
                vaut_points=round(ec['sans_contrainte']['MARD_long_libre']
                                  - ec['sans_contrainte']['MARD_long_ecrete'], 9),
                part_etats_negatifs_sans_contrainte=ec['sans_contrainte'][
                    'part_etats_negatifs_sans_contrainte']),
            DEV=dict(MARD_long_contraint=jd['MARD_60_90_120']['UKF_contraint'],
                     MARD_long_libre=jd['MARD_60_90_120']['UKF_libre'],
                     vaut_points=jd['variante_principale']['ecart']),
            les_deux_variantes_rapportees=True,
            intervalle_de_f=jd['part_comblee']['intervalle']),

        recalcul=dict(controles=rc['controles'], hors_tolerance=rc['hors_tolerance'],
                      pire_marge=rc['pire_marge'], verdict=rc['verdict'],
                      filtre_independant=rc['filtre_independant']['ecart_max_par_etat'],
                      contre_DOP853=rc['contre_DOP853']),

        validation=dict(ouverte=False, lue=False,
                        note='VALIDATION n a pas ete ouverte a l etape 8. La garde '
                             '`garde_validation_8` refuse la partition sans condition, et aucun '
                             'verrou ne l ouvre. Une ouverture serait la SEPTIEME du projet.'),

        code_sha256={f.name: sha(f) for f in sorted((O / 'code').glob('*.py'))},
        livrables_sha256={n: sha(O / n) for n in LIVRABLES if (O / n).exists()},
        sorties_sha256={n: sha(S / n) for n in SORTIES if (S / n).exists()},
    )

    verrou('VERROU_8', V8)
    print(f'  couple retenu : sigma_G {reg["sigma_G"]}, sigma_z {reg["sigma_z"]}, R {reg["R"]:.6e}')
    print(f'  {len(etages)} etages de grille | lecture {jd["lecture"]["laquelle"]} | '
          f'f = {jd["part_comblee"]["pct"]:.3f} % | recalcul {rc["verdict"]}')
    print(f'  {len(V8["code_sha256"])} fichiers de code, {len(V8["livrables_sha256"])} livrables, '
          f'{len(V8["sorties_sha256"])} sorties scelles')
