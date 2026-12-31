"""Verrou du protocole de la phase 2, AVANT tout entrainement de cette phase. python verrou_phase2.py

Fige les deux regimes compares (la configuration de 3C et la cellule retenue en phase 1), les deux
bras, les six graines, et les regles de lecture reprises de 3B. Refuse d'ecrire si le choix de cellule
n'a pas ete produit par k_placebo.py, ou si les deux bras d'un regime s'ecartent de plus de 5 % en
nombre de parametres.
"""
from commun5 import *
from modeles5 import PATCH, jetons, EPOCHS, LAM, FRACTION, N_EVAL_DEV, nb_parametres, dim_contexte

FICHIERS = ('commun5.py', 'acces5.py', 'pied.py', 'c_series.py', 'd_plafond.py', 'modeles5.py',
            'e_tests.py', 'f_cout.py', 'g_criblage.py', 'h_persistance.py', 'i_evaluer.py',
            'j_confirmation.py', 'k_placebo.py', 'l_phase2.py', 'm_contrastes.py',
            'z_predictions.py', 'z_recalcul.py', 'v3_core.py', 'v5_final.py')
REGIME_3C = (12, 24)

if __name__ == '__main__':
    p1 = verifier('PROTOCOLE_5_PHASE1')
    ch = lire(S / 'CHOIX_CELLULE.json')
    lot = {(int(c['nt']), int(c['w'])): int(c['lot']) for c in p1['grille']}
    r = ch['retenue']
    cellules = [REGIME_3C, (int(r['nt']), int(r['w']))]
    nc = dim_contexte()
    reg = []
    for nt, w in cellules:
        a, b = nb_parametres('D', nt, w, nc), nb_parametres('Pcal', nt, w, nc)
        assert max(a, b) / min(a, b) <= 1.05, f'bras trop differents a nt={nt} w={w} : {a} contre {b}'
        reg.append(dict(nt=nt, w=w, patch=PATCH[nt], jetons=jetons(nt), lot=lot[(nt, w)],
                        parametres_D=a, parametres_Pcal=b, rapport=round(max(a, b) / min(a, b), 4),
                        role='configuration de 3C' if (nt, w) == REGIME_3C else 'cellule retenue en phase 1'))
    deja = sorted(str(q.parent.relative_to(M)) for q in M.glob('*/*/*/fini.json'))
    x = dict(
        etape='5', phase='2', date=maintenant(),
        question='Le prior physiologique calibre par sujet apporte-t-il quelque chose au meilleur regime '
                 'trouve en phase 1, et son apport change-t-il entre les deux regimes ?',
        regimes=reg,
        bras=dict(D='sans prior, lambda = 0', Pcal=f"prior calibre par sujet de 3C, lambda = {LAM['Pcal']}",
                  capacite='les deux bras partagent la taille de patch et la capacite, a 5 % pres en '
                           'nombre de parametres, comme en 3B'),
        entrainement=dict(graines=list(SEEDS), epoques=EPOCHS, optimiseur='AdamW', weight_decay=1e-4,
                          planificateur='cosinus de lr a 1e-5', gradient_clip=5.0,
                          taux=float(p1['entrainement']['taux']),
                          reglage='AUCUN : le taux de 3B est repris tel quel',
                          fraction_memoire=FRACTION,
                          reutilisation='les reseaux D deja entraines en phase 1 sont repris tels quels ; '
                                        'seuls les reseaux manquants sont entraines',
                          deja_retenus=deja),
        evaluation=dict(selection_epoque=f'MARD 60/90/120 sur un sous-echantillon fixe de DEV, '
                                         f'{N_EVAL_DEV} origines par sujet au plus',
                        mesures_rapportees='DEV complet, une fois par reseau',
                        contraste_principal='Pcal contre D a la cellule retenue, MARD moyen 60/90/120, '
                                            'bootstrap apparie par sujet, 5000 tirages, IC 95 %',
                        contraste_secondaire='le gain de Pcal change-t-il entre les deux regimes '
                                             '(difference des differences, memes tirages)',
                        placebo_avant_tout='le contraste placebo entre graines d un meme bras est calcule '
                                           'et ecrit AVANT la lecture du contraste Pcal contre D, comme '
                                           'en phase 1 ; si ce plancher de bruit depasse la moitie de '
                                           'l effet observe, le contraste est declare NON MESURABLE et '
                                           'rien n en est conclu',
                        agregation='MARD moyenne sur les graines par sujet, comme en 3B',
                        lecture='regles de 3B : BENEFICE si IC_bas > 0 et gain >= 1 %, EQUIVALENCE si '
                                'IC dans +-1 %, PERTE si IC_haut < 0 et gain <= -1 %, INDETERMINE sinon',
                        reference='persistance, et nos propres bras ; aucune comparaison de rang avec un '
                                  'travail publie',
                        VALIDATION='fermee jusqu a la phase 3'),
        phase1=dict(choix=ch['retenue'], meilleur_MARD=ch['meilleur_MARD'], seuil=ch['seuil'],
                    plancher_de_bruit_max=ch['plancher_de_bruit_max'],
                    paires_non_separables=ch['paires_non_separables'],
                    paires_comparees=ch['paires_comparees'],
                    la_regle_ne_departage_pas=ch['la_regle_ne_departage_pas'],
                    lecture_A_moyenne_par_cellule=ch['lecture_A_moyenne_par_cellule']['designerait'],
                    lecture_B_meilleur_MARD_toutes_graines=
                    ch['lecture_B_meilleur_MARD_toutes_graines']['designerait'],
                    cellules_confirmees=ch['cellules_confirmees'],
                    motif_de_la_retenue=ch['motif_de_la_retenue'],
                    regime_secondaire_documente=ch['regime_secondaire_documente']),
        code_sha256={f: sha(O / 'code' / f) for f in FICHIERS},
        corrections_apres_verrou_phase1=sha(V / 'CORRECTIONS_APRES_VERROU.json'))
    print(verrou('PROTOCOLE_5_PHASE2', x))
    print(json.dumps({k: v for k, v in x.items() if k != 'code_sha256'}, indent=1, ensure_ascii=False))
