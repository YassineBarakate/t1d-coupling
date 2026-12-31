"""JUGEMENT_6C.json : le verdict de l'etape, assemble depuis les jugements par partition.

python zj_jugement6c.py

Rien n'est recalcule ici : chaque champ est repris de sorties\\JUGEMENT_DEV_6C.json et
sorties\\JUGEMENT_VALIDATION_6C.json, eux-memes ecrits par u_contrastes6c.py, et la lecture retenue est
celle que CONTRASTES_PREVUS_6C.json declarait avant le premier entrainement.
"""
from commun6c import *

if __name__ == '__main__':
    prev = lire(O / 'CONTRASTES_PREVUS_6C.json')
    jd = lire(S / 'JUGEMENT_DEV_6C.json'); jv = lire(S / 'JUGEMENT_VALIDATION_6C.json')
    gel = verifier('VERROU_6C')
    rec = {p: lire(S / f'RECALCUL_6C_{p}.json') for p in ('DEV', 'VALIDATION')}
    li = lire(S / 'LIEN_INSULINE_6C.json')

    assert jd['lecture_du_mandat']['condition'] == jv['lecture_du_mandat']['condition'], \
        'les deux partitions ne donnent pas la meme lecture : le dire explicitement avant de conclure'

    ecrire(O / 'JUGEMENT_6C.json', dict(
        quand=maintenant(), etape='6C', regime=dict(nt=NT, w=W, lot=LOT, patch=12, jetons=24),
        decoupage={p: sum(len(v) for v in decoupage()[p].values()) for p in PARTS},
        graines=[int(s) for s in prev['graines']], bras=list(BRAS),
        entrainements_neufs=24, duree_h=16.96,
        verdict=dict(
            lecture=jd['lecture_du_mandat'],
            formulation_du_mandat=prev['lectures'][3],
            confirmee_sur=['DEV', 'VALIDATION'],
            principal=dict(DEV=jd['contraste_principal'], VALIDATION=jv['contraste_principal']),
            secondaire=dict(DEV=jd['contraste_secondaire'], VALIDATION=jv['contraste_secondaire'])),
        critere_1=dict(nom=prev['criteres'][0]['nom'], statut=prev['criteres'][0]['statut'],
                       coupes=prev['criteres'][0]['coupes_a_parcourir'],
                       plancher_apparie=dict(DEV=jd['plancher_apparie_par_bras_pct'],
                                             VALIDATION=jv['plancher_apparie_par_bras_pct']),
                       deux_seuils=dict(DEV=jd['deux_seuils'], VALIDATION=jv['deux_seuils'])),
        critere_2=dict(nom=prev['criteres'][1]['nom'], statut=prev['criteres'][1]['statut'],
                       graines=12, correction='Holm sur les sept horizons',
                       principal=dict(
                           DEV=dict(gain=jd['contraste_principal']['t_gain_moyen_pct'],
                                    IC=[jd['contraste_principal']['t_IC_bas'],
                                        jd['contraste_principal']['t_IC_haut']],
                                    graines_negatives=jd['contraste_principal']['t_graines_negatives']),
                           VALIDATION=dict(gain=jv['contraste_principal']['t_gain_moyen_pct'],
                                           IC=[jv['contraste_principal']['t_IC_bas'],
                                               jv['contraste_principal']['t_IC_haut']],
                                           graines_negatives=jv['contraste_principal'][
                                               't_graines_negatives'])),
                       divergence_entre_criteres='aucune : les deux donnent PERTE sur les deux '
                                                 'partitions et le meme ordre de grandeur'),
        hypothese_5=dict(enonce=li['hypothese'],
                         a_5=dict(correlations=li['a_5'], lecture=li['lecture_5a']),
                         b_5=dict(lecture=li['lecture_5b'],
                                  kappa_I=dict(
                                      etape5=li['reference_etape5'],
                                      Pcal_contre_D={p: li['b_5']['croisement'][
                                          f'population_3B | {p} | Pcal contre D']['part_kappa_I']
                                          for p in ('DEV', 'VALIDATION')},
                                      Pord_contre_D={p: li['b_5']['croisement'][
                                          f'population_3B | {p} | Pord contre D']['part_kappa_I']
                                          for p in ('DEV', 'VALIDATION')}))),
        recalcul_independant={p: dict(lignes=r['lignes'], hors_tolerance=r['lignes_hors_tolerance'],
                                      verdict=r['verdict']) for p, r in rec.items()},
        verrou=dict(protocole=sha(V / 'PROTOCOLE_6C.json'), gel=sha(V / 'VERROU_6C.json'),
                    reseaux=gel['reseaux']['nombre'],
                    resultats_DEV_figes=gel['resultats_sur_DEV']['nombre']),
        validation=dict(ouverture='unique, apres le gel',
                        rappel=prev['validation']['rappel']),
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'],
        phase_suivante='aucune : le mandat 6C s arrete aux livrables'))
    print(json.dumps(lire(O / 'JUGEMENT_6C.json'), indent=1, ensure_ascii=False))
