"""Verrou du protocole 3C. Refuse d'ecrire si un test echoue. A lancer AVANT tout entrainement retenu."""
from commun import *
from modeles3c import EPOCHS, BRAS, LAM, BATCH      # les constantes verrouillees sont celles du code

FICHIERS =('commun.py', 'acces.py', 'pied.py', 'a_origines3c.py', 'b_calibration.py', 'c_plausibilite.py',
            'modeles3c.py', 'tests3c.py', 'duree3c.py', 'v3_core.py', 'v5_final.py')

if __name__ == '__main__':
    T = lire(S / 'TESTS_3C.json')
    assert all(v['resultat'] == 'PASS' for v in T['tests'].values()), 'un test echoue'
    dec = verrou_3b('DECOUPAGE_3B_LOCK'); pop = verrou_3b('PARAMETRES_POPULATION_LOCK')
    taux = verrou_3b('TAUX_LOCK'); dur = lire(S / 'DUREE_3C.json')
    cal = {q: lire(S / f'CALIBRATION_{q}.json') for q in ('TRAIN', 'DEV')}
    pla = {q: lire(S / f'PLAUSIBILITE_{q}.json') for q in ('TRAIN', 'DEV')}
    n = {q: int(len(np.load(D / q / 'pat.npy', mmap_mode='r'))) for q in ('TRAIN', 'DEV')}
    nc = {q: int(len(np.load(D / f'{q}_CAL/pat.npy', mmap_mode='r'))) for q in ('TRAIN', 'DEV')}
    x = dict(
        etape='3C', date=maintenant(),
        question='Un prior calibre par patient, de facon causale, ameliore-t-il la prevision a '
                 '60/90/120 min chez des patients jamais vus ?',
        motif='Le prior de population de 3B est physiologiquement presque inerte : 60 g + 6 U deplacent '
              'la trajectoire de 0,1627 mmol/L au plus sur 120 min, contre 1,0574 mmol/L de derive vers Gref.',
        donnees=dict(source='train.parquet (lecture seule)',
                     decoupage_sha256=sha(B3 / 'verrous/DECOUPAGE_3B_LOCK.json'),
                     scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM',
                              'VALIDATION jusqu a OUVERTURE_VALIDATION_3C.json'],
                     effectifs={'TRAIN': 696, 'DEV': 77, 'VALIDATION': 137},
                     origines=dict(**n, VALIDATION='non construit'),
                     origines_calibration=nc,
                     origines_3B={'TRAIN': 1356579, 'DEV': 1067339, 'VALIDATION': 1875660}),
        fenetre_calibration=dict(
            regle=f'les {JOURS_CAL} premiers jours VALIDES du patient (CGM >= 70 %, basal >= 80 %, '
                  'au moins un bolus et un apport de glucides)',
            origines_ajustement='jour valide, jour <= jfin, et cible a 120 min dans la fenetre',
            origines_modele='toute la fenetre d entree de 60 min est posterieure a jfin',
            jfin_median={q: cal[q]['jfin_median'] for q in cal},
            jours_valides_median={q: cal[q]['jours_valides_median'] for q in cal}),
        calibration=dict(objectif='I0 de P5 : Huber 0,15 sur erreur relative, 7 horizons',
                         bornes=cal['TRAIN']['bornes'], departs=cal['TRAIN']['departs'],
                         jeux={'PCAL': 'kappa_I, kappa_M, Gref, SG libres',
                               'M': 'kappa_I = kappa_M = 0 ; Gref et SG libres'},
                         replis={q: cal[q]['replis'] for q in cal},
                         part_a_la_borne={q: cal[q]['part_a_la_borne'] for q in cal},
                         quantiles={q: cal[q]['quantiles'] for q in cal},
                         secondes={q: cal[q]['secondes'] for q in cal}),
        plausibilite=dict(statut='DESCRIPTIF : ne selectionne aucun patient',
                          protocole=pla['TRAIN']['protocole'],
                          mediane_part_evenements={q: pla[q]['mediane_part_evenements'] for q in pla},
                          seuil_inerte=pla['TRAIN']['seuil_inerte'],
                          verdict_inerte={q: pla[q]['verdict_inerte'] for q in pla},
                          part_sensibilite_dans_0p5_6={q: pla[q]['part_sensibilite_dans_0p5_6'] for q in pla},
                          population_3B=pla['TRAIN']['population_3B'],
                          distributions={q: pla[q]['distributions'] for q in pla}),
        bras={'D2': 'bras direct, sept sorties, reentraine sur les origines reduites de 3C',
              'Pcal': 'decodeur de A1, prior calibre par patient, lambda = 0,003',
              'Pcal0': 'identique, lambda = 0',
              'M': 'prior de MOYENNE SEULE : aucun terme insuline, aucun terme repas ; Gref et SG '
                   'calibres par patient sur la meme fenetre. q construit directement, sans jamais '
                   'diviser par kappa_M',
              'encodeur': 'Crossformer 60 min de A1, identique a 3B, meme initialisation',
              'parametres': {b: T['tests']['parametres a 5 % pres'][b] for b in BRAS},
              'lambda': dict(LAM),
              'sans_reseau': ['prior calibre seul', 'prior M seul', 'prior de population seul',
                              'persistance'],
              'rappel_3B': 'D et P de 3B sont cites sans etre reentraines ; leurs origines different'},
        entrainement=dict(optimiseur='AdamW', weight_decay=1e-4, lot=BATCH, epoques=EPOCHS,
                          graines=list(SEEDS), planificateur='cosinus de lr a 1e-5 sur 25 epoques',
                          gradient_clip=5.0, taux=taux['taux'],
                          reglage='AUCUN : le taux de 3B est repris tel quel, ce qui favorise le bras direct',
                          meilleure_epoque='MARD moyenne 60/90/120 sur DEV, poids egal par patient',
                          reseaux_finaux=12, duree_mesuree_s_par_epoque=dur['secondes_par_epoque'],
                          duree_estimee_h=dur['total_h'], VRAM_Mio=dur['VRAM_Mio']),
        evaluation=dict(principal='Pcal contre D2, moyenne 60/90/120 min',
                        secondaires=['Pcal contre Pcal0', 'Pcal contre M', 'M contre D2',
                                     'prior calibre seul contre prior M seul'],
                        correction='Holm sur les quatre contrastes secondaires a 60/90/120',
                        bootstrap=dict(tirages=5000, unite='patient', apparie=True, IC=95, graine=G),
                        lecture={'BENEFICE': 'borne basse > 0 et gain >= 1 %',
                                 'EQUIVALENCE': 'IC entierement entre -1 % et +1 %',
                                 'PERTE': 'borne haute < 0 et perte >= 1 %',
                                 'INDETERMINE': 'sinon'},
                        generalite='un BENEFICE n est general que si le signe est le meme dans Loop '
                                   'et ReplaceBG',
                        sous_groupes=['etude', 'age', 'quartiles de la part des evenements'],
                        rapporte=['chaque horizon', 'persistance', 'prior calibre seul', 'prior M seul',
                                  'prior de population seul', 'MAE', 'RMSE', 'biais',
                                  'hypoglycemie < 3,9', 'hyperglycemie > 10'],
                        seuils='7 % et 12 % rapportes, jamais optimises',
                        VALIDATION='ouverte une SECONDE fois, apres l entrainement et le figement des '
                                   'empreintes ; aucun choix de modele n y est fait, mais ce n est plus '
                                   'une confirmation totalement independante'),
        reserves=['AZT1D : 3 patients en VALIDATION, descriptif seulement',
                  'Loop sous Dexcom G6 parait lisse : prudence a court terme',
                  'le traitement est confondu avec l etude et le capteur',
                  'resultats retrospectifs (STOP_CAUSAL)'],
        code_sha256={f: sha(O / 'code' / f) for f in FICHIERS},
        tests_sha256=sha(S / 'TESTS_3C.json'), tests=len(T['tests']),
        ecarts=['Le modele d assistant a change plusieurs fois pendant 3C : les notes de session ont '
                'annonce Opus 5, Opus 5.6 puis Opus 5.5. Les 18 tests ont ete rejoues et les verrous de '
                '3B verifies par SHA-256 apres le dernier changement connu, avant tout entrainement retenu.',
                'L etape 3B-bis, commencee puis interrompue par l utilisateur, est abandonnee : elle a '
                'laisse dans 3B les fichiers code\\phys_controle.py, code\\evenements_bis.py et '
                'sorties\\CONTROLE_PHYSIOLOGIQUE_3B.json, qui ne touchent aucun verrou ni livrable de 3B.'])
    print(verrou('PROTOCOLE_3C_LOCK', x))
