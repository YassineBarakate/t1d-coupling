"""Controle des chiffres du MANDAT 6E contre les livrables de 6D et de 6B. python a_controle6e.py

Le mandat exige : « Verifie les chiffres de ce mandat contre les livrables de 6D plutot que de les
accepter. Quatre chiffres des mandats precedents etaient faux [...] si la premisse d'un test ne tient
pas, dis-le et ne l'execute pas. »

Rien n'est calcule ici : chaque chiffre est RELU dans son fichier source.

Sortie : sorties\\CONTROLE_MANDAT_6E.json
"""
from commun6e import *

# ------------------------------------------------- le tableau du mandat, recopie tel qu'il est ecrit
TABLEAU = {       # horizon : (rapport Pcal, rapport Pord, mauvais sens Pcal %, mauvais sens Pord %)
    15: (0.542, 1.172, 32.8, 40.2),
    30: (0.520, 1.449, 35.6, 40.0),
    60: (0.554, 1.421, 36.0, 36.9),
    120: (0.629, 1.187, 34.2, 33.3),
}
# « 48 % des hausses de MetaboNet n'ont aucun repas note »
PART_HAUSSES = 48.0
# « Avec kappa_I multiplie par 3,8 »
FACTEUR_KI = 3.8


def proche(lu, ecrit, dec):
    """Conforme si l'ecriture du mandat est l'arrondi du chiffre source a sa propre decimale."""
    return abs(round(float(lu), dec) - float(ecrit)) <= 10 ** -dec / 2 + 1e-12


