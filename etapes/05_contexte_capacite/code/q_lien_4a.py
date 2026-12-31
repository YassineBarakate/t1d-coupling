"""Complement 3 : quels parametres dominent la prevision a chaque horizon, et sont-ils identifiables ?

Sensibilite : relue telle quelle dans 4A\\SENSIBILITE.csv, lignes type='jacobien'. Ces lignes sont deja
des derivees par rapport au LOGARITHME du parametre (f_sensibilite.py : a_[i] *= exp(d), divise par 2d),
donc en mmol/L par variation relative unite : c est exactement la sensibilite relative demandee. Pour
chaque horizon on agrege les six scenarios de 4A par la racine de la moyenne des carres, puis on exprime
chaque parametre en part du total.

Identifiabilite : relue dans 4A aussi.
 - structurelle : poids moyen du parametre dans les deux directions singulieres les plus faibles
   (sorties\\F_SENSIBILITE.json, poids_v8_moyen et poids_v9_moyen, sur 60 sujets). Un poids eleve signifie
   que le parametre vit dans une direction que les sorties ne voient presque pas.
 - pratique : part des 30 sujets du point (g) dont l intervalle de profil est ferme (sorties\\G_IC_30.csv).
   Seuls les quatre parametres estimes y figurent ; les cinetiques, tauC compris, sont fixees et n ont
   jamais ete profilees.

Aucun fichier de 4A n est modifie : lecture seule.

python q_lien_4a.py   ->  LIEN_4A_HORIZON_5.csv et sorties\\LIEN_4A.json
"""
import os
from commun5 import *

A4 = Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_4A'))
PAR = ('kappa_I', 'kappa_M', 'Gref', 'SG', 'ke', 'p2', 'tauI', 'tauG', 'tauC')
NOMMES = ('tauC', 'SG', 'kappa_I', 'kappa_M')     # les quatre que le mandat demande
SEUIL_FAIBLE = 0.10                               # poids dans v8+v9 au-dela duquel on dit mal determine


