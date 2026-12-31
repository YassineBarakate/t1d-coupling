"""Verrou du protocole de la phase 1, AVANT tout entrainement retenu.
python verrou_phase1.py 24 64        largeurs retenues

Refuse d'ecrire si un test echoue ou si une cellule retenue a sature la carte.
"""
from commun5 import *
import sys
import c_series as cs
from modeles5 import PATCH, jetons, EPOCHS, BRAS, LAM, FRACTION, N_EVAL_DEV

FICHIERS = ('commun5.py', 'acces5.py', 'pied.py', 'c_series.py', 'd_plafond.py', 'modeles5.py',
            'e_tests.py', 'f_cout.py', 'g_criblage.py', 'i_evaluer.py', 'v3_core.py', 'v5_final.py')

if __name__ == '__main__':
    largeurs = [int(a) for a in sys.argv[1:]] or list(LARGEURS)
    T = lire(S / 'TESTS_5.json')
    assert all(v['resultat'] == 'PASS' for v in T['tests'].values()), 'un test echoue'
    G = pd.read_csv(O / 'GRILLE_CAPACITE.csv', encoding='utf-8-sig')
    g = G[G.w.isin(largeurs) & ~G.echec].sort_values(['nt', 'w'])
    assert len(g) == len(CONTEXTES) * len(largeurs), 'une cellule retenue a sature la carte'
    pla = lire(S / 'PLAFOND.json'); cout = lire(S / 'COUT.json'); dens = lire(S / 'DENSITE.json')
    nT = {q: int(len(np.load(D / q / 'pat.npy', mmap_mode='r'))) for q in ('TRAIN', 'DEV')}
    budget = float(g.s_epoque.sum()) * EPOCHS * 2 / 3600
    x = dict(
        etape='5', phase='1', date=maintenant(),
        question='De combien la longueur du contexte et la capacite ameliorent-elles la prevision a '
                 '60/90/120 min ? (le prior est teste en phase 2)',
        reference_litterature='Karagoz, Breton et El Fathi, arXiv:2505.08821, IFAC 2025 : le reglage '
                              '"une semaine" vient de cet article et n est pas de nous',
        donnees=dict(source='train.parquet (lecture seule)',
                     decoupage_sha256=sha(B3 / 'verrous/DECOUPAGE_3B_LOCK.json'),
                     calibrations='theta_PCAL de 3C, reutilisees sans modification',
                     scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM',
                              'VALIDATION jusqu a OUVERTURE_VALIDATION_5.json'],
                     effectifs={'TRAIN': 696, 'DEV': 77, 'VALIDATION': 137},
                     origines_stockees=nT, origines_TRAIN_retenues=pla['origines_TRAIN'],
                     origines_DEV=pla['DEV']['origines']),
        chaine=dict(principe='serie complete par sujet en float32, chaque origine est une position',
                    memoire_Mo=lire(S / 'MEMOIRE.json')['TRAIN_DEV']['Mo_plein'],
                    canaux='0 glucose, 1 masque, 2 inutilise (comme 3B), 3 bolus, 4 glucides, 5 basal',
                    masque='un patch sans aucun glucose valide est ecarte de l attention temporelle sur '
                           'les canaux 0 a 2 ; les canaux d evenements ne sont jamais ecartes',
                    couverture_minimale=cs.COUV, contexte_max=cs.NMAX),
        origines=dict(regle='13 glucoses valides a l origine, 7 cibles presentes, toute la fenetre d une '
                            'semaine posterieure au 14e jour valide de 3C, >= 70 % du contexte present, '
                            'pas de 30 min, jour valide sur TRAIN',
                      commun_a_toutes_les_cellules=True,
                      motif='sans jeu commun, les cellules ne seraient pas comparables',
                      plafond=pla['plafond_retenu'], plafond_3B_3C=2000,
                      densite_retenue=pla['TRAIN']['densite_med'],
                      densite_3B=dens['TRAIN_3B']['densite_med'], densite_3C=dens['TRAIN_3C']['densite_med'],
                      densite_si_plafond_2000=pla['si_plafond_2000']['densite_med'],
                      DEV_sans_plafond=True),
        grille=[dict(nt=int(r.nt), w=int(r.w), patch=int(r.patch), jetons=int(r.jetons), lot=int(r.lot),
                     parametres_D=int(r.parametres_D), parametres_Pcal=int(r.parametres_Pcal),
                     s_epoque=float(r.s_epoque), Mio=float(r.Mio)) for r in g.itertuples()],
        largeurs_retenues=largeurs, largeurs_ecartees=[w for w in LARGEURS if w not in largeurs],
        patch=PATCH, jetons={str(nt): jetons(nt) for nt in CONTEXTES},
        jetons_hors_plage={'12': 'patch 4, 3 jetons : la plage 24-64 est inatteignable a 12 pas ; on garde '
                                 'l encodeur de 3B/3C pour que cette cellule reproduise 3C'},
        entrainement=dict(bras='D seul au criblage', optimiseur='AdamW', weight_decay=1e-4,
                          epoques=EPOCHS, graines_criblage=[149, 263], graine_confirmation=397,
                          planificateur='cosinus de lr a 1e-5', gradient_clip=5.0,
                          taux=float(verrou_3b('TAUX_LOCK')['taux']),
                          reglage='AUCUN : le taux de 3B est repris tel quel',
                          lots='par cellule, reduits avant toute reduction de largeur',
                          fraction_memoire=FRACTION),
        evaluation=dict(selection_epoque=f'MARD 60/90/120 sur un sous-echantillon fixe de DEV, '
                                         f'{N_EVAL_DEV} origines par sujet au plus',
                        motif='evaluer les 853 279 origines de DEV a chaque epoque couterait autant que '
                              'l entrainement',
                        mesures_rapportees='DEV complet, une fois par reseau retenu',
                        choix='la cellule la MOINS COUTEUSE parmi celles a 0,3 point du meilleur DEV',
                        placebo='contraste entre graines d une meme cellule ; si ce plancher depasse la '
                                'moitie de l ecart entre deux cellules, elles sont NON SEPARABLES',
                        VALIDATION='fermee jusqu a la phase 3'),
        budget=dict(total_h_grille_retenue=round(budget, 2),
                    total_h_grille_complete=cout['total_h_grille_complete'],
                    limite_h=8, part_evaluation=cout['part_evaluation'],
                    cellule_la_plus_couteuse=cout['cellule_la_plus_couteuse']),
        code_sha256={f: sha(O / 'code' / f) for f in FICHIERS},
        tests_sha256=sha(S / 'TESTS_5.json'), tests=len(T['tests']),
        ecarts=['Le modele d assistant est passe d Opus 5.6 a Opus 5 pendant l etape 5, avant tout '
                'entrainement retenu : mandat et code relus, verrous de 3B et 3C verifies par SHA-256, '
                'les 15 tests rejoues.',
                'La garde de VALIDATION est propre a l etape 5 (OUVERTURE_VALIDATION_5.json) : celles de '
                '3B et 3C existent deja et ne valent pas ouverture ici.',
                'La selection d epoque se fait sur un sous-echantillon de DEV, non sur DEV entier.',
                'Le plafond d origines passe de 2000 a %d pour retrouver la densite de 3B.'
                % pla['plafond_retenu'],
                'Cinq sujets de TRAIN perdent toutes leurs origines : une semaine de contexte apres le '
                '14e jour valide ne tient pas dans leur enregistrement.'])
    print(verrou('PROTOCOLE_5_PHASE1', x))
    print(json.dumps({k: v for k, v in x.items() if k not in ('code_sha256', 'grille')}, indent=1,
                     ensure_ascii=False))
