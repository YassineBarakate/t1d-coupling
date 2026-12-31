"""TEST A du mandat 6E : balayage d'amplitude. python b_balayage6e.py [DEV|VALIDATION]

EXPLORATOIRE. Aucun seuil n'est preenregistre et rien n'est conclu ici.

Question : existe-t-il un facteur d'echelle qui rende le prior de `Pord` au moins aussi bon
predicteur que celui de `Pcal` ? Autrement dit, la correction physiologique a-t-elle apporte de
l'INFORMATION, ou seulement de l'AMPLITUDE ?

Definition, mot pour mot celle du mandat :
    pred(alpha) = y0 + alpha * (p - y0)
ou y0 = g0, la glycemie a l'origine, et p = prior @ A + g0 * rho, la sortie du prior nu aux sept
horizons — exactement la grandeur de la mesure complementaire de 6D, c'est-a-dire la prevision a
facteur de correction 1 (z du reseau = 0).
alpha = 0 est la persistance, alpha = 1 le prior nu de 6D. Grille 0 a 1,5 par pas de 0,05.

C'est une MISE A L'ECHELLE DE LA SORTIE, pas un recalibrage : aucun parametre physiologique n'est
reestime, aucun reseau n'est entraine, aucun reseau n'est meme lu.

Protection contre le sur-ajustement, obligatoire (section « Protection » du mandat) :
  * alpha* est choisi sur DEV, par horizon et par bras ;
  * il est evalue a cette valeur FIXEE sur VALIDATION, sans etre rechoisi.
Le script ecrit les deux ; `f_alpha_etoile6e.py` les rapproche.

DEUX CONVENTIONS DE MARD sont ecrites a chaque ligne, parce que les deux servent :
  * MARD_par_sujet : moyenne sur les sujets des MARD par sujet. C'est la convention de 3B, 3C, 5,
    6C — celle de tout le projet — et c'est elle qui choisit alpha*.
  * MARD_groupee   : moyenne sur les origines. C'est la convention de la mesure complementaire de
    6D (`e_amplitude6d.py`), donc la seule qui permette de verifier qu'a alpha = 1 on retrouve
    AMPLITUDE_PRIOR_6D.csv au chiffre pres. Le script fait cette verification.

Sorties : BALAYAGE_AMPLITUDE_6E.csv, sorties\\BALAYAGE_AMPLITUDE_6E_<partition>.json
"""
from commun6e import *
from modeles6c import physique            # la MEME fonction que 6C et 6D, importee telle quelle
import v5_final as v5, v3_core as core, sys


def table(part):
    V = variables(part)
    pat = V['pat'].astype(int); ns = int(len(patients(part)))
    y = V['y'].astype(float); g0 = V['g0'].astype(float)
    A, rho = v5.sensor_matrix(core.K.tauC)
    L = []; pnu = {}
    for src in ('Pcal', 'Pord'):
        th = np.load(theta(src, part))[pat]
        p = prior_nu(V['z'], V['u'], V['gp0'], g0, th, A, rho, physique)
        pnu[src] = p
        print(f'  {src} : prior nu calcule sur {len(p)} origines', flush=True)
        for al in ALPHAS:
            pred = g0[:, None] + al * (p - g0[:, None])
            ps, gr = mard_moyenne(pred, y, pat, ns)
            npos = int((pred <= 0).sum())
            for j, h in enumerate(H):
                L.append(dict(partition=part, bras=src, horizon=int(h), alpha=float(al),
                              origines=len(p), sujets=ns,
                              MARD_par_sujet=round(float(ps[j]), 4),
                              MARD_groupee=round(float(gr[j]), 4),
                              predictions_non_positives=int((pred[:, j] <= 0).sum())))
            L.append(dict(partition=part, bras=src, horizon=-1, alpha=float(al),
                          origines=len(p), sujets=ns,
                          MARD_par_sujet=round(float(ps[LONG].mean()), 4),
                          MARD_groupee=round(float(gr[LONG].mean()), 4),
                          predictions_non_positives=npos))
    return pd.DataFrame(L), pnu


