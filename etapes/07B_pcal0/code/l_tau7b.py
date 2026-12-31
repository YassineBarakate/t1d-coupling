"""tau : ou se situe chaque bras entre le reseau seul et le prior nu. python l_tau7b.py

    tau = (MARD_bras - MARD_D) / (MARD_prior_nu_Pcal - MARD_D)

tau = 0 : le bras fait comme D. tau = 1 : il fait comme le prior nu de Pcal. tau < 0 : il fait mieux
que les deux.

SOURCES, et aucun recalcul :
  * D, Pcal, Pord, Pin et le prior nu de Pcal sont RELUS dans TABLEAU_HORIZONS.csv, tableau 1,
    mesure = moyenne. Le verrou l'exige pour le prior nu ; le meme fichier sert pour les autres, afin
    que numerateur et denominateur viennent du meme endroit.
  * Pcal0 vient de l'evaluation de l'etape 7B, la seule quantite neuve.
  * Controle : les colonnes D et Pcal de l'etape 7B doivent redonner celles du tableau consolide, qui
    viennent elles-memes de l'etape 7 et de 6C. Tout ecart est imprime.

LE DENOMINATEUR EST IMPRIME, colonne par colonne, comme le mandant l'a demande le 2026-12-27. Il
n'est ni filtre ni tronque, meme la ou il est proche de zero :

  LE SIGNE DE TAU EST LISIBLE AUX SEPT HORIZONS, SA VALEUR SEULEMENT A PARTIR DE 30 MINUTES.

A 5 minutes le prior nu de Pcal n'est que de 0,0737 point (DEV) et 0,1108 point (VALIDATION)
au-dessus de D : le meme ecart divise par un denominateur quasi nul donne -3,0859 et -1,8580 pour la
MEME quantite. Le rapport le dit en toutes lettres.

Sortie : TAU_7B.csv
"""
from commun7b import *
from stat6c import verifier_identite

BRAS_TAU = ('Pcal', 'Pord', 'Pin', 'Pcal0')
FEN_TAU = [*[str(h) for h in H], '60-90-120']


def du_tableau():
    """Le tableau 1 du consolide, mesure = moyenne, en dictionnaire (partition, horizon, predicteur)."""
    t = pd.read_csv(TAB / 'TABLEAU_HORIZONS.csv', encoding='utf-8-sig')
    s = t[t.tableau.str.startswith('1') & (t.mesure == 'moyenne') & (t.statut == 'calcule')]
    return {(r.partition, str(r.horizon), r.predicteur): float(r.valeur) for r in s.itertuples()}, s


def de_7b(part):
    """MARD moyenne des douze graines, par horizon, depuis les npz de l'etape 7B."""
    garde_validation_7b(part)
    out = {}
    for b in ('D', 'Pcal', 'Pcal0'):
        f = P / part / f'mard_sujets_{b}.npz'
        if not f.exists():
            continue
        Z = np.load(f)
        mo = np.mean([Z[c] for c in Z.files], 0)
        for j, h in enumerate(H):
            out[(str(h), b)] = float(np.nanmean(mo[:, j]))
        out[('60-90-120', b)] = float(np.nanmean(mo[:, LONG]))
    return out


if __name__ == '__main__':
    verifier('PROTOCOLE_7B'); verifier_identite(); verrous_bien_places()
    prev = lire(V / 'CONTRASTES_PREVUS_7B.json')
    print('formule du verrou :', prev['tau']['formule'])
    TB, src = du_tableau()
    print(f'  TABLEAU_HORIZONS.csv : {len(src)} cases, tableau 1, mesure = moyenne')

    L = []; ctrl = []
    for part in ('DEV', 'VALIDATION'):
        try:
            n7 = de_7b(part)
        except ValidationFermee as e:
            print(f'  {part} : {e}')
            n7 = {}
        for fn in FEN_TAU:
            d = TB.get((part, fn, 'D')); pn = TB.get((part, fn, 'prior nu Pcal'))
            if d is None or pn is None:
                continue
            den = pn - d
            for b in BRAS_TAU:
                if b == 'Pcal0':
                    v = n7.get((fn, b))
                    source = 'etape 7B, donnees_privees\\%s\\mard_sujets_Pcal0.npz' % part
                else:
                    v = TB.get((part, fn, b))
                    source = 'TABLEAU_HORIZONS.csv, tableau 1, mesure = moyenne'
                if v is None:
                    L.append(dict(partition=part, horizon=fn, bras=b, MARD_bras=np.nan, MARD_D=d,
                                  MARD_prior_nu_Pcal=pn, denominateur=round(den, 9),
                                  numerateur=np.nan, tau=np.nan,
                                  statut='non calcule', source=source))
                    continue
                L.append(dict(partition=part, horizon=fn, bras=b,
                              MARD_bras=round(v, 9), MARD_D=round(d, 9),
                              MARD_prior_nu_Pcal=round(pn, 9), denominateur=round(den, 9),
                              numerateur=round(v - d, 9), tau=round((v - d) / den, 6),
                              statut='calcule', source=source))
            # --- controle : les colonnes communes doivent coincider
            for b in ('D', 'Pcal'):
                a7 = n7.get((fn, b)); at = TB.get((part, fn, b))
                if a7 is not None and at is not None:
                    ctrl.append(dict(partition=part, horizon=fn, bras=b, etape_7B=round(a7, 9),
                                     tableau=round(at, 9), ecart=round(a7 - at, 11)))

    T = pd.DataFrame(L)
    T.to_csv(O / 'TAU_7B.csv', index=False, encoding='utf-8-sig')
    CT = pd.DataFrame(ctrl)
    if len(CT):
        e = float(CT.ecart.abs().max())
        print(f'  controle D et Pcal, etape 7B contre tableau consolide : {len(CT)} cases, '
              f'ecart max {e:.3e}')
        CT.to_csv(S / 'TAU_CONTROLE_7B.csv', index=False, encoding='utf-8-sig')

    for part in sorted(T.partition.unique()):
        s = T[T.partition == part]
        print()
        print(f'--- {part}')
        print(s.pivot_table(index='horizon', columns='bras', values='tau', aggfunc='first')
              .reindex(index=FEN_TAU, columns=list(BRAS_TAU)).to_string())
        print('  denominateur (prior nu Pcal moins D), en points de MARD :')
        print('   ', {r.horizon: round(r.denominateur, 4)
                      for r in s.drop_duplicates('horizon').itertuples()})
    print()
    print(prev['tau']['phrase_exigee'])
