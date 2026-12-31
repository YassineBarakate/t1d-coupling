"""Tableau consolide des erreurs par horizon, pour l'article. python a_tableau.py

RELECTURE SEULE. Aucun entrainement, aucun reseau charge, aucune ouverture nouvelle de VALIDATION :
chaque chiffre vient d'un fichier deja ecrit et verrouille par l'etape qui l'a produit. Les quatre
jeux scelles (test.parquet, PEDAP, OhioT1DM, T1D-UOM) ne sont touches par aucun chemin de ce module.

PROVENANCE DE CHAQUE CASE

  persistance, D, Pcal, Pin   donnees_privees\\{part}\\mard_sujets_*.npz de l'ETAPE 7
  Pord                        donnees_privees\\{part}\\mard_sujets_Pord.npz de 6C
  prior nu Pcal, prior nu Pord  BALAYAGE_AMPLITUDE_6E.csv, lignes alpha == 1.0, colonne MARD_par_sujet

Les npz portent le MARD PAR SUJET, par graine : (sujets, 7). La fenetre 60-90-120 est la moyenne des
colonnes 4, 5 et 6, prise par sujet puis moyennee sur les sujets — convention de 3B/3C/5/6C.

Dans BALAYAGE_AMPLITUDE_6E.csv, `horizon == -1` designe cette meme fenetre : 6E l'ecrit ainsi, et
(18.7961 + 22.5307 + 24.6251) / 3 = 21.9840, la valeur de la ligne -1 pour Pcal sur DEV.

CE QUE LE PRIOR NU N'A PAS. 6E n'a conserve que les agregats (moyenne sur les sujets, et MARD groupee),
jamais le MARD par sujet. La mediane et les quartiles entre sujets du prior nu ne sont donc PAS
recalculables depuis les fichiers : elles sont laissees vides et declarees. Et le prior nu n'a pas de
graine — il est deterministe — donc son ecart-type entre graines est sans objet, et non manquant.

Sorties : TABLEAU_HORIZONS.csv, sorties\\CONCORDANCE.json
"""
import os
import json
import numpy as np
import pandas as pd
from pathlib import Path

B = Path(os.environ['T1D_SORTIES'])
E5, E6C, E6D, E6E, E7 = (B / f'T1D_V6_ETAPE_{x}' for x in ('5', '6C', '6D', '6E', '7'))
O = B / 'T1D_V6_TABLEAU_HORIZONS'
S = O / 'sorties'
for d in (O, S, O / 'code'):
    d.mkdir(parents=True, exist_ok=True)

H = [5, 10, 15, 30, 60, 90, 120]
LONG = slice(4, 7)
ORD = ['5', '10', '15', '30', '60', '90', '120', '60-90-120']
GRAINES = (101, 149, 263, 397, 541, 647, 659, 673, 727, 787, 829, 983)
NT, W = 288, 64

# bras a graines : ou vit leur MARD par sujet, et sous quel nom de source
SEME = {'D':    (E7, 'etape 7', r'T1D_V6_ETAPE_7\donnees_privees\{part}\mard_sujets_D.npz'),
        'Pcal': (E7, 'etape 7', r'T1D_V6_ETAPE_7\donnees_privees\{part}\mard_sujets_Pcal.npz'),
        'Pin':  (E7, 'etape 7', r'T1D_V6_ETAPE_7\donnees_privees\{part}\mard_sujets_Pin.npz'),
        'Pord': (E6C, '6C',     r'T1D_V6_ETAPE_6C\donnees_privees\{part}\mard_sujets_Pord.npz')}

LIB = {'persistance': 'persistance',
       'D': 'D (reseau seul, sans physique)',
       'Pcal': 'Pcal (couplage contraint, physique de 3C, lambda = 0,003)',
       'Pord': 'Pord (couplage contraint, physique de 6B, ordre respecte)',
       'Pin': 'Pin (couplage informatif, lambda = 0)',
       'prior nu Pcal': 'prior nu Pcal (physique de 3C seule, facteur 1)',
       'prior nu Pord': 'prior nu Pord (physique de 6B seule, facteur 1)'}
ORDRE = ['persistance', 'D', 'Pcal', 'Pord', 'Pin', 'prior nu Pcal', 'prior nu Pord']


def par_sujet(bras, part):
    """(graines, sujets, 7) : le MARD par sujet de chaque graine, dans l'ordre de GRAINES."""
    racine, _, gabarit = SEME[bras]
    f = B / gabarit.format(part=part)
    Z = np.load(f)
    cles = [f'{bras}|{NT}|{W}|{s}' for s in GRAINES]
    manquantes = [c for c in cles if c not in Z.files]
    assert not manquantes, f'{f} : cles manquantes {manquantes}'
    return np.stack([Z[c] for c in cles]), f


