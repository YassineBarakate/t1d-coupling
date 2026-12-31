"""Jugement d'ensemble de l'etape 7, assemble depuis les pieces deja ecrites. python zj_jugement7.py

N'invente aucun chiffre : chaque valeur est relue dans son fichier, avec son empreinte.

Nomme laquelle des quatre lectures du mandat s'applique, par la regle ecrite dans i_contrastes7.py
AVANT que le moindre contraste ne soit lu, et dit en toutes lettres ce que la regle ne couvre pas.

Sortie : JUGEMENT_7.json
"""
from commun7 import *

if __name__ == '__main__':
    p = verifier('PROTOCOLE_7'); prev = lire(V / 'CONTRASTES_PREVUS_7.json')
    jd = lire(S / 'JUGEMENT_DEV_7.json')
    jv = lire(S / 'JUGEMENT_VALIDATION_7.json') if (S / 'JUGEMENT_VALIDATION_7.json').exists() else None
    pl = lire(S / 'PLANCHER_7.json')
    rc = lire(S / 'RECALCUL_7.json') if (S / 'RECALCUL_7.json').exists() else None
    it = lire(S / 'INTEGRITE_7.json') if (S / 'INTEGRITE_7.json').exists() else None
    aj = lire(S / 'AJOUTS_APRES_GEL_7.json') if (S / 'AJOUTS_APRES_GEL_7.json').exists() else None
    ev = lire(S / 'EVALUATION_DEV_7.json'); ca = lire(S / 'CAMPAGNE_7.json')
    cap = verifier('CAPACITE_7'); rep = lire(S / 'REPRISE_6C_SOUS_7.json')

    def deux(j):
        c1 = j['contraste_1_non_inferiorite']; c2 = j['contraste_2_superiorite_courte']
        return dict(
            non_inferiorite=dict(
                marge_pct=c1['marge_pct'], gain_t=c1['t_gain_moyen_pct'],
                IC95=[c1['t_IC_bas'], c1['t_IC_haut']], p_brut=c1['t_p_brut'],
                graines=[c1['t_graines_positives'], c1['t_graines_negatives']],
                etablie=c1['etablie'], strictement_superieur=c1['strictement_superieur'],
                gain_bootstrap=c1['gain_relatif_pct'],
                IC95_bootstrap=[c1['IC95_bas'], c1['IC95_haut']],
                lecture_bootstrap=c1['lecture'], plancher_fenetre=c1['plancher_fenetre_pct'],
                mesurable=c1['mesurable'], mesurable_etape5=c1['mesurable_etape5']),
            gain_court=dict(
                seuil_pct=c2['seuil_pct'], gain_t=c2['t_gain_moyen_pct'],
                IC95=[c2['t_IC_bas'], c2['t_IC_haut']], p_brut=c2['t_p_brut'],
                p_holm=c2['t_p_holm'],
                graines=[c2['t_graines_positives'], c2['t_graines_negatives']],
                positif=c2['positif'], separable_holm=c2['separable_holm'],
                atteint_seuil=c2['atteint_seuil'], succes=c2['succes'],
                gain_bootstrap=c2['gain_relatif_pct'],
                IC95_bootstrap=[c2['IC95_bas'], c2['IC95_haut']],
                plancher_fenetre=c2['plancher_fenetre_pct'], mesurable=c2['mesurable']),
            Pin_contre_Pcal_long=j['contraste_3_Pin_contre_Pcal'],
            reprise_Pcal_contre_D=j['reprise_Pcal_contre_D'],
            lecture=j['lecture_du_mandat'])

    out = dict(
        quand=maintenant(), etape=7,
        question=prev['question'],
        regime=dict(contexte='24 h, 288 pas', largeur=64, patch=12, jetons=24,
                    decoupage='DECOUPAGE_3B_LOCK : TRAIN 696, DEV 77, VALIDATION 137',
                    epoque='choisie sur DEV'),
        capacite={b: cap['parametres'][b] if 'parametres' in cap else None for b in BRAS},
        capacite_brute=cap,
        reprise_au_bit=dict(verdict=p['reprise_6C'], detail=rep.get('verdict', rep)),
        campagne=dict(entrainements=ca.get('entrainements_neufs'), secondes=ca.get('secondes'),
                      heures=round(ca['secondes'] / 3600, 3) if ca.get('secondes') else None),
        controles_prealables=dict(
            reseaux_6C_intacts=ev['reseaux_6C_intacts'],
            controle_croise_D=ev['controle_croise']['D']['ecart_max'],
            controle_croise_Pcal=ev['controle_croise']['Pcal']['ecart_max'],
            coincidence_des_deux_jeux=ev['reseaux'].get('coincidence_des_deux_jeux', {}).get('ecarts')),
        placebo=dict(
            lu_avant=pl['lu_avant'], coupes=pl['coupes_parcourues'],
            difference_avec_6C=pl['difference_avec_6C'],
            planchers_retenus={c[16:]: v for c, v in pl.items() if c.startswith('plancher_retenu|')}),
        DEV=deux(jd),
        VALIDATION=deux(jv) if jv else 'non ouverte',
        recalcul=dict(controles=rc['controles'], hors_tolerance=rc['hors_tolerance'],
                      pire_marge=rc['pire_marge'], verdict=rc['verdict']) if rc else 'non fait',
        integrite=it['verdict'] if it else 'non fait',
        ajouts_apres_gel=dict(lignes_DEV_toutes_inchangees=aj['lignes_DEV_toutes_inchangees'],
                              fichiers_changes=sorted(aj['fichiers_changes'])) if aj else 'non fait',
        ambiguite_declaree=prev['ambiguite_declaree'],
        cles_de_lecture=prev['cles_de_lecture'],
        VALIDATION_statut='VALIDATION a deja ete ouverte en 3B, 3C, etape 5 et 6C, et lue sans verdict '
                          'en 6B, 6D et 6E. Ce n est PAS un test independant : c est une reproduction '
                          'sur d autres sujets. test.parquet reste scelle.',
        scelles=['test.parquet', 'PEDAP', 'OhioT1DM', 'T1D-UOM'])
    ecrire(O / 'JUGEMENT_7.json', out)
    print(f'JUGEMENT_7.json ecrit ({sha(O / "JUGEMENT_7.json")[:16]})')
    for part in ('DEV', 'VALIDATION'):
        d = out[part]
        if isinstance(d, str):
            print(f'  {part} : {d}'); continue
        ni = d['non_inferiorite']; gc = d['gain_court']
        print(f'  {part:11s} non-inferiorite {"ETABLIE" if ni["etablie"] else "NON ETABLIE"} '
              f'(gain {ni["gain_t"]:+.5f}, IC [{ni["IC95"][0]:+.5f} ; {ni["IC95"][1]:+.5f}], '
              f'marge {-ni["marge_pct"]:+.4f}) | gain court {gc["gain_t"]:+.5f} '
              f'-> {"SUCCES" if gc["succes"] else "ECHEC"} | lecture {d["lecture"]["laquelle"]}')