if __name__ == '__main__':
    ctrl = []
    T = pd.read_csv(O6D / 'AMPLITUDE_PRIOR_6D.csv', encoding='utf-8-sig')
    dev = T[T.partition == 'DEV'].set_index(['bras', 'horizon'])

    # --- 1. les seize cellules du tableau -----------------------------------------------------
    for h, (rc, ro, sc, so) in TABLEAU.items():
        for bras, rap, sens, dr, ds in (('Pcal', rc, sc, 3, 1), ('Pord', ro, so, 3, 1)):
            r = dev.loc[(bras, h)]
            ctrl.append(dict(quoi=f'rapport_amplitude|{bras}|{h}', mandat=rap,
                             source=float(r.rapport_median), fichier='AMPLITUDE_PRIOR_6D.csv',
                             colonne='rapport_median', conforme=proche(r.rapport_median, rap, dr)))
            ctrl.append(dict(quoi=f'mauvais_sens|{bras}|{h}', mandat=sens,
                             source=float(r.mauvais_sens_pct), fichier='AMPLITUDE_PRIOR_6D.csv',
                             colonne='mauvais_sens_pct', conforme=proche(r.mauvais_sens_pct, sens, ds)))

    # --- 2. « moins bon predicteur que la persistance des 10 minutes » -------------------------
    pord = {int(h): dev.loc[('Pord', h)] for h in H}
    pcal = {int(h): dev.loc[('Pcal', h)] for h in H}
    pire = [h for h in H if pord[h].MARD_prior_nu > pord[h].MARD_persistance]
    bat = [h for h in H if pcal[h].MARD_prior_nu < pcal[h].MARD_persistance]
    ctrl.append(dict(quoi='Pord_pire_que_persistance_des_10min', mandat='>= 10 min',
                     source=f'horizons perdants : {pire}', fichier='AMPLITUDE_PRIOR_6D.csv',
                     colonne='MARD_prior_nu vs MARD_persistance',
                     conforme=(pire == [10, 15, 30, 60, 90, 120])))
    ctrl.append(dict(quoi='Pcal_bat_persistance_partout', mandat='7 horizons sur 7',
                     source=f'horizons gagnants : {bat}', fichier='AMPLITUDE_PRIOR_6D.csv',
                     colonne='MARD_prior_nu vs MARD_persistance', conforme=(len(bat) == 7)))

    # --- 3. « 48 % des hausses n'ont aucun repas note » ----------------------------------------
    # Le CSV est par sujet ; la part globale est l'agregat consigne dans le JSON de 6D. On la
    # RECALCULE depuis le CSV pour ne pas se fier a l'agregat seul.
    Q = pd.read_csv(O6D / 'QUALITE_JOURNAUX_6D.csv', encoding='utf-8-sig')
    J = lire(O6D / 'sorties' / 'QUALITE_JOURNAUX_6D.json')['par_partition']
    for part in ('DEV', 'TRAIN'):
        q = Q[Q.partition == part]
        recalc = 100 * q.hausses_sans_repas_tous.sum() / q.hausses_tous.sum()
        ctrl.append(dict(quoi=f'part_hausses_sans_repas|{part}', mandat=PART_HAUSSES,
                         source=round(float(recalc), 3), fichier='QUALITE_JOURNAUX_6D.csv',
                         colonne='somme(hausses_sans_repas_tous)/somme(hausses_tous)',
                         conforme=proche(recalc, PART_HAUSSES, 0)))
        ctrl.append(dict(quoi=f'agregat_JSON_coherent|{part}', mandat=J[f'{part}|tous']['part_globale_pct'],
                         source=round(float(recalc), 3), fichier='QUALITE_JOURNAUX_6D.json',
                         colonne='part_globale_pct',
                         conforme=abs(recalc - J[f'{part}|tous']['part_globale_pct']) < 1e-3))

    # --- 4. « kappa_I multiplie par 3,8 » -------------------------------------------------------
    t3 = np.load(theta('Pcal', 'TRAIN')); t6 = np.load(theta('Pord', 'TRAIN'))
    assert t3.shape == t6.shape
    med3 = np.median(t3, 0); med6 = np.median(t6, 0)
    nom = ('kappa_I', 'kappa_M', 'Gref', 'SG')
    fact = {n: dict(mediane_Pcal=round(float(med3[j]), 6), mediane_Pord=round(float(med6[j]), 6),
                    rapport_des_medianes=round(float(med6[j] / med3[j]), 4),
                    mediane_du_rapport_par_sujet=round(float(np.median(t6[:, j] / t3[:, j])), 4))
            for j, n in enumerate(nom)}
    ctrl.append(dict(quoi='facteur_kappa_I', mandat=FACTEUR_KI,
                     source=fact['kappa_I']['rapport_des_medianes'],
                     fichier='theta_PCAL.npy / theta_SGFIXE.npy (TRAIN, r100)',
                     colonne='mediane de kappa_I',
                     conforme=proche(fact['kappa_I']['rapport_des_medianes'], FACTEUR_KI, 1)))
    ctrl.append(dict(quoi='facteur_SG', mandat='(non cite par le mandat)',
                     source=fact['SG']['rapport_des_medianes'],
                     fichier='theta_PCAL.npy / theta_SGFIXE.npy (TRAIN, r100)',
                     colonne='mediane de SG', conforme=None))

    C = pd.DataFrame(ctrl)
    verdict = 'TOUS CONFORMES' if bool(C.conforme.dropna().all()) else 'ECARTS'
    for _, r in C.iterrows():
        if r.conforme is None:
            continue
        print(f'  {"OK " if r.conforme else "ECART"}  {r.quoi:42s} mandat {str(r.mandat):>10s} '
              f'source {str(r.source)}')
    print()
    print('facteurs Pord / Pcal sur TRAIN (696 sujets) :')
    for n in nom:
        f = fact[n]
        print(f'  {n:8s} mediane {f["mediane_Pcal"]:>9.5f} -> {f["mediane_Pord"]:>9.5f}  '
              f'rapport des medianes {f["rapport_des_medianes"]:>7.3f}  '
              f'mediane du rapport par sujet {f["mediane_du_rapport_par_sujet"]:>7.3f}')
    print()
    print('VERDICT DU CONTROLE :', verdict)
    ecrire(S6 / 'CONTROLE_MANDAT_6E.json',
           dict(quand=maintenant(), verdict=verdict, statut='relecture, aucun calcul',
                controles=C.to_dict('records'), facteurs_parametres=fact))
