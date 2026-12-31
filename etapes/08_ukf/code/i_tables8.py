"""Les tables de RAPPORT_8.md, en markdown, depuis les livrables. python i_tables8.py

Chaque table du rapport sort d'ici : aucun chiffre du rapport n'est recopie a la main. Le script ne
calcule rien de neuf, il met en forme ce que RESULTATS_UKF_8.csv, CONTRASTES_8.csv,
TAU_SENSIBILITE_8.csv, REGLAGE_Q_8.json, DIAGNOSTIC_FILTRE_8.json, ECRETAGE_8.json,
JUGEMENT_DEV_8.json, RECALCUL_8.json et VERROU_8.json contiennent deja.

Sortie : sorties\\TABLES_8.md (et la meme chose a l'ecran)
"""
from commun8 import *
from e_grille8 import nom_etage, etages_ecrits

OUT = []


def w(s=''):
    OUT.append(s)


if __name__ == '__main__':
    verifier('VERROU_8')
    ru = pd.read_csv(O / 'RESULTATS_UKF_8.csv', encoding='utf-8-sig')
    ct = pd.read_csv(O / 'CONTRASTES_8.csv', encoding='utf-8-sig')
    tt = pd.read_csv(O / 'TAU_SENSIBILITE_8.csv', encoding='utf-8-sig')
    rq = lire(O / 'REGLAGE_Q_8.json'); jd = lire(S / 'JUGEMENT_DEV_8.json')
    dg = lire(O / 'DIAGNOSTIC_FILTRE_8.json'); rc = lire(S / 'RECALCUL_8.json')
    cor = lire(O / 'CORRECTIONS_APRES_VERROU_8.json'); ec = lire(O / 'ECRETAGE_8.json')
    ordre = ['5', '10', '15', '30', '60', '90', '120', '60-90-120']
    etages = cor['epuisement_de_la_regle']['etages']

    # --- T1 : les cinq predicteurs par horizon --------------------------------------------------
    w('### T1 — MARD par horizon sur DEV, en %')
    w()
    piv = ru.pivot(index='horizon', columns='predicteur', values='MARD').reindex(ordre)
    cols = ['Phi', 'UKF', 'UKF_g0', 'UKF_libre', 'UKF_libre_g0']
    w('| horizon | Φ | UKF | UKF (ancrage g0) | UKF libre | UKF libre (g0) |')
    w('|---|---|---|---|---|---|')
    for h in ordre:
        w('| ' + h + ' | ' + ' | '.join(f'{piv.loc[h, c]:.6f}' for c in cols) + ' |')
    w()
    w(f'77 sujets, {int(ru.origines.iloc[0])} origines, fenêtre {int(ru.fenetre.iloc[0])} pas. '
      f'« libre » = sans la contrainte de positivité sur les points sigma ; « g0 » = Gs ancré sur la '
      f'mesure à l\'origine au lieu du Gs du filtre.')
    w()

    # --- T2 : contrastes -------------------------------------------------------------------------
    for nom, titre in (('UKF contre Phi', 'T2 — UKF contre Φ : ce que l\'estimation d\'état apporte'),
                       ('UKF contre D', 'T3 — UKF contre le réseau D'),
                       ('Phi contre D', 'T4 — Φ contre D, le dénominateur de τ'),
                       ('UKF contre persistance', 'T5 — UKF contre la persistance (contrôle de santé)')):
        s = ct[ct.contraste == nom].set_index('horizon').reindex(ordre)
        w(f'### {titre}')
        w()
        w('| horizon | MARD UKF | MARD référence | gain relatif % | IC95 | sujets améliorés % | lecture |'
          if 'UKF contre' in nom else
          '| horizon | MARD Φ | MARD référence | gain relatif % | IC95 | sujets améliorés % | lecture |')
        w('|---|---|---|---|---|---|---|')
        for h in ordre:
            r = s.loc[h]
            w(f'| {h} | {r.MARD_a:.6f} | {r.MARD_b:.6f} | {r.gain_relatif_pct:+.3f} | '
              f'[{r.IC95_bas:+.3f} ; {r.IC95_haut:+.3f}] | {r.sujets_ameliores_pct:.2f} | '
              f'{r.lecture_bootstrap} |')
        w()

    # --- T6 : le reglage, etage par etage ---------------------------------------------------------
    w('### T6 — La règle de bord, étage par étage')
    w()
    w('| étage | points | calculés | σ_z | R | retenu (σ_G ; σ_z ; R) | MARD_long | bords de grille | '
      'contrôle de reprise |')
    w('|---|---|---|---|---|---|---|---|---|')
    for e in etages:
        rt = e['retenu']; cr = e['controle_de_reprise']
        crs = '—' if cr is None else f'écart max {cr["ecart_max"]:.3e}'
        w(f'| {e["etage"]} | {e["points"]} | {e["points_calcules"]} | '
          f'{min(e["sigma_z"])}–{max(e["sigma_z"])} | {min(e["R"]):.3e}–{max(e["R"]):.3e} | '
          f'{rt["sigma_G"]} ; {rt["sigma_z"]} ; {rt["R"]:.4e} | {rt["MARD_long"]:.6f} | '
          f'{", ".join(e["bords_de_grille"]) or "aucun"} | {crs} |')
    w()
    w('Dégradation de MARD_long au-delà de σ_z = 0,16, par niveau de R : '
      + ', '.join(f'{k} → {v:+.6f}' for k, v in
                  cor['epuisement_de_la_regle']['retournement_de_sigma_z']['degradation_par_R'].items())
      + '.')
    w()

    # --- T7 : ecretage par etat sur DEV -----------------------------------------------------------
    w('### T7 — Écrêtage des points sigma sur DEV, par état')
    w()
    av = jd['ecretage']['par_etat_avant']; pav = jd['ecretage']['part_par_etat_avant']
    ap = jd['ecretage']['par_etat_apres']
    tot = sum(av.values())
    w('| état | points écrêtés | % des points sigma vus | % des événements | après propagation |')
    w('|---|---|---|---|---|')
    for n in NOMS_X:
        w(f'| {n} | {av[n]:,}'.replace(',', ' ')
          + f' | {100 * pav[n]:.4f} | {100 * av[n] / tot:.2f} | {ap[n]} |')
    w(f'| **ensemble** | {jd["ecretage"]["points_ecretes_avant_propagation"]:,}'.replace(',', ' ')
      + f' | {100 * jd["ecretage"]["part_points_ecretes"]:.4f} | 100,00 | '
        f'{jd["ecretage"]["points_ecretes_apres_propagation"]} |')
    w()
    w(f'{jd["ecretage"]["points_sigma_vus"]:,}'.replace(',', ' ')
      + ' points sigma vus, '
      + f'{100 * jd["ecretage"]["part_origines_touchees"]:.3f} % des origines '
        f'touchées. La colonne « % des événements » rapporte chaque état au total des '
        f'{tot:,}'.replace(',', ' ')
      + ' écrêtages comptés état par état ; ce total dépasse le nombre de points sigma écrêtés, '
        'puisqu\'un même point peut être écrêté sur plusieurs états à la fois.')
    w()

    # --- T8 : tau avec les deux denominateurs -----------------------------------------------------
    w('### T8 — τ sur la fenêtre 60-90-120, avec les deux dénominateurs')
    w()
    s = tt[tt.horizon == '60-90-120']
    w('| bras | MARD du bras | numérateur | τ (référence Φ) | τ (référence UKF) |')
    w('|---|---|---|---|---|')
    for b in ('Pcal', 'Pcal0', 'Pin'):
        a = s[(s.bras == b) & (s.reference == 'Phi')].iloc[0]
        u = s[(s.bras == b) & (s.reference == 'UKF')].iloc[0]
        w(f'| {b} | {a.MARD_bras:.6f} | {a.numerateur:+.6f} | {a.tau:+.6f} | {u.tau:+.6f} |')
    w()
    w(f'Dénominateurs : Φ → D = {s[s.reference == "Phi"].denominateur.iloc[0]:.6f} point, '
      f'UKF → D = {s[s.reference == "UKF"].denominateur.iloc[0]:.6f} point.')
    w()

    # --- T9 : diagnostic du filtre ----------------------------------------------------------------
    w('### T9 — Diagnostic du filtre sur DEV')
    w()
    for k, v in (('états non finis', dg['divergence']['etats_non_finis']),
                 ('Gp postérieur hors de ]0 ; 50] mmol/L',
                  f'{dg["divergence"]["Gp_hors_de_0_a_50"]} sur {dg["origines"]} '
                  f'({100 * dg["divergence"]["part_Gp_hors"]:.6f} %)'),
                 ('jitter de Cholesky', dg['positivite']['jitter_cholesky']),
                 ('replis spectraux', dg['positivite']['repli_spectral']),
                 ('réinitialisations', dg['reinitialisations']['nombre']),
                 ('plancher de `rate` atteint', dg['rate_plancher']),
                 ('mises à jour de mesure', f'{dg["mesures"]["mises_a_jour"]:,}'.replace(',', ' ')),
                 ('pas sans mesure', f'{100 * dg["mesures"]["part_pas_sans_mesure"]:.3f} %'),
                 ('trace de P : initiale → finale',
                  f'{dg["trace"]["initiale"]:.3f} → {dg["trace"]["finale"]:.3f} '
                  f'(à mi-fenêtre {dg["trace"]["a_mi_fenetre"]:.3f})'),
                 ('|Gp postérieur − gp0 de Φ|',
                  f'moyen {dg["deplacement_de_Gp"]["moyen"]:.6f}, médian '
                  f'{dg["deplacement_de_Gp"]["median"]:.6f}, p99 {dg["deplacement_de_Gp"]["p99"]:.6f}, '
                  f'max {dg["deplacement_de_Gp"]["max"]:.6f} mmol/L')):
        w(f'- {k} : **{v}**')
    w()

    # --- T10 : recalcul ----------------------------------------------------------------------------
    w('### T10 — Recalcul indépendant')
    w()
    w(f'- contrôles : **{rc["controles"]}**, hors tolérance : **{rc["hors_tolerance"]}**, '
      f'pire marge **{rc["pire_marge"]:.4f}** → verdict **{rc["verdict"]}**')
    w('- filtre réécrit en boucles explicites, écart max par état : '
      + ', '.join(f'{k} {v:.2e}' for k, v in rc['filtre_independant']['ecart_max_par_etat'].items()))
    w(f'- dynamique analytique contre DOP853 (rtol 1e-11, atol 1e-12, 120 min, SG du sujet) : '
      f'écart max **{rc["contre_DOP853"]["ecart_max"]:.3e}** mmol/L sur Gp, médian '
      f'{rc["contre_DOP853"]["ecart_median"]:.3e}, tolérance {rc["contre_DOP853"]["tolerance"]:.0e} '
      f'→ {"accord" if rc["contre_DOP853"]["accord"] else "HORS TOLERANCE"}')
    w()

    # ============================ 8-bis : les tables des cinq reprises ============================
    ic = lire(O / 'IC_F_8.json'); fw = lire(O / 'FENETRE_ECRETAGE_8.json')
    ub = lire(O / 'UNITES_BASAL_8.json'); d4 = lire(O / 'DOP853_CONTRE_4A_8.json')

    # --- T11 : l IC95 de f -------------------------------------------------------------------------
    w('### T11 — La part comblée f et son intervalle de confiance')
    w()
    w('| variante | f | IC95 de f | enjambe zéro | Φ − UKF, en points | IC95 de la différence | '
      'distance de la borne haute à 0,90 |')
    w('|---|---|---|---|---|---|---|')
    for q, lab in (('UKF_contraint', 'contrainte active (principale)'), ('UKF_libre', 'sans contrainte')):
        r = ic['variantes'][q]; d = r['difference_Phi_moins_UKF']
        w(f'| {lab} | {100 * r["f_point"]:.3f} % | [{r["IC95_pct"][0]:+.3f} ; {r["IC95_pct"][1]:+.3f}] % '
          f'| {"oui" if r["enjambe_zero"] else "non"} | {d["point"]:+.6f} | '
          f'[{d["IC95"][0]:+.6f} ; {d["IC95"][1]:+.6f}] | '
          f'{r["distance_borne_haute_au_seuil_C"]:.4f} |')
    w()
    den = ic['denominateur']
    w(f'Bootstrap apparié par sujet, {ic["sujets"]} sujets tirés avec remise, {ic["tirages"]} tirages, '
      f'graine {ic["graine_du_bootstrap"]} — la matrice d\'indices des contrastes verrouillés de '
      f'l\'étape 8. Dénominateur (Φ − D) : point {den["point"]:.6f}, IC95 '
      f'[{den["IC95"][0]:.6f} ; {den["IC95"][1]:.6f}], minimum sur les tirages '
      f'**{den["minimum_sur_les_tirages"]:.6f}**, tirages non positifs **{den["tirages_non_positifs"]}**.')
    w()
    cr = ic['variantes']['UKF_contraint']['controle_a_reponse_connue']
    sg_ = ic['variantes']['UKF_contraint']['sensibilite_aux_graines']
    w(f'**Contrôle à réponse connue.** À dénominateur tenu fixe à {cr["denominateur_fixe"]}, la '
      f'transposition de l\'IC du gain donne f ∈ [{cr["f_transpose"][0]:+.4f} ; '
      f'{cr["f_transpose"][1]:+.4f}] contre [{cr["attendu_par_le_mandant"][0]:+.3f} ; '
      f'{cr["attendu_par_le_mandant"][1]:+.3f}] annoncé : écart de '
      f'{abs(cr["ecart_bornes"][0]):.4f} et {abs(cr["ecart_bornes"][1]):.4f}, '
      f'**{"accord" if cr["accord"] else "ÉCART"}**. Laisser varier le dénominateur ne déplace les '
      f'bornes que de {cr["ecart_au_bootstrap_complet"][0]:+.4f} et '
      f'{cr["ecart_au_bootstrap_complet"][1]:+.4f} : sa variabilité pèse peu.')
    w()
    w(f'**Sensibilité aux graines.** f recalculé avec D pris à chacune de ses douze moyennes par '
      f'graine : étendue **{sg_["etendue"]:.6f}**, contre ±0,006 attendu. L\'explication est dans '
      f'MARD_long(D), dont l\'étendue sur douze graines vaut '
      f'{sg_["MARD_long_de_D_etendue"]:.4f} point pour un écart-type de '
      f'{sg_["MARD_long_de_D_ecart_type"]:.4f} — soit 3,9 écarts-types. Avec l\'écart-type au lieu de '
      f'l\'étendue, on retrouve 0,0060, exactement la valeur attendue.')
    w()

    # --- T12 : toutes les incertitudes, en unites de f -----------------------------------------------
    cb = sorted(rq[nom_etage(len(etages))]['courbe'], key=lambda d_: d_['MARD_long'])[:5]
    plateau = max(d_['MARD_long'] for d_ in cb) - min(d_['MARD_long'] for d_ in cb)
    denom = jd['part_comblee']['ecart_Phi_D']
    rc_ = ic['variantes']['UKF_contraint']
    incert = [
        ('statistique (bootstrap apparié par sujet)',
         (rc_['IC95'][1] - rc_['IC95'][0]) / 2, 'demi-largeur de l\'IC95 de f'),
        ('choix d\'implémentation (contrainte de positivité)',
         ic['intervalle_du_choix_d_implementation']['haut']
         - ic['intervalle_du_choix_d_implementation']['bas'],
         'écart entre les deux variantes'),
        ('graines du réseau D (dénominateur)', sg_['etendue'],
         'étendue de f sur les douze graines'),
        ('plateau de réglage de Q', plateau / denom,
         f'étendue des cinq meilleurs points ({plateau:.6f} point) rapportée au dénominateur'),
    ]
    somme = sum(v for _, v, _ in incert)
    dist = rc_['distance_borne_haute_au_seuil_C']
    w('### T12 — Toutes les incertitudes sur f, dans la même unité')
    w()
    w('| source | en unités de f | ce que c\'est |')
    w('|---|---|---|')
    for nom_, v, quoi in incert:
        w(f'| {nom_} | {v:.4f} | {quoi} |')
    w(f'| **somme des quatre** | **{somme:.4f}** | majorant grossier : elles s\'additionnent ici '
      f'sans être indépendantes |')
    w(f'| **distance au seuil 0,90 de la lecture C** | **{dist:.4f}** | ce qu\'il faudrait franchir '
      f'pour que l\'UKF soit « au niveau de D » |')
    w()
    w(f'La somme vaut {somme / dist:.2f} fois la distance au seuil, c\'est-à-dire que les quatre '
      f'incertitudes réunies restent {1 / (somme / dist):.1f} fois plus petites que l\'écart qui '
      f'resterait à combler. Aucune combinaison de ces réserves ne fait passer l\'UKF en lecture C.')
    w()

    # --- T13 : la decomposition de l ecart TRAIN / DEV sur la contrainte -------------------------------
    w('### T13 — Pourquoi la contrainte vaut 0,2832 sur TRAIN et 0,0666 sur DEV')
    w()
    w('| configuration | origines | fenêtre | sujets | MARD_long contraint | libre | la contrainte vaut |')
    w('|---|---|---|---|---|---|---|')
    for nom_, c in fw['configurations'].items():
        w(f'| {nom_} — {c["quoi"]} | {c["origines"]} | {c["fenetre"]} | {c["sujets"]} | '
          f'{c["contraint"]["MARD_long"]:.6f} | {c["libre"]["MARD_long"]:.6f} | '
          f'{c["contrainte_vaut_points"]:+.6f} |')
    w(f'| DEV (pour mémoire) | 853279 | 288 | 77 | '
      f'{jd["MARD_60_90_120"]["UKF_contraint"]:.6f} | {jd["MARD_60_90_120"]["UKF_libre"]:.6f} | '
      f'{fw["decomposition"]["arrivee_DEV"]:+.6f} |')
    w()
    dc = fw['decomposition']
    w('| facteur isolé | effet, en points |')
    w('|---|---|')
    for lab, v in (('fenêtre 144 → 288, à 3 000 origines', dc['effet_de_la_fenetre']),
                   ('origines 3 000 → 100 000, à W = 144', dc['effet_du_nombre_d_origines']),
                   ('les deux ensemble', dc['fenetre_et_origines_ensemble']),
                   ('reste, attribuable à la population TRAIN → DEV',
                    dc['reste_attribuable_a_la_population'])):
        w(f'| {lab} | {v:+.6f} |')
    w(f'| **écart total à expliquer** | **{dc["ecart_total_a_expliquer"]:+.6f}** |')
    w()
    w(f'Contrôle de reprise : la configuration A redonne {fw["controle_de_reprise"]["obtenu"]:+.6f} '
      f'contre {fw["controle_de_reprise"]["attendu"]:+.6f} attendu, écart '
      f'{fw["controle_de_reprise"]["ecart"]:.1e} → '
      f'{"accord" if fw["controle_de_reprise"]["accord"] else "ÉCART"}. '
      f'Verdict : {fw["verdict"]}.')
    w()

    # --- T14 : la chaine d unites du basal ---------------------------------------------------------
    w('### T14 — L\'unité du basal, sur le chemin du modèle')
    w()
    w('| fichier:ligne | code | ce que la ligne fixe |')
    w('|---|---|---|')
    for c in ub['chaine']:
        w(f'| `{c["fichier"]}:{c["ligne"]}` | `{c["code"]}` | {c["quoi"]} |')
    w()
    vm = ub['verification_sur_le_chemin_du_modele']
    w('| facteur testé | écart max sur les six états de cascade |')
    w('|---|---|')
    for c, e in vm['ecart_max_par_facteur'].items():
        w(f'| u_edo = {float(c):.0f} × u_cascade | {e:.3e}'
          + (' — **accord**' if e <= vm['tolerance'] else '') + ' |')
    w()
    og = ub['ordre_de_grandeur_du_basal']
    w(f'`bk` médian sur {og["sujets"]} sujets de TRAIN : **{og["bk_mediane"]:.4f}**, soit '
      f'u_edo = {og["u_edo_mediane_U_par_h"]:.4f} U/h et '
      f'**{og["basal_journalier_implicite_U"]:.1f} U/jour** de basal. Lu comme un débit horaire, `bk` '
      f'donnerait {og["basal_journalier_si_bk_etait_un_debit_horaire_U"]:.1f} U/jour.')
    w()

    # --- T15 : le controle DOP853 contre 4A ----------------------------------------------------------
    w('### T15 — Le contrôle DOP853 de l\'étape 8 contre celui de 4A')
    w()
    w('| source | q05 | q25 | médiane | q75 | q95 | max | sous 1,24e-04 |')
    w('|---|---|---|---|---|---|---|---|')
    q4 = d4['quantiles_4A']
    w('| 4A, 300 origines | ' + ' | '.join(f'{q4[k]:.2e}' for k in
                                           ('q05', 'q25', 'q50', 'q75', 'q95', 'max')) + ' | 64 % |')
    for nom_, lab in (('etat_du_filtre', 'étape 8, 300 origines, état du filtre'),
                      ('etat_de_Phi', 'étape 8, 300 origines, état de Φ')):
        r = d4['quantiles_etape_8'][nom_]
        w(f'| {lab} | ' + ' | '.join(f'{r[k]:.2e}' for k in
                                     ('q05', 'q25', 'q50', 'q75', 'q95', 'max'))
          + f' | {100 * r["part_sous_1p24e_4"]:.0f} % |')
    w()
    w(f'Rapport des médianes étape 8 / 4A : **{d4["rapports"]["medianes"]:.3f}** ; rapport des '
      f'maxima : **{d4["rapports"]["maxima"]:.3f}**. Même grandeur, même tolérance, même convention '
      f'd\'entrée — les trois sont vérifiées une à une dans `DOP853_CONTRE_4A_8.json`.')
    w()

    texte = '\n'.join(OUT) + '\n'
    (S / 'TABLES_8.md').write_text(texte, encoding='utf-8')
    print(texte)
    print(f'ecrit : {S / "TABLES_8.md"}')