def persistance(part):
    f = E7 / 'donnees_privees' / part / 'mard_sujets_persistance.npz'
    Z = np.load(f)
    return Z[Z.files[0]], f


def fenetres(m):
    """m : (sujets, 7) -> dict horizon -> (sujets,)"""
    d = {str(h): m[:, j] for j, h in enumerate(H)}
    d['60-90-120'] = m[:, LONG].mean(1)
    return d


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); n = len(p)
    c = np.empty(n); courant = 0.
    for r, i in enumerate(o):
        courant = max(courant, (n - r) * p[i])
        c[i] = min(1., courant)
    return c


def test_t(ga):
    from scipy import stats
    n = len(ga); m = float(np.mean(ga)); sd = float(np.std(ga, ddof=1))
    se = sd / np.sqrt(n); tc = float(stats.t.ppf(.975, n - 1))
    t = m / se if se > 0 else np.inf * np.sign(m)
    return dict(moyenne=m, ecart_type=sd, IC_bas=m - tc * se, IC_haut=m + tc * se,
                t=float(t), p=float(2 * stats.t.sf(abs(t), n - 1)) if se > 0 else 0.,
                positifs=int((np.asarray(ga) > 0).sum()), negatifs=int((np.asarray(ga) < 0).sum()))


if __name__ == '__main__':
    # ---- le prior nu, depuis 6E
    f6e = E6E / 'BALAYAGE_AMPLITUDE_6E.csv'
    T6E = pd.read_csv(f6e, encoding='utf-8-sig')
    NU = T6E[np.isclose(T6E.alpha, 1.0)].copy()
    NU['fen'] = NU.horizon.astype(int).map(lambda h: '60-90-120' if h == -1 else str(h))

    def nu(bras, part, fen, col='MARD_par_sujet'):
        r = NU[(NU.partition == part) & (NU.bras == bras) & (NU.fen == fen)]
        assert len(r) == 1, f'prior nu {bras} {part} {fen} : {len(r)} lignes'
        return float(r[col].iloc[0]), int(r.sujets.iloc[0]), int(r.origines.iloc[0])

    L = []; conc = {}; sujets = {}
    for part in ('DEV', 'VALIDATION'):
        # --- bras a graines
        dist = {}
        for bras in ('D', 'Pcal', 'Pin', 'Pord'):
            M, f = par_sujet(bras, part)
            sujets[part] = M.shape[1]
            moy_graines = M.mean(0)                     # (sujets, 7), moyenne des 12 graines
            dist[bras] = fenetres(moy_graines)
            par_g = {fen: np.array([fenetres(M[i])[fen].mean() for i in range(len(GRAINES))])
                     for fen in ORD}
            for fen in ORD:
                v = dist[bras][fen]
                L.append(dict(partition=part, horizon=fen, predicteur=bras, libelle=LIB[bras],
                              sujets=M.shape[1], graines=len(GRAINES),
                              moyenne=float(v.mean()),
                              et_graines=float(par_g[fen].std(ddof=1)),
                              mediane=float(np.median(v)),
                              q1=float(np.percentile(v, 25)), q3=float(np.percentile(v, 75)),
                              min=float(v.min()), max=float(v.max()),
                              source=str(f.relative_to(B))))
            dist[bras + '|par_graine'] = par_g
        # --- persistance
        p, f = persistance(part)
        dist['persistance'] = fenetres(p)
        for fen in ORD:
            v = dist['persistance'][fen]
            L.append(dict(partition=part, horizon=fen, predicteur='persistance',
                          libelle=LIB['persistance'], sujets=len(v), graines=0,
                          moyenne=float(v.mean()), et_graines=np.nan,
                          mediane=float(np.median(v)),
                          q1=float(np.percentile(v, 25)), q3=float(np.percentile(v, 75)),
                          min=float(v.min()), max=float(v.max()),
                          source=str(f.relative_to(B))))
        # --- prior nu : moyenne seule
        for bras in ('Pcal', 'Pord'):
            for fen in ORD:
                m, k, _ = nu(bras, part, fen)
                L.append(dict(partition=part, horizon=fen, predicteur=f'prior nu {bras}',
                              libelle=LIB[f'prior nu {bras}'], sujets=k, graines=0,
                              moyenne=m, et_graines=np.nan,
                              mediane=np.nan, q1=np.nan, q3=np.nan, min=np.nan, max=np.nan,
                              source=str(f6e.relative_to(B)) + ', alpha = 1.0, MARD_par_sujet'))

        # ================================================== second tableau : gains contre D
        D = dist['D']
        for bras in ('persistance', 'Pcal', 'Pord', 'Pin', 'prior nu Pcal', 'prior nu Pord'):
            ps = []
            bloc = []
            for fen in ORD:
                if bras.startswith('prior nu'):
                    a = nu(bras.split()[-1], part, fen)[0]
                else:
                    a = float(dist[bras][fen].mean())
                g = 100 * (1 - a / float(D[fen].mean()))
                r = dict(partition=part, horizon=fen, contraste=f'{bras} contre D',
                         MARD_a=a, MARD_D=float(D[fen].mean()), gain_relatif_pct=g)
                if bras in ('Pcal', 'Pord', 'Pin'):
                    ga = 100 * (1 - dist[bras + '|par_graine'][fen]
                                / dist['D|par_graine'][fen])
                    tt = test_t(ga)
                    r.update(t_gain_moyen_pct=tt['moyenne'], t_ecart_type=tt['ecart_type'],
                             t_IC_bas=tt['IC_bas'], t_IC_haut=tt['IC_haut'],
                             t_p_brut=tt['p'], t_graines_positives=tt['positifs'],
                             t_graines_negatives=tt['negatifs'])
                    if fen != '60-90-120':
                        ps.append((len(bloc), tt['p']))
                else:
                    r.update(t_gain_moyen_pct=np.nan, t_ecart_type=np.nan, t_IC_bas=np.nan,
                             t_IC_haut=np.nan, t_p_brut=np.nan,
                             t_graines_positives=0, t_graines_negatives=0)
                bloc.append(r)
            if ps:
                for (i, _), c in zip(ps, holm([p for _, p in ps])):
                    bloc[i]['t_p_holm'] = float(c)
            for r in bloc:
                r.setdefault('t_p_holm', np.nan)
            conc.setdefault('gains', []).extend(bloc)

    T = pd.DataFrame(L)
    T['predicteur'] = pd.Categorical(T.predicteur, ORDRE, ordered=True)
    T['horizon'] = pd.Categorical(T.horizon, ORD, ordered=True)
    T = T.sort_values(['partition', 'horizon', 'predicteur'])
    G = pd.DataFrame(conc.pop('gains'))
    G['horizon'] = pd.Categorical(G.horizon, ORD, ordered=True)
    G = G.sort_values(['partition', 'contraste', 'horizon'])

    # Les deux tableaux en LARGE, pour le rendu et le recalcul...
    T.to_csv(S / 'TABLEAU_MARD.csv', index=False, encoding='utf-8-sig')
    G.to_csv(S / 'TABLEAU_GAINS.csv', index=False, encoding='utf-8-sig')

    # ...et le livrable unique du mandat, en forme LONGUE : une ligne par case, avec sa source. C est
    # la forme qui permet de remonter n importe quelle case du rapport a son fichier d origine.
    SRC_G = {'persistance': 'T1D_V6_ETAPE_7\\donnees_privees\\{part}\\mard_sujets_persistance.npz',
             'Pcal': 'T1D_V6_ETAPE_7\\donnees_privees\\{part}\\mard_sujets_{b}.npz',
             'Pin': 'T1D_V6_ETAPE_7\\donnees_privees\\{part}\\mard_sujets_{b}.npz',
             'Pord': 'T1D_V6_ETAPE_6C\\donnees_privees\\{part}\\mard_sujets_{b}.npz',
             'prior nu Pcal': 'T1D_V6_ETAPE_6E\\BALAYAGE_AMPLITUDE_6E.csv, alpha = 1.0, MARD_par_sujet',
             'prior nu Pord': 'T1D_V6_ETAPE_6E\\BALAYAGE_AMPLITUDE_6E.csv, alpha = 1.0, MARD_par_sujet'}
    STATUT = {'et_graines': lambda b: 'sans objet' if b == 'persistance' or b.startswith('prior nu')
              else 'calcule',
              'mediane': lambda b: 'non calcule' if b.startswith('prior nu') else 'calcule',
              'q1': lambda b: 'non calcule' if b.startswith('prior nu') else 'calcule',
              'q3': lambda b: 'non calcule' if b.startswith('prior nu') else 'calcule',
              'min': lambda b: 'non calcule' if b.startswith('prior nu') else 'calcule',
              'max': lambda b: 'non calcule' if b.startswith('prior nu') else 'calcule'}
    lignes = []
    for _, r in T.iterrows():
        for mes in ('moyenne', 'et_graines', 'mediane', 'q1', 'q3', 'min', 'max'):
            st = STATUT.get(mes, lambda b: 'calcule')(r.predicteur)
            lignes.append(dict(tableau='1 MARD par sujet (%)', partition=r.partition,
                               horizon=r.horizon, predicteur=r.predicteur, libelle=r.libelle,
                               mesure=mes, valeur=r[mes], statut=st,
                               sujets=r.sujets, graines=r.graines, source=r.source,
                               raison=('6E n a conserve que les agregats du balayage, jamais le MARD '
                                       'par sujet du prior nu' if st == 'non calcule' else
                                       ('predicteur deterministe, sans graine'
                                        if st == 'sans objet' else ''))))
    for _, r in G.iterrows():
        b = str(r.contraste).split(' contre ')[0]
        seme = b in ('Pcal', 'Pord', 'Pin')
        for mes in ('MARD_a', 'MARD_D', 'gain_relatif_pct', 't_gain_moyen_pct', 't_ecart_type',
                    't_IC_bas', 't_IC_haut', 't_p_brut', 't_p_holm', 't_graines_positives',
                    't_graines_negatives'):
            st = 'calcule' if (seme or not mes.startswith('t_')) else 'sans objet'
            if st == 'calcule' and mes == 't_p_holm' and r.horizon == '60-90-120':
                st = 'hors correction de Holm'       # Holm porte sur les SEPT horizons seulement
            lignes.append(dict(tableau='2 gains contre D (%)', partition=r.partition,
                               horizon=r.horizon, predicteur=b, libelle=LIB[b],
                               mesure=mes, valeur=r[mes], statut=st,
                               sujets=sujets[r.partition], graines=12 if seme else 0,
                               source=SRC_G[b].format(part=r.partition, b=b)
                               + ' ; et D au meme format',
                               raison=('predicteur sans graine, donc pas de gains apparies a tester'
                                       if st == 'sans objet' else
                                       ('la correction de Holm porte sur les sept horizons ; la '
                                        'fenetre 60-90-120 en est exclue, comme en 6C et a l etape 7'
                                        if st == 'hors correction de Holm' else ''))))
    LG = pd.DataFrame(lignes)
    LG['horizon'] = pd.Categorical(LG.horizon, ORD, ordered=True)
    LG = LG.sort_values(['tableau', 'partition', 'horizon', 'predicteur', 'mesure'])
    LG.to_csv(O / 'TABLEAU_HORIZONS.csv', index=False, encoding='utf-8-sig')

    # ================================================== concordance entre fichiers
    c = {}
    # 1. D et Pcal : etape 5, 6C et etape 7 donnent-ils le meme MARD par sujet ?
    for bras in ('D', 'Pcal'):
        for part in ('DEV', 'VALIDATION'):
            ref, _ = par_sujet(bras, part)
            for nom, rac in (('6C', E6C), ('etape 5', E5)):
                f = rac / 'donnees_privees' / part / f'mard_sujets_{bras}.npz'
                if not f.exists():
                    c[f'{bras}|{part}|{nom}'] = 'fichier absent'
                    continue
                Z = np.load(f)
                cles = [f'{bras}|{NT}|{W}|{s}' for s in GRAINES]
                presentes = [x for x in cles if x in Z.files]
                if not presentes:
                    c[f'{bras}|{part}|{nom}'] = (f'aucune graine du regime {NT}/{W} '
                                                 f'(ce fichier porte {sorted(Z.files)[:3]}...)')
                    continue
                e = max(float(np.abs(Z[x] - ref[GRAINES.index(int(x.split("|")[3]))]).max())
                        for x in presentes)
                c[f'{bras}|{part}|{nom}'] = dict(graines_comparees=len(presentes), ecart_max=e,
                                                 accord=bool(e == 0.0))
    # 2. prior nu : 6D et 6E donnent-ils la meme chose ?
    T6D = pd.read_csv(E6D / 'AMPLITUDE_PRIOR_6D.csv', encoding='utf-8-sig')
    pn = []
    for part in ('DEV', 'VALIDATION'):
        for bras in ('Pcal', 'Pord'):
            for h in H:
                r6d = T6D[(T6D.partition == part) & (T6D.bras == bras) & (T6D.horizon == h)]
                if not len(r6d):
                    continue
                v6d = float(r6d.MARD_prior_nu.iloc[0])
                vg = nu(bras, part, str(h), 'MARD_groupee')[0]
                vs = nu(bras, part, str(h), 'MARD_par_sujet')[0]
                pn.append(dict(partition=part, bras=bras, horizon=h,
                               MARD_prior_nu_6D=v6d, MARD_groupee_6E=vg, MARD_par_sujet_6E=vs,
                               ecart_6D_contre_groupee_6E=abs(v6d - vg),
                               ecart_6D_contre_par_sujet_6E=abs(v6d - vs)))
    P = pd.DataFrame(pn)
    c['prior_nu_6D_contre_6E'] = dict(
        lignes=len(P),
        ecart_max_6D_contre_MARD_groupee=float(P.ecart_6D_contre_groupee_6E.max()),
        ecart_max_6D_contre_MARD_par_sujet=float(P.ecart_6D_contre_par_sujet_6E.max()),
        explication='AMPLITUDE_PRIOR_6D.MARD_prior_nu est la MARD GROUPEE (toutes origines dans une '
                    'seule moyenne), pas la MARD par sujet. Elle coincide avec MARD_groupee de 6E et '
                    'pas avec MARD_par_sujet. Le tableau emploie MARD_par_sujet, convention de '
                    '3B/3C/5/6C ; les deux valeurs sont rapportees ici.',
        horizons_absents_de_6D=['60-90-120'])
    P.to_csv(S / 'CONCORDANCE_PRIOR_NU.csv', index=False, encoding='utf-8-sig')

    # 3. les gains recalcules ici contre ceux deja publies
    pub = []
    for nom, f, part_col in (('CONTRASTES_7.csv', E7 / 'CONTRASTES_7.csv', 'partition'),
                             ('CONTRASTES_6C.csv', E6C / 'CONTRASTES_6C.csv', 'partition')):
        C = pd.read_csv(f, encoding='utf-8-sig')
        for _, r in C.iterrows():
            if ' contre ' not in str(r.contraste) or not str(r.contraste).endswith(' contre D'):
                continue
            bras = str(r.contraste).split(' contre ')[0]
            g = G[(G.partition == r[part_col]) & (G.contraste == f'{bras} contre D')
                  & (G.horizon == str(r.horizon))]
            if not len(g):
                continue
            pub.append(dict(fichier=nom, partition=r[part_col], contraste=r.contraste,
                            horizon=str(r.horizon),
                            publie=float(r.gain_relatif_pct), ici=float(g.gain_relatif_pct.iloc[0]),
                            ecart=abs(float(r.gain_relatif_pct) - float(g.gain_relatif_pct.iloc[0])),
                            publie_t=float(r.t_gain_moyen_pct) if pd.notna(r.t_gain_moyen_pct) else np.nan,
                            ici_t=float(g.t_gain_moyen_pct.iloc[0]),
                            ecart_t=abs(float(r.t_gain_moyen_pct) - float(g.t_gain_moyen_pct.iloc[0]))
                            if pd.notna(r.t_gain_moyen_pct) else np.nan))
    PB = pd.DataFrame(pub)
    PB.to_csv(S / 'CONCORDANCE_GAINS_PUBLIES.csv', index=False, encoding='utf-8-sig')
    c['gains_contre_les_fichiers_publies'] = dict(
        lignes=len(PB), ecart_max_bootstrap=float(PB.ecart.max()),
        ecart_max_test_t=float(np.nanmax(PB.ecart_t)),
        note='le gain bootstrap publie et celui recalcule ici emploient la meme definition ; '
             'l ecart attendu est celui de l arrondi a 5 decimales des fichiers publies')
    json.dump(dict(quand=pd.Timestamp.now().isoformat(timespec='seconds'), sujets=sujets,
                   concordance=c), open(S / 'CONCORDANCE.json', 'w', encoding='utf-8'),
              indent=1, ensure_ascii=False)

    print(f'TABLEAU_HORIZONS.csv (forme longue, livrable) : {len(LG)} lignes | '
          f'sorties\\TABLEAU_MARD.csv : {len(T)} | sorties\\TABLEAU_GAINS.csv : {len(G)}')
    print(f'  dont {int((LG.statut == "non calcule").sum())} cases non calculees, '
          f'{int((LG.statut == "sans objet").sum())} sans objet, '
          f'{int((LG.statut == "hors correction de Holm").sum())} hors correction de Holm')
    print(f'sujets : {sujets}')
    for k, v in c.items():
        print(f'  {k} : {v if not isinstance(v, dict) else {x: y for x, y in v.items() if x != "explication" and x != "note"}}')