if __name__ == '__main__':
    verifier('PROTOCOLE_5_PHASE2')
    Jd = pd.read_csv(A4 / 'SENSIBILITE.csv', encoding='utf-8-sig').query("type=='jacobien'")
    f = lire(A4 / 'sorties' / 'F_SENSIBILITE.json')
    v8, v9 = f['sujets_60']['poids_v8_moyen'], f['sujets_60']['poids_v9_moyen']
    faible = {p: float(v8[p]) + float(v9[p]) for p in PAR}
    IC = pd.read_csv(A4 / 'sorties' / 'G_IC_30.csv', encoding='utf-8-sig')
    ferme = {p: float(((g.ouvert_bas == False) & (g.ouvert_haut == False)).mean())
             for p, g in IC.groupby('parametre')}

    L = []
    for jeu, Gj in Jd.groupby('jeu'):
        for h, Gh in Gj.groupby('rang'):
            s = {p: float(np.sqrt((Gh[p].to_numpy(float) ** 2).mean())) for p in PAR}
            tot = sum(s.values())
            for p in PAR:
                L.append(dict(jeu=jeu, horizon=int(h), parametre=p,
                              sensibilite_rms=round(s[p], 6),
                              part_pct=round(100 * s[p] / tot, 2),
                              scenarios=int(len(Gh)),
                              poids_v8=round(float(v8[p]), 6), poids_v9=round(float(v9[p]), 6),
                              poids_v8_plus_v9=round(faible[p], 6),
                              bien_determine_structurel=bool(faible[p] < SEUIL_FAIBLE),
                              ic_ferme_sur_30=(round(ferme[p], 3) if p in ferme else None),
                              estime=bool(p in ferme)))
    T = pd.DataFrame(L).sort_values(['jeu', 'horizon', 'part_pct'], ascending=[True, True, False])
    T.to_csv(O / 'LIEN_4A_HORIZON_5.csv', index=False, encoding='utf-8-sig')

    for jeu in sorted(T.jeu.unique()):
        print(f'--- {jeu} : part de la sensibilite totale, en %')
        piv = T[T.jeu == jeu].pivot(index='horizon', columns='parametre', values='part_pct')
        print(piv[list(PAR)].to_string())
        bd = [p for p in PAR if faible[p] < SEUIL_FAIBLE]
        print('part des parametres bien determines (structurel) :',
              piv[bd].sum(1).round(1).to_dict())
        print()

    res = dict(
        source='4A/SENSIBILITE.csv (type=jacobien), 4A/sorties/F_SENSIBILITE.json, 4A/sorties/G_IC_30.csv',
        derivee='dGs / d log theta, en mmol/L par variation relative unite',
        agregation='racine de la moyenne des carres sur les six scenarios de 4A, par horizon',
        seuil_mal_determine=SEUIL_FAIBLE,
        identifiabilite={p: dict(poids_v8_plus_v9=round(faible[p], 6),
                                 bien_determine_structurel=bool(faible[p] < SEUIL_FAIBLE),
                                 estime_en_3C=bool(p in ferme),
                                 ic_ferme_sur_30=(round(ferme[p], 3) if p in ferme else None))
                         for p in PAR},
        parts_par_horizon={jeu: {int(h): {p: float(g[g.parametre == p].part_pct.iloc[0]) for p in PAR}
                                 for h, g in T[T.jeu == jeu].groupby('horizon')}
                           for jeu in sorted(T.jeu.unique())})
    for jeu in sorted(T.jeu.unique()):
        piv = T[T.jeu == jeu].pivot(index='horizon', columns='parametre', values='part_pct')
        bd = [p for p in PAR if faible[p] < SEUIL_FAIBLE]
        res[f'part_bien_determinee_{jeu}'] = {int(h): round(float(x), 2)
                                              for h, x in piv[bd].sum(1).items()}
        res[f'dominant_{jeu}'] = {int(h): piv.loc[h].idxmax() for h in piv.index}
    # ---- croisement avec le gain du prior par horizon (complement 2)
    fp = O / 'PROFIL_HORIZON_5.csv'
    if fp.exists():
        P = pd.read_csv(fp, encoding='utf-8-sig')
        P = P[(P.regime == 'cellule retenue') & (P.horizon != '60-90-120')].copy()
        P['h'] = P.horizon.astype(int)
        croise = {}
        for jeu in sorted(T.jeu.unique()):
            piv = T[T.jeu == jeu].pivot(index='horizon', columns='parametre', values='part_pct')
            bd = [p for p in PAR if faible[p] < SEUIL_FAIBLE]
            for part in sorted(P.partition.unique()):
                q = P[P.partition == part].sort_values('h')
                g = q.gain_relatif_pct.to_numpy(float)
                x = {'part_bien_determinee': piv.loc[q.h, bd].sum(1).to_numpy(float),
                     'part_tauC': piv.loc[q.h, 'tauC'].to_numpy(float),
                     'part_kappa_I': piv.loc[q.h, 'kappa_I'].to_numpy(float),
                     'part_SG': piv.loc[q.h, 'SG'].to_numpy(float)}
                def rho(u, v):
                    ru = pd.Series(u).rank().to_numpy(); rv = pd.Series(v).rank().to_numpy()
                    return float(np.corrcoef(ru, rv)[0, 1])
                croise[f'{jeu} | {part}'] = {k: dict(pearson=round(float(np.corrcoef(v, g)[0, 1]), 4),
                                                     spearman=round(rho(v, g), 4))
                                             for k, v in x.items()}
        res['croisement_avec_le_gain_du_prior'] = croise
        res['avertissement_croisement'] = (
            'correlation sur 7 points seulement, et surtout : le complement 2 montre que le gain apparent '
            'aux horizons courts n est PAS separable du bruit entre graines a ces horizons. La correlation '
            'porte donc sur un effet qui n est pas etabli ou il est le plus fort.')
        print('--- correlation entre la part de sensibilite et le gain du prior, 7 horizons')
        print(json.dumps(croise, indent=1, ensure_ascii=False))
    ecrire(S / 'LIEN_4A.json', res)
    print(json.dumps({k: v for k, v in res.items()
                      if k not in ('parts_par_horizon', 'croisement_avec_le_gain_du_prior')},
                     indent=1, ensure_ascii=False))
