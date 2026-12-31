"""Les quatre livrables des figures 4 et 5. python figures45.py

LECTURE SEULE sur toutes les etapes. N'ecrit que sous T1D_V6_FIGURES_4_5. VALIDATION n'est pas
rouverte : les tables de VALIDATION reprises ici ont ete ecrites par 3C, 6C et 7B.

  1. PLAUSIBILITE_PAR_BRAS.csv — la mesure de plausibilite, rangee par bras, avec la SOURCE de chaque
     cellule. Aucune valeur n'est recalculee : chacune vient d'un livrable existant, et les cases
     manquantes sont marquees « non mesure » plutot que comblees.
  2. MARD_PORD_PAR_GRAINE.csv — Pord, 12 graines x 8 horizons, DEV et VALIDATION, au format de
     RESULTATS_7.csv.
  3. MARD_PCAL0_VALIDATION_PAR_GRAINE.csv — Pcal0 sur VALIDATION, meme format. Il EXISTE deja :
     VALIDATION_7B.csv le porte ; c'est RESULTATS_7B.csv qui ne porte que DEV.
  4. UKF_PLAUSIBILITE.json — la reponse a la question du point 4, avec son controle a reponse connue.

CONTROLE A REPONSE CONNUE (regle adoptee apres 8-bis) : la mesure de plausibilite ne depend que de
theta et du basal median. On le PROUVE en rejouant `c_plausibilite.controle` sur quelques sujets de
DEV et en comparant a PLAUSIBILITE_DEV.csv, qui a ete ecrit par 3C. Si la reproduction echoue, le
raisonnement du point 4 ne tient pas et le script s'arrete.
"""
import os
import sys, json
from pathlib import Path
for p in (os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C', 'code'),):
    sys.path.insert(0, p)
# c_plausibilite charge numba et MKL par `commun` ; l'importer AVANT numpy evite le double
# chargement de libiomp5md.dll (OMP: Error #15).
import c_plausibilite as CP
import numpy as np, pandas as pd

C3 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3C'))
E6B = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6B'))
E6C = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_6C'))
E7 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_7'))
E7B = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_7B'))
E8 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_8'))
O = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_FIGURES_4_5'))
(O / 'code').mkdir(parents=True, exist_ok=True)

N_CONTROLE = 6           # sujets de DEV rejoues pour le controle a reponse connue
TOL = 1e-6               # PLAUSIBILITE_DEV.csv est arrondi a 6 decimales

# Quel bras emploie quel jeu de parametres. Lu dans commun6c.theta() et dans les verrous de 6C/7/7B.
PRIOR_DU_BRAS = {
    'D':     (None, 'aucun prior : lambda = 0 et aucune entree de physique'),
    'Pcal':  ('3C', 'theta_PCAL.npy de 3C'),
    'Pcal0': ('3C', 'theta_PCAL.npy de 3C, lambda = 0'),
    'Pin':   ('3C', 'theta_PCAL.npy de 3C, prior en entree'),
    'Pord':  ('6B', 'theta_SGFIXE.npy de 6B, SG fixe, r = 100'),
    'UKF':   ('3C', 'theta_PCAL.npy de 3C, INCHANGE (mandat 8 : « ne les touche pas »)'),
}
# Les colonnes de PLAUSIBILITE_SG_FIXE_6B.csv, qui porte sur TRAIN (696 sujets).
COL_6B = {'3C': '3C, sans contrainte', '6B': 'contraint, SG fixe, r=100'}
GRANDEURS = ('Part de sensibilite dans [0,5 ; 6] mmol/L/U',
             "Part respectant l ordre, tolerance 1e-3",
             'Sensibilite a 1 U : mediane',
             'Reponse a 50 g, 120 min', 'Reponse a 1 U, 120 min',
             'Part des evenements : mediane', 'Gref : part dans [4 ; 16]')


def ecrire_json(f, x):
    f.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    # ---------- controle a reponse connue : la mesure ne depend que de theta et du basal ----------
    th = np.load(C3 / 'donnees_privees' / 'DEV_CAL' / 'theta_PCAL.npy')
    mt = pd.read_pickle(C3 / 'donnees_privees' / 'DEV_CAL' / 'patients.pkl')
    bas = mt.basal_median_U_par_min.to_numpy(float)
    ref = pd.read_csv(C3 / 'sorties' / 'PLAUSIBILITE_DEV.csv', encoding='utf-8-sig')
    ref = ref[ref.partition == 'DEV'].set_index('indice')
    pires = {}
    for p in range(N_CONTROLE):
        c = CP.controle(th[p], float(bas[p]))
        for k, v in c.items():
            if k in ref.columns:
                e = abs(float(v) - float(ref.loc[p, k]))
                pires[k] = max(pires.get(k, 0.), e)
    pire = max(pires.values())
    print(f'controle a reponse connue : {N_CONTROLE} sujets de DEV rejoues, ecart max {pire:.2e} '
          f'(tolerance {TOL:.0e}) -> {"accord" if pire <= TOL else "ECART"}')
    assert pire <= TOL, ('la mesure de plausibilite ne se reproduit pas : le raisonnement du point 4, '
                         'qui repose sur « elle ne depend que de theta », ne tient plus')

    # ---------- 1. la plausibilite par bras ----------
    p6b = pd.read_csv(E6B / 'PLAUSIBILITE_SG_FIXE_6B.csv', encoding='utf-8-sig').set_index('grandeur')
    js = {p: json.loads((C3 / 'sorties' / f'PLAUSIBILITE_{p}.json').read_text(encoding='utf-8'))
          for p in ('TRAIN', 'DEV', 'VALIDATION')}
    L = []
    for bras, (prior, quoi) in PRIOR_DU_BRAS.items():
        for g in GRANDEURS:
            if prior is None:
                val, src = None, 'sans objet : ce bras n a pas de prior'
            else:
                val = float(p6b.loc[g, COL_6B[prior]])
                src = f'PLAUSIBILITE_SG_FIXE_6B.csv, colonne « {COL_6B[prior]} », TRAIN (696 sujets)'
            L.append(dict(bras=bras, prior=prior or 'aucun', parametres=quoi, partition='TRAIN',
                          grandeur=g, valeur=val, source=src))
        # les trois partitions, mais pour la seule grandeur que 3C a publiee par partition
        for part in ('TRAIN', 'DEV', 'VALIDATION'):
            if prior == '3C':
                val = js[part]['part_sensibilite_dans_0p5_6']
                src = f'PLAUSIBILITE_{part}.json de 3C, part_sensibilite_dans_0p5_6'
            elif prior == '6B':
                val, src = (float(p6b.loc[GRANDEURS[0], COL_6B['6B']]),
                            'PLAUSIBILITE_SG_FIXE_6B.csv, TRAIN uniquement') if part == 'TRAIN' \
                    else (None, 'NON MESURE : 6B n a publie la plausibilite que sur TRAIN')
            else:
                val, src = None, 'sans objet : ce bras n a pas de prior'
            L.append(dict(bras=bras, prior=prior or 'aucun', parametres=quoi, partition=part,
                          grandeur=GRANDEURS[0] + ' (par partition)', valeur=val, source=src))
    T = pd.DataFrame(L)
    T.to_csv(O / 'PLAUSIBILITE_PAR_BRAS.csv', index=False, encoding='utf-8-sig')
    n_manque = int(T.valeur.isna().sum())
    print(f'1. PLAUSIBILITE_PAR_BRAS.csv : {len(T)} lignes, {n_manque} cases sans valeur '
          f'(« non mesure » ou « sans objet »)')

    # ---------- 2. Pord par graine ----------
    dev = pd.read_csv(E6C / 'RESULTATS_6C.csv', encoding='utf-8-sig')
    val = pd.read_csv(E6C / 'VALIDATION_6C.csv', encoding='utf-8-sig')
    a = dev[dev.bras == 'Pord'].copy(); a.insert(0, 'partition', 'DEV')
    b = val[val.bras == 'Pord'].copy(); b.insert(0, 'partition', 'VALIDATION')
    P = pd.concat([a, b], ignore_index=True)
    P.to_csv(O / 'MARD_PORD_PAR_GRAINE.csv', index=False, encoding='utf-8-sig')
    gr = sorted(g for g in P.graine.unique() if str(g) != 'moyenne')
    print(f'2. MARD_PORD_PAR_GRAINE.csv : {len(P)} lignes | {len(gr)} graines + la moyenne | '
          f'{P.horizon.nunique()} horizons | partitions {sorted(P.partition.unique())}')

    # ---------- 3. Pcal0 sur VALIDATION ----------
    v7b = pd.read_csv(E7B / 'VALIDATION_7B.csv', encoding='utf-8-sig')
    Q = v7b[v7b.bras == 'Pcal0'].copy(); Q.insert(0, 'partition', 'VALIDATION')
    Q.to_csv(O / 'MARD_PCAL0_VALIDATION_PAR_GRAINE.csv', index=False, encoding='utf-8-sig')
    print(f'3. MARD_PCAL0_VALIDATION_PAR_GRAINE.csv : {len(Q)} lignes | '
          f'{Q.sujets.iloc[0]:.0f} sujets, {Q.origines.iloc[0]:.0f} origines | '
          f'source VALIDATION_7B.csv, AUCUN calcul')

    # ---------- 4. la plausibilite de l UKF ----------
    r8 = pd.read_csv(E8 / 'RESULTATS_UKF_8.csv', encoding='utf-8-sig')
    ukf_long = float(r8[(r8.predicteur == 'UKF') & (r8.horizon == '60-90-120')].MARD.iloc[0])
    phi_long = float(r8[(r8.predicteur == 'Phi') & (r8.horizon == '60-90-120')].MARD.iloc[0])
    ukf5 = float(r8[(r8.predicteur == 'UKF') & (r8.horizon == '5')].MARD.iloc[0])
    ec8 = json.loads((E8 / 'ECRETAGE_8.json').read_text(encoding='utf-8'))
    dg8 = json.loads((E8 / 'DIAGNOSTIC_FILTRE_8.json').read_text(encoding='utf-8'))
    ecrire_json(O / 'UKF_PLAUSIBILITE.json', dict(
        question='la plausibilite physiologique de l UKF a-t-elle ete mesuree ?',
        reponse_courte='NON au sens de c_plausibilite.py — et il n y a rien a mesurer, parce que '
                       'cette grandeur ne depend que de theta, et que l UKF emploie theta_PCAL '
                       'INCHANGE. Sa plausibilite EST celle de Pcal, Pcal0 et Pin.',
        pourquoi=dict(
            ce_dont_la_mesure_depend='theta = (kappa_I, kappa_M, Gref, SG) et le basal median du '
                                     'sujet ; l etat initial est fixe a Gp = Gs = 9 mmol/L et '
                                     'cascades vides, identique pour tous',
            theta_de_l_UKF='theta_PCAL.npy de 3C, impose par le §2 du mandat 8 : « Memes theta, meme '
                           'EDO, meme operateur capteur. Si tu changes aussi les theta, le contraste '
                           'ne veut plus rien dire. Ne les touche pas. »',
            controle=f'{N_CONTROLE} sujets de DEV rejoues par c_plausibilite.controle : ecart max '
                     f'{pire:.2e} contre PLAUSIBILITE_DEV.csv',
            consequence='sur l axe « part de sensibilite dans [0,5 ; 6] », l UKF est AU MEME POINT '
                        'que Pcal : 22,84 % sur TRAIN, 22,08 % sur DEV, 20,44 % sur VALIDATION'),
        ce_que_la_contrainte_de_l_UKF_contraint=dict(
            quoi='la positivite des ETATS (points sigma projetes sur l orthant positif), pas les '
                 'parametres',
            part_de_points_sigma_ecretes_sur_DEV=dg8['ecretage']['part_points_ecretes'],
            ecretage_apres_propagation=dg8['ecretage']['points_ecretes_apres_propagation'],
            Gp_jamais_negatif_sans_contrainte=ec8['sans_contrainte']['gp_negatif_sans_contrainte'],
            lecture='la dynamique de Phi ne produit jamais d etat negatif : sur cet axe-la, TOUS les '
                    'bras qui emploient Phi sont a 100 %, y compris Pcal. Cet axe ne separe donc '
                    'aucun bras.'),
        attention_a_la_figure=('le mandat 8-ter ecrit « il est contraint a la variete physique, donc '
                               'tres plausible ». C est vrai de ses ETATS et faux de ses PARAMETRES. '
                               'Si l axe de la figure 4 est la plausibilite du prior, l UKF se place '
                               'exactement sur Pcal, et non en haut : il ne faut pas le dessiner '
                               'ailleurs.'),
        ce_qui_reste_vrai_et_qui_sert_la_figure=dict(
            MARD_long_UKF=ukf_long, MARD_long_Phi=phi_long,
            ecart=round(ukf_long - phi_long, 6),
            MARD_5_UKF=ukf5,
            lecture='l erreur longue de l UKF est bien celle de Phi a 0,11 point pres, donc le point '
                    '« reparer l etat ne deplace pas le bras le long du compromis » tient — mais il '
                    'se lit sur l axe de l ERREUR, pas sur celui de la plausibilite'),
        si_une_autre_plausibilite_est_voulue=(
            'une mesure de plausibilite de l ETAT RECONSTRUIT par le filtre n existe pas et n est '
            'definie nulle part dans le projet. Elle serait un calcul neuf, et il faudrait d abord '
            'dire ce qu elle mesure : part d origines a etats tous positifs ? part d insuline active '
            'dans une plage clinique ? Ce n est pas derivable des sorties existantes.'),
        les_trois_csv_de_l_etape_8=[str(E8 / n) for n in
                                    ('RESULTATS_UKF_8.csv', 'CONTRASTES_8.csv',
                                     'TAU_SENSIBILITE_8.csv')]))
    print(f'4. UKF_PLAUSIBILITE.json : plausibilite NON mesuree, et identique a Pcal par identite '
          f'des theta (controle a {pire:.2e})')
    print(f'\necrit sous {O}')
