"""Jugement d'ensemble de l'etape 7B. python zj_jugement7b.py

Assemble, sans rien recalculer, ce que les scripts precedents ont ecrit : les quatre contrastes aux
deux partitions, le partage de lambda et sa lecture, tau, le plancher de placebo, le recalcul
independant et l'integrite. Tout vient des fichiers ; ce script ne fait que les rapprocher et
constater la concordance entre les deux partitions.

La lecture (A / C / B / D) vient de PARTAGE_LAMBDA_7B.json, c'est-a-dire de `lecture_du_partage`
appliquee a la part de lambda ponctuelle, et d'elle seule. Le contraste 1, la non-inferiorite, est
rapporte SEPAREMENT : le mandant a retire le 2026-12-27 la double condition qui le liait aux lectures.

Sortie : JUGEMENT_7B.json
"""
from commun7b import *

if __name__ == '__main__':
    p = verifier('PROTOCOLE_7B'); verrous_bien_places()
    prev = lire(V / 'CONTRASTES_PREVUS_7B.json')
    PL = lire(O / 'PARTAGE_LAMBDA_7B.json')
    C = pd.read_csv(O / 'CONTRASTES_7B.csv', encoding='utf-8-sig')
    TA = pd.read_csv(O / 'TAU_7B.csv', encoding='utf-8-sig')
    pla = lire(S / 'PLANCHER_7B.json')
    rec = lire(S / 'RECALCUL_7B.json') if (S / 'RECALCUL_7B.json').exists() else {}
    integ = lire(S / 'INTEGRITE_7B.json') if (S / 'INTEGRITE_7B.json').exists() else {}
    aj = lire(S / 'AJOUTS_APRES_GEL_7B.json') if (S / 'AJOUTS_APRES_GEL_7B.json').exists() else {}

    def ligne(part, contraste, h='60-90-120'):
        r = C[(C.partition == part) & (C.contraste == contraste) & (C.horizon.astype(str) == str(h))]
        assert len(r) == 1, f'{part} {contraste} {h} : {len(r)} lignes'
        return r.iloc[0]

    J = dict(quand=maintenant(), etape='7B',
             question=prev['question'],
             protocole_sha256=sha(V / 'PROTOCOLE_7B.json'),
             verrou_sha256=sha(V / 'VERROU_7B.json'),
             ouverture_de_VALIDATION='sixieme du projet (3B, 3C, etape 5, 6C, etape 7, puis 7B) ; '
                                     'reproduction sur d autres sujets, pas un test independant',
             partitions={})

    for part in sorted(C.partition.unique()):
        c1 = ligne(part, 'Pcal0 contre D'); c2 = ligne(part, 'Pcal0 contre Pcal')
        c4 = ligne(part, 'Pcal contre D')
        d = PL['partitions'][part]
        att = prev['contrastes'][3]['attendu']
        J['partitions'][part] = dict(
            MARD_60_90_120=dict(D=float(c1.MARD_b), Pcal=float(c2.MARD_b), Pcal0=float(c1.MARD_a)),
            plancher_apparie_6c6=float(pla[f'plancher_retenu|{part}|apparie_6c6|60-90-120']),
            contraste_1_non_inferiorite=dict(
                statut='RAPPORTE SEPAREMENT, condition d aucune lecture',
                marge_pct=-MARGE_NI, gain_pct=float(c1.t_gain_moyen_pct),
                IC95=[float(c1.t_IC_bas), float(c1.t_IC_haut)],
                graines=[int(c1.t_graines_positives), int(c1.t_graines_negatives)],
                etablie=bool(float(c1.t_IC_bas) > -MARGE_NI),
                strictement_superieur=bool(float(c1.t_IC_bas) > 0),
                mesurable=str(c1.mesurable), mesurable_etape5=str(c1.mesurable_etape5)),
            contraste_2_Pcal0_contre_Pcal=dict(
                gain_pct=float(c2.t_gain_moyen_pct),
                IC95=[float(c2.t_IC_bas), float(c2.t_IC_haut)],
                graines=[int(c2.t_graines_positives), int(c2.t_graines_negatives)],
                bootstrap_pct=float(c2.gain_relatif_pct),
                sujets_ameliores_pct=float(c2.sujets_ameliores_pct),
                mesurable=str(c2.mesurable), mesurable_etape5=str(c2.mesurable_etape5)),
            contraste_3_bascule=dict(
                Pcal={str(r.horizon_min): float(r.t_gain_moyen_pct) for _, r in
                      pd.read_csv(O / 'PROFIL_HORIZON_7B.csv', encoding='utf-8-sig')
                      .query('partition == @part and contraste == "Pcal contre D"').iterrows()},
                Pcal0={str(r.horizon_min): float(r.t_gain_moyen_pct) for _, r in
                       pd.read_csv(O / 'PROFIL_HORIZON_7B.csv', encoding='utf-8-sig')
                       .query('partition == @part and contraste == "Pcal0 contre D"').iterrows()}),
            contraste_4_reprise=dict(
                bootstrap=float(c4.gain_relatif_pct), bootstrap_attendu=att[f'{part}_bootstrap'],
                test_t=float(c4.t_gain_moyen_pct), test_t_attendu=att[f'{part}_test_t'],
                ecart_bootstrap=round(float(c4.gain_relatif_pct) - att[f'{part}_bootstrap'], 9),
                ecart_test_t=round(float(c4.t_gain_moyen_pct) - att[f'{part}_test_t'], 9)),
            partage=dict(part_lambda=d['ponctuel']['part_lambda'],
                         part_couplage=d['ponctuel']['part_couplage'],
                         IC_i=d['IC_i_denominateur_fixe']['IC95'],
                         IC_ii=d['IC_ii_denominateur_apparie']['IC95'],
                         denominateurs_negatifs_en_ii=d['IC_ii_denominateur_apparie']
                         ['denominateurs_negatifs']),
            lecture=d['lecture'],
            tau_60_90_120={r.bras: (None if pd.isna(r.tau) else float(r.tau))
                           for _, r in TA[(TA.partition == part)
                                          & (TA.horizon.astype(str) == '60-90-120')].iterrows()})

    lect = {c: d['lecture']['laquelle'] for c, d in J['partitions'].items()}
    J['lecture_qui_s_applique'] = dict(
        par_partition=lect,
        concordent=bool(len(set(lect.values())) == 1),
        laquelle=sorted(set(lect.values()))[0] if len(set(lect.values())) == 1 else 'DISCORDANTES',
        texte=prev['lectures'][sorted(set(lect.values()))[0]] if len(set(lect.values())) == 1 else None,
        regle=prev['lectures']['regle'])
    J['non_inferiorite'] = {c: d['contraste_1_non_inferiorite']['etablie']
                            for c, d in J['partitions'].items()}
    J['controles'] = dict(
        recalcul=dict(controles=rec.get('controles'), hors_tolerance=rec.get('hors_tolerance'),
                      verdict=rec.get('verdict')),
        integrite=integ.get('verdict'),
        lignes_DEV_inchangees_apres_le_gel=aj.get('lignes_DEV_toutes_inchangees'),
        placebo_avant_les_contrastes=True,
        reprise_6C=p['reprise_6C'])
    ecrire(O / 'JUGEMENT_7B.json', J)

    print(f'lecture qui s applique : {J["lecture_qui_s_applique"]["laquelle"]} '
          f'({lect})')
    print(f'  {J["lecture_qui_s_applique"]["texte"]}')
    for part, d in J['partitions'].items():
        print(f'  {part:11s} part de lambda {100 * d["partage"]["part_lambda"]:.2f} % '
              f'IC [{100 * d["partage"]["IC_i"][0]:.2f} ; {100 * d["partage"]["IC_i"][1]:.2f}] | '
              f'non-inferiorite '
              f'{"ETABLIE" if d["contraste_1_non_inferiorite"]["etablie"] else "NON ETABLIE"} | '
              f'Pcal0 contre Pcal {d["contraste_2_Pcal0_contre_Pcal"]["gain_pct"]:+.5f} %')
    print(f'controles : {J["controles"]}')