def verifier_contre_6d(T, part):
    """A alpha = 1 la MARD groupee doit redonner MARD_prior_nu de 6D ; a alpha = 0, MARD_persistance."""
    R = pd.read_csv(O6D / 'AMPLITUDE_PRIOR_6D.csv', encoding='utf-8-sig')
    R = R[R.partition == part].set_index(['bras', 'horizon'])
    ec = []
    for src in ('Pcal', 'Pord'):
        for h in H:
            r = R.loc[(src, int(h))]
            for al, col in ((1.0, 'MARD_prior_nu'), (0.0, 'MARD_persistance')):
                lu = T[(T.bras == src) & (T.horizon == int(h)) & (np.isclose(T.alpha, al))]
                v = float(lu.MARD_groupee.iloc[0])
                ec.append(dict(bras=src, horizon=int(h), alpha=al, colonne_6D=col,
                               ici=v, six_d=float(r[col]), ecart=round(abs(v - float(r[col])), 6)))
    E = pd.DataFrame(ec)
    pire = float(E.ecart.max())
    # tolerance = la decimale d'ecriture de 6D (4 decimales), comme exige par les regles d'integrite
    return E, pire, pire <= 5e-5 + 1e-12


if __name__ == '__main__':
    part = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    T, pnu = table(part)
    E, pire, ok = verifier_contre_6d(T, part)
    print()
    print(f'  continuite avec 6D (alpha=0 et alpha=1, MARD groupee) : ecart max {pire:.2e} '
          f'-> {"ACCORD" if ok else "DIVERGENCE"}')

    f = O6 / 'BALAYAGE_AMPLITUDE_6E.csv'
    if f.exists():
        anc = pd.read_csv(f, encoding='utf-8-sig')
        T = pd.concat([anc[anc.partition != part], T], ignore_index=True)
    T.to_csv(f, index=False, encoding='utf-8-sig')

    q = T[T.partition == part]
    opt = {}
    for src in ('Pcal', 'Pord'):
        for h in [int(x) for x in H] + [-1]:
            r = q[(q.bras == src) & (q.horizon == h)]
            i = r.MARD_par_sujet.idxmin()
            opt[f'{src}|{h}'] = dict(alpha=float(r.loc[i, 'alpha']),
                                     MARD_par_sujet=float(r.loc[i, 'MARD_par_sujet']),
                                     MARD_groupee=float(r.loc[i, 'MARD_groupee']),
                                     MARD_a_1=float(r[np.isclose(r.alpha, 1.)].MARD_par_sujet.iloc[0]),
                                     MARD_a_0=float(r[np.isclose(r.alpha, 0.)].MARD_par_sujet.iloc[0]))
    ecrire(S6 / f'BALAYAGE_AMPLITUDE_6E_{part}.json', dict(
        quand=maintenant(), partition=part, statut='EXPLORATOIRE, rien n est preenregistre',
        definition='pred(alpha) = g0 + alpha * (prior @ A + g0 * rho - g0), aux 7 horizons ; '
                   'horizon -1 = moyenne de la fenetre 60-90-120',
        grille=[float(a) for a in ALPHAS], critere='MARD par sujet (convention 3B/3C/5/6C)',
        continuite_6D=dict(ecart_max=pire, verdict='ACCORD' if ok else 'DIVERGENCE',
                           detail=E.to_dict('records')),
        optimum_sur_cette_partition=opt))

    print()
    print(f'--- {part} : alpha* sur cette partition, et MARD par sujet')
    print(f'{"horizon":>8s} {"a*_Pcal":>8s} {"MARD*":>8s} {"MARD(1)":>8s} | '
          f'{"a*_Pord":>8s} {"MARD*":>8s} {"MARD(1)":>8s} | {"persist":>8s}')
    for h in [int(x) for x in H] + [-1]:
        a = opt[f'Pcal|{h}']; b = opt[f'Pord|{h}']
        nom = '60-90-120' if h == -1 else str(h)
        print(f'{nom:>8s} {a["alpha"]:8.2f} {a["MARD_par_sujet"]:8.3f} {a["MARD_a_1"]:8.3f} | '
              f'{b["alpha"]:8.2f} {b["MARD_par_sujet"]:8.3f} {b["MARD_a_1"]:8.3f} | '
              f'{a["MARD_a_0"]:8.3f}')
