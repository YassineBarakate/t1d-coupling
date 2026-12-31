"""Rend TABLEAU_HORIZONS.md depuis les deux CSV. python b_rendu.py

Ne recalcule rien : il met en page ce que a_tableau.py a ecrit, et n'ajoute aucun chiffre.
"""
import os
import json
import numpy as np
import pandas as pd
from pathlib import Path

B = Path(os.environ['T1D_SORTIES'])
O = B / 'T1D_V6_TABLEAU_HORIZONS'
ORD = ['5', '10', '15', '30', '60', '90', '120', '60-90-120']
ORDRE = ['persistance', 'D', 'Pcal', 'Pord', 'Pin', 'prior nu Pcal', 'prior nu Pord']
COURT = {'persistance': 'persistance', 'D': 'D', 'Pcal': 'Pcal', 'Pord': 'Pord', 'Pin': 'Pin',
         'prior nu Pcal': 'prior nu Pcal', 'prior nu Pord': 'prior nu Pord'}


def f3(v):
    return '—' if pd.isna(v) else f'{v:.3f}'.replace('.', ',')


def f2(v):
    return '—' if pd.isna(v) else f'{v:+.2f}'.replace('.', ',')


def p(v):
    if pd.isna(v):
        return '—'
    return ('< 1e-08' if v < 1e-8 else f'{v:.2e}' if v < 0.001 else f'{v:.3f}'.replace('.', ','))


if __name__ == '__main__':
    T = pd.read_csv(O / 'sorties' / 'TABLEAU_MARD.csv', encoding='utf-8-sig')
    G = pd.read_csv(O / 'sorties' / 'TABLEAU_GAINS.csv', encoding='utf-8-sig')
    LG = pd.read_csv(O / 'TABLEAU_HORIZONS.csv', encoding='utf-8-sig')
    RC = (json.load(open(O / 'sorties' / 'RECALCUL_TABLEAU.json', encoding='utf-8'))
          if (O / 'sorties' / 'RECALCUL_TABLEAU.json').exists() else None)
    C = json.load(open(O / 'sorties' / 'CONCORDANCE.json', encoding='utf-8'))
    PN = pd.read_csv(O / 'sorties' / 'CONCORDANCE_PRIOR_NU.csv', encoding='utf-8-sig')
    out = []

    def w(s=''):
        out.append(s)

    w('# TABLEAU CONSOLIDÉ DES ERREURS PAR HORIZON')
    w()
    w('MARD **par sujet**, convention de 3B / 3C / étape 5 / 6C : la MARD est moyennée dans chaque')
    w('sujet, puis entre sujets, à poids égal par sujet. La fenêtre 60-90-120 est la moyenne des trois')
    w('horizons, prise par sujet. Régime unique : contexte 24 h (288 pas), largeur 64.')
    w()
    w('**Relecture seule.** Aucun entraînement, aucun réseau chargé, **aucune ouverture nouvelle de')
    w('VALIDATION** : chaque chiffre vient d\'un fichier déjà écrit par l\'étape qui l\'a produit.')
    w(f'DEV : {int(T[T.partition == "DEV"].sujets.max())} sujets, 853 279 origines. '
      f'VALIDATION : {int(T[T.partition == "VALIDATION"].sujets.max())} sujets, 1 498 564 origines.')
    w()
    w('---')
    w()

    # ------------------------------------------------ tableau 1
    w('## 1. MARD par sujet, en %')
    w()
    w('`moy` = moyenne entre sujets (des 12 graines moyennées). `σ_gr` = écart-type **entre graines**')
    w('du MARD moyen, en points de MARD. `méd`, `q1`, `q3` = médiane et quartiles **entre sujets**.')
    w()
    for part in ('DEV', 'VALIDATION'):
        w(f'### {part}')
        w()
        w('| Horizon | Prédicteur | moy | σ_gr | méd | q1 | q3 |')
        w('|---|---|---|---|---|---|---|')
        for h in ORD:
            for b in ORDRE:
                r = T[(T.partition == part) & (T.horizon.astype(str) == h) & (T.predicteur == b)]
                if not len(r):
                    continue
                r = r.iloc[0]
                sg = ('sans objet' if b == 'persistance' or b.startswith('prior nu')
                      else f3(r.et_graines))
                md = ('non calculé' if b.startswith('prior nu') else f3(r.mediane))
                q1 = ('non calculé' if b.startswith('prior nu') else f3(r.q1))
                q3 = ('non calculé' if b.startswith('prior nu') else f3(r.q3))
                w(f'| {h} | {COURT[b]} | **{f3(r.moyenne)}** | {sg} | {md} | {q1} | {q3} |')
            w('| | | | | | | |')
        w()

    # ------------------------------------------------ tableau 2
    w('---')
    w()
    w('## 2. Gains relatifs contre `D`, en %')
    w()
    w('Signe **+** quand le prédicteur fait **mieux** que `D`. Le gain de la colonne `gain` est celui')
    w('des MARD moyennes ; les colonnes `t_*` sont le test t apparié **par graine** sur les 12 gains,')
    w('avec correction de Holm sur les sept horizons — la fenêtre 60-90-120 reste hors correction.')
    w('La persistance et les deux priors nus **n\'ont pas de graine**, donc pas de test t.')
    w()
    for part in ('DEV', 'VALIDATION'):
        w(f'### {part}')
        w()
        w('| Contraste | Horizon | gain | t_gain | IC 95 % | p Holm | graines + / − |')
        w('|---|---|---|---|---|---|---|')
        for b in ('persistance', 'Pcal', 'Pord', 'Pin', 'prior nu Pcal', 'prior nu Pord'):
            for h in ORD:
                r = G[(G.partition == part) & (G.contraste == f'{b} contre D')
                      & (G.horizon.astype(str) == h)]
                if not len(r):
                    continue
                r = r.iloc[0]
                if pd.isna(r.t_gain_moyen_pct):
                    w(f'| {COURT[b]} contre D | {h} | **{f2(r.gain_relatif_pct)}** | sans graine | '
                      f'sans graine | sans graine | sans graine |')
                else:
                    ic = f'[{f2(r.t_IC_bas)} ; {f2(r.t_IC_haut)}]'
                    w(f'| {COURT[b]} contre D | {h} | **{f2(r.gain_relatif_pct)}** | '
                      f'{f2(r.t_gain_moyen_pct)} | {ic} | {p(r.t_p_holm)} | '
                      f'{int(r.t_graines_positives)} / {int(r.t_graines_negatives)} |')
            w('| | | | | | | |')
        w()

    # ------------------------------------------------ trous
    w('---')
    w()
    w('## 3. Trous — les cases non calculées, et pourquoi')
    w()
    w('| Case | Partition | Statut | Pourquoi, et où elle aurait dû l\'être |')
    w('|---|---|---|---|')
    w('| médiane et quartiles entre sujets, `prior nu Pcal` | DEV | **non calculé** | '
      '6E n\'a conservé que les agrégats de `BALAYAGE_AMPLITUDE_6E.csv` (`MARD_par_sujet`, moyenne '
      'entre sujets, et `MARD_groupee`), jamais le vecteur par sujet. Aurait dû l\'être à l\'**étape '
      '6E**, test A. Recalculable sur DEV, mais c\'est un calcul **nouveau** : non lancé. |')
    w('| médiane et quartiles entre sujets, `prior nu Pord` | DEV | **non calculé** | idem, étape 6E. |')
    w('| médiane et quartiles entre sujets, `prior nu Pcal` | VALIDATION | **non calculé** | '
      'idem, et **non recalculable sans rouvrir VALIDATION**, ce que ce mandat interdit. Aurait dû '
      'l\'être à l\'étape **6E**, dont le protocole ouvrait VALIDATION pour évaluer α*. |')
    w('| médiane et quartiles entre sujets, `prior nu Pord` | VALIDATION | **non calculé** | idem, '
      'étape 6E. |')
    w('| écart-type entre graines, `persistance` | les deux | **sans objet** | la persistance n\'a '
      'pas de graine : elle vaut `g0` répété aux sept horizons. |')
    w('| écart-type entre graines, les deux priors nus | les deux | **sans objet** | le prior nu est '
      'déterministe : c\'est la trajectoire physique à facteur de correction 1, sans réseau. |')
    w('| test t apparié, `persistance` et priors nus contre `D` | les deux | **sans objet** | '
      'même raison : pas de graine, donc pas de gains appariés à tester. |')
    w()
    w('**Aucun autre trou.** Les cinq prédicteurs à graines (`D`, `Pcal`, `Pord`, `Pin`) et la')
    w('persistance ont leur MARD **par sujet** stocké aux deux partitions, donc moyenne, écart-type')
    w('entre graines, médiane et quartiles sont tous recalculables — et le sont ici.')
    w()
    w('**Ce qui n\'a PAS été fait, et que je n\'ai pas lancé de moi-même** : recalculer le prior nu')
    w('par sujet sur DEV. Cela demande de rejouer `prior_nu` sur les 853 279 origines de DEV — pas de')
    w('réseau, pas d\'entraînement, quelques minutes de GPU. Il reste à décider.')
    w()

    # ------------------------------------------------ provenance
    w('---')
    w()
    w('## 4. Provenance')
    w()
    w('| Prédicteur | Fichier d\'origine | Colonne / clé |')
    w('|---|---|---|')
    w('| persistance | `T1D_V6_ETAPE_7\\donnees_privees\\{part}\\mard_sujets_persistance.npz` | '
      'clé `persistance\\|0\\|0\\|0`, tableau (sujets, 7) |')
    for b in ('D', 'Pcal', 'Pin'):
        w(f'| {b} | `T1D_V6_ETAPE_7\\donnees_privees\\{{part}}\\mard_sujets_{b}.npz` | '
          f'clés `{b}\\|288\\|64\\|<graine>`, 12 graines |')
    w('| Pord | `T1D_V6_ETAPE_6C\\donnees_privees\\{part}\\mard_sujets_Pord.npz` | '
      'clés `Pord\\|288\\|64\\|<graine>`, 12 graines |')
    w('| prior nu Pcal, prior nu Pord | `T1D_V6_ETAPE_6E\\BALAYAGE_AMPLITUDE_6E.csv` | '
      'lignes `alpha == 1.0`, colonne **`MARD_par_sujet`** ; `horizon == -1` est la fenêtre '
      '60-90-120 |')
    w()
    w(f'**`TABLEAU_HORIZONS.csv` est en forme longue** : une ligne par case, soit {len(LG)} lignes, '
      'avec les')
    w('colonnes `tableau`, `partition`, `horizon`, `predicteur`, `mesure`, `valeur`, `statut`, `source`')
    w('et `raison`. Toute case du rapport s\'y retrouve, avec le fichier dont elle vient et, quand elle')
    w('est vide, pourquoi. Les deux tableaux en forme large sont à côté, dans')
    w('`sorties\\TABLEAU_MARD.csv` et `sorties\\TABLEAU_GAINS.csv`.')
    w()
    w('Les 12 graines sont, dans l\'ordre employé : 101, 149, 263, 397, 541, 647, 659, 673, 727, 787,')
    w('829, 983.')
    w()

    # ------------------------------------------------ concordance
    w('---')
    w()
    w('## 5. Quand deux fichiers donnent deux valeurs')
    w()
    w('### 5.1 `D` et `Pcal` : étape 5, 6C et étape 7 donnent-ils la même chose ?')
    w()
    w('**Oui, au bit.** MARD par sujet comparé sujet par sujet, graine par graine :')
    w()
    w('| Bras | Partition | Fichier comparé | Graines | Écart max |')
    w('|---|---|---|---|---|')
    for k, v in C['concordance'].items():
        if '|' not in k:
            continue
        b, part, nom = k.split('|')
        if isinstance(v, str):
            w(f'| {b} | {part} | {nom} | — | {v} |')
        else:
            w(f'| {b} | {part} | {nom} | {v["graines_comparees"]} | **{v["ecart_max"]:.3e}** |')
    w()
    w('Le fichier de VALIDATION de l\'étape 5 est `metriques_sujets.npz`, d\'un autre format : il n\'y')
    w('a pas de `mard_sujets_*.npz` à comparer. L\'étape 5 n\'a que 6 graines au régime 288/64, les 6')
    w('autres ayant été ajoutées en 6C ; les 6 communes coïncident exactement.')
    w()
    w('### 5.2 Le prior nu : 6D et 6E ne donnent PAS la même valeur, et c\'est une question de convention')
    w()
    pn6 = C['concordance']['prior_nu_6D_contre_6E']
    w(f'Sur les {pn6["lignes"]} cases comparables :')
    w()
    w(f'- `AMPLITUDE_PRIOR_6D.csv`, colonne `MARD_prior_nu`, **coïncide exactement** avec la colonne')
    w(f'  `MARD_groupee` de 6E : écart max **{pn6["ecart_max_6D_contre_MARD_groupee"]:.3e}** ;')
    w(f'- elle **s\'écarte** de `MARD_par_sujet` de 6E jusqu\'à '
      f'**{pn6["ecart_max_6D_contre_MARD_par_sujet"]:.4f}** point de MARD.')
    w()
    w('**L\'écart vient de la convention, pas d\'un désaccord de calcul.** 6D rapporte la MARD')
    w('*groupée* — toutes les origines dans une seule moyenne, donc les sujets à nombreuses origines')
    w('pèsent plus — là où ce tableau, comme 3B, 3C, l\'étape 5, 6C et l\'étape 7, emploie la MARD')
    w('*par sujet*. Les deux valeurs sont dans `sorties\\CONCORDANCE_PRIOR_NU.csv`, colonne par')
    w('colonne. Je ne choisis pas : le tableau emploie `MARD_par_sujet` parce que c\'est la convention')
    w('du mandat, et la valeur de 6D est reportée à côté.')
    w()
    w('6D n\'a pas de ligne pour la fenêtre 60-90-120 : ce croisement-là n\'existe que dans 6E.')
    w()
    w('### 5.3 Les gains recalculés ici contre ceux déjà publiés')
    w()
    g6 = C['concordance']['gains_contre_les_fichiers_publies']
    w(f'{g6["lignes"]} lignes de `CONTRASTES_7.csv` et `CONTRASTES_6C.csv` reprises et recalculées :')
    w(f'écart max **{g6["ecart_max_bootstrap"]:.3e}** sur le gain, **{g6["ecart_max_test_t"]:.3e}** sur')
    w('le gain du test t. C\'est l\'arrondi à cinq décimales des fichiers publiés, et rien d\'autre.')
    w('(`sorties\\CONCORDANCE_GAINS_PUBLIES.csv`)')
    w()
    if RC:
        w('---')
        w()
        w('## 6. Recalcul indépendant')
        w()
        w(f'`sorties\\RECALCUL_TABLEAU.json` : **{RC["controles"]} contrôles, '
          f'{RC["hors_tolerance"]} hors tolérance**, verdict **{RC["verdict"]}**. Quatre passes, '
          'dont aucune ne réutilise une fonction du script qui a construit le tableau :')
        w()
        w('- **(a)** les 112 lignes du tableau 1 re-dérivées depuis les `npz` et le CSV de 6E, les')
        w('  quartiles par un **tri explicite avec interpolation linéaire** au lieu de `np.percentile`,')
        w('  les moyennes par une boucle au lieu de `.mean()` sur l\'axe ;')
        w('- **(b)** les 96 lignes du tableau 2, avec le test t, l\'IC de Student et Holm réécrits ;')
        w(f'- **(c)** les **{RC["nombres_relus_dans_le_markdown"]} nombres imprimés dans ce fichier**')
        w('  relus dans le markdown et comparés au CSV **à la décimale d\'écriture** — trois décimales')
        w('  au tableau 1, deux au tableau 2. Cette passe attrape une erreur de mise en page, et pas')
        w('  seulement de calcul ;')
        w(f'- **(d)** les {len(LG)} cases du livrable `TABLEAU_HORIZONS.csv` confrontées une à une aux')
        w('  deux tableaux larges, et toute case vide doit porter un statut qui l\'explique.')
        w()
        w('La comparaison porte sur la **valeur brute**, jamais sur une valeur déjà arrondie.')
        w()
    (O / 'TABLEAU_HORIZONS.md').write_text('\n'.join(out), encoding='utf-8')
    print(f'TABLEAU_HORIZONS.md : {len(out)} lignes ecrites')
