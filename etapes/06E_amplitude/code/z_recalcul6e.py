"""Recalcul INDEPENDANT des chiffres de l'etape 6E, sujet par sujet. python z_recalcul6e.py

Regle d'integrite du mandat : « Recalcul independant, sujet par sujet, tolerance fixee a la decimale
d'ecriture — c'est la troisieme fois que ce piege se presente. » En 6B, 6C et 6D une fausse divergence
est venue d'une tolerance plus fine que l'arrondi des colonnes. `DEC` donne la decimale d'ecriture de
chaque colonne et `tol` en deduit la tolerance.

Cinq controles :
  (a) ORDRE DES ETATS DE CASCADE — le controle qui porte tout le test B. La contribution insulinique
      est mesuree en annulant z[:, 0:4] ; si l'ordre suppose etait faux, ce seraient les mauvais
      compartiments. On le verifie contre DOP853 sur le systeme complet a 8 etats : on place une
      action insulinique connue dans x8[1] = X, on integre `official_rhs`, et on compare a la
      trajectoire du prior calculee avec cette meme valeur en z[3]. Un placement en z[0] doit, lui,
      donner une trajectoire franchement differente.
  (b) MARD DU BALAYAGE — recomputee par une boucle explicite sur les sujets, sans bincount et sans
      passer par `mard_moyenne`, a quatre valeurs de alpha, pour les deux bras et les 7 horizons.
  (c) ALPHA ETOILE — verification que alpha* est bien l'argmin de la colonne, et que les valeurs
      croisees DEV/VALIDATION d'ALPHA_ETOILE_6E.csv sont bien celles de BALAYAGE_AMPLITUDE_6E.csv.
  (d) PREMISSE — part de la contribution insulinique et part de changement de signe, recalculees par
      un chemin independant : l'etat est construit a la main et `v5.quadrature_components`,
      `v5.coefficients` et `v5.prior_and_sensor` sont appelees separement, au lieu de `physique`.
  (e) STRATES — MARD par cellule recomputee par pandas.groupby pour un bras et une graine, et bornes
      des terciles revrifiees par np.quantile direct.

Sortie : sorties\\RECALCUL_6E.json
"""
from commun6e import *
from modeles6c import physique, Jeu, creer, prevoir, DEV as CARTE
import v5_final as v5, v3_core as core, torch, sys
from scipy.integrate import solve_ivp

DEC = {'MARD_par_sujet': 4, 'MARD_groupee': 4, 'MARD_D': 4, 'MARD_Pcal': 4, 'MARD_Pord': 4,
       'gain_Pord_pct': 3, 'gain_Pcal_pct': 3, 'degat_Pord_points': 4, 'degat_Pcal_points': 4,
       'part_sans_I_pct': 2, 'signe_change_sans_I_pct': 3, 'rapport_amplitude_Pord': 4,
       'mauvais_sens_Pord_pct': 3, 'mouvement_complet_median': 4, 'contribution_sans_I_median': 4,
       'alpha': 2}
ALPHA_TEST = (0.0, 0.25, 0.85, 1.0)
N_CELL = 4000           # origines par cellule pour le controle (e), tirees avec une graine fixe


def tol(q):
    return max(5 * 10. ** -(DEC[q] + 1), 1e-9)


# ------------------------------------------------------------------ (a) ordre des etats de cascade
# Le claim a verifier : z = (S1, S2, I, X, Q1, Q2). L'alternative, celle qu'on obtient en lisant
# naivement l'ordre d'etat des mandats sur z, serait z = (X, I, S1, S2, Q1, Q2). Le controle doit
# donc FALSIFIER l'alternative, pas seulement confirmer le claim : pour chaque emplacement teste, on
# compare le prior a DEUX integrations DOP853, celle du claim et celle de l'alternative.
#
# Le claim exact, etabli par ce controle et non suppose : le vecteur de cascade n'est pas l'etat
# officiel, il en est une version MISE A L'ECHELLE. En notant (ki, km) les gains et Ag = 0,85 :
#     z = (S1, S2, I, X/ki, Q1/Ag, Q2/Ag)
# parce que `official_rhs` porte le gain dans l'etat (dX/dt = -p2*X + p2*ki*I, et Gp decroit en
# (SG + X)) tandis que `cascade_matrix` le laisse dehors (d(z3)/dt = p2*z2 - p2*z3) et que
# `coefficients` le remet au moment de former le taux (ki*left). Meme chose pour le repas : Ag entre
# dans la condition initiale de Q1 chez `reference_solution` et dans VG = Ag/km chez `official_rhs`.
# La conversion est donc portee par ECHELLE ci-dessous, et le controle la verifie.
OFFICIEL = {'Gp': 0, 'X': 1, 'I': 2, 'S1': 3, 'S2': 4, 'Q1': 5, 'Q2': 6, 'Gs': 7}
CLAIM = ('S1', 'S2', 'I', 'X', 'Q1', 'Q2')
ALTERNATIVE = ('X', 'I', 'S1', 'S2', 'Q1', 'Q2')
AG = .85


def echelle(slot, th):
    """Valeur officielle correspondant a une unite placee en z[slot]."""
    ki, km, ref, sg = th
    return {0: 1., 1: 1., 2: 1., 3: ki, 4: AG, 5: AG}[slot]


def echelle_alt(slot, th):
    """La meme, sous l'alternative z = (X, I, S1, S2, Q1, Q2)."""
    ki, km, ref, sg = th
    return {0: ki, 1: 1., 2: 1., 3: 1., 4: AG, 5: AG}[slot]


def gp_dop853(etat, val, gp0, th, tmax=120.):
    """Gp(t) par DOP853 sur official_rhs, etat initial a 8 composantes, basal nul."""
    ki, km, ref, sg = th
    kin = core.Kinetics(SG=float(sg))                    # les autres cinetiques sont les defauts
    x0 = np.zeros(8); x0[OFFICIEL['Gp']] = gp0; x0[OFFICIEL['Gs']] = gp0
    x0[OFFICIEL[etat]] = val
    s = solve_ivp(lambda t, x: core.official_rhs(t, x, 0., kin, ki, km, ref), (0., tmax), x0,
                  method='DOP853', rtol=1e-11, atol=1e-12, t_eval=np.arange(0., tmax + 1e-9, 5.))
    return s.y[0]


def controle_ordre(gp0=9.0, th=(0.05, 0.05, 8.0, 0.02)):
    # une valeur par emplacement, choisie pour que l'effet sur Gp soit grand devant l'erreur de
    # quadrature (de l'ordre de 1e-4 mmol/L, cf. etape 4A)
    VAL = {0: 2.0, 1: 2.0, 2: 2.0, 3: 4.0, 4: 300.0, 5: 300.0}
    cas = []
    for slot in range(6):
        val = VAL[slot]
        z = np.zeros((1, 6)); z[0, slot] = val
        _, pr = physique(z, np.zeros(1), np.array([gp0]), np.array([th]))
        rc = gp_dop853(CLAIM[slot], val * echelle(slot, th), gp0, th)
        ra = gp_dop853(ALTERNATIVE[slot], val * echelle_alt(slot, th), gp0, th)
        ec = float(np.max(np.abs(pr[0, :len(rc)] - rc)))
        ea = float(np.max(np.abs(pr[0, :len(ra)] - ra)))
        meme = CLAIM[slot] == ALTERNATIVE[slot]
        amp = float(np.max(np.abs(rc - gp0)))
        # L'ecart residuel du claim est l'erreur de quadrature GL5, que l'etape 4A a mesuree a
        # 1,24e-4 mmol/L sur trajectoire ordinaire et qui croit avec l'excursion : un seuil ABSOLU
        # rejetterait a tort les emplacements a gros effet. Le critere retenu est donc un RAPPORT —
        # l'erreur du claim au moins cent fois plus petite que celle de l'alternative — qui ne
        # demande aucun seuil arbitraire. Pour les emplacements ou claim et alternative coincident
        # (Q1, Q2), il n'y a rien a departager : on verifie seulement que l'ecart reste au niveau de
        # la quadrature, soit moins de 1 % de l'excursion.
        rap = ea / max(ec, 1e-12)
        cas.append(dict(slot=slot, claim=CLAIM[slot], facteur_officiel=float(echelle(slot, th)),
                        alternative=ALTERNATIVE[slot], indiscernable=meme,
                        amplitude_de_l_effet=amp, ecart_relatif_claim=ec / max(amp, 1e-12),
                        ecart_max_claim=ec, ecart_max_alternative=ea, rapport_alt_sur_claim=rap,
                        claim_retenu=bool(ec / max(amp, 1e-12) < 1e-2
                                          and (meme or rap > 100.))))
    return cas


# --------------------------------------------------------------------------- (b) MARD du balayage
def controle_balayage(part):
    T = pd.read_csv(O6 / 'BALAYAGE_AMPLITUDE_6E.csv', encoding='utf-8-sig')
    T = T[T.partition == part]
    V = variables(part); pat = V['pat'].astype(int); ns = int(len(patients(part)))
    y = V['y'].astype(float); g0 = V['g0'].astype(float)
    A, rho = v5.sensor_matrix(core.K.tauC)
    ec = []
    for src in ('Pcal', 'Pord'):
        th = np.load(theta(src, part))[pat]
        p = prior_nu(V['z'], V['u'], V['gp0'], g0, th, A, rho, physique)
        for al in ALPHA_TEST:
            pred = g0[:, None] + al * (p - g0[:, None])
            for j, h in enumerate(H):
                e = np.abs(pred[:, j] - y[:, j]) / y[:, j]
                # boucle EXPLICITE sur les sujets, sans bincount
                vals = [100 * e[pat == s].mean() for s in range(ns) if (pat == s).any()]
                ps = float(np.mean(vals)); gr = float(100 * e.mean())
                r = T[(T.bras == src) & (T.horizon == int(h)) & np.isclose(T.alpha, al)].iloc[0]
                for q, v in (('MARD_par_sujet', ps), ('MARD_groupee', gr)):
                    ec.append(dict(controle='b', partition=part, quoi=f'{src}|{h}|{al}|{q}',
                                   fichier=float(r[q]), recalcul=round(v, 6),
                                   ecart=abs(float(r[q]) - v), tolerance=tol(q)))
    return ec


# ------------------------------------------------------------------------------ (c) alpha etoile
def controle_alpha():
    T = pd.read_csv(O6 / 'BALAYAGE_AMPLITUDE_6E.csv', encoding='utf-8-sig')
    Aet = pd.read_csv(O6 / 'ALPHA_ETOILE_6E.csv', encoding='utf-8-sig')
    ec = []
    for _, r in Aet.iterrows():
        d = T[(T.partition == 'DEV') & (T.bras == r.bras) & (T.horizon == r.horizon)]
        v = T[(T.partition == 'VALIDATION') & (T.bras == r.bras) & (T.horizon == r.horizon)]
        aD = float(d.loc[d.MARD_par_sujet.idxmin(), 'alpha'])
        aV = float(v.loc[v.MARD_par_sujet.idxmin(), 'alpha'])
        paires = ((r.alpha_etoile_DEV, aD), (r.alpha_etoile_VALIDATION, aV),
                  (r.MARD_DEV_a_etoile,
                   float(d[np.isclose(d.alpha, aD)].MARD_par_sujet.iloc[0])),
                  (r.MARD_VAL_a_etoile_DEV,
                   float(v[np.isclose(v.alpha, aD)].MARD_par_sujet.iloc[0])),
                  (r.MARD_VAL_a_etoile_VAL,
                   float(v[np.isclose(v.alpha, aV)].MARD_par_sujet.iloc[0])))
        for i, (a, b) in enumerate(paires):
            q = 'alpha' if i < 2 else 'MARD_par_sujet'
            ec.append(dict(controle='c', partition='-', quoi=f'{r.bras}|{int(r.horizon)}|{i}',
                           fichier=float(a), recalcul=float(b), ecart=abs(float(a) - float(b)),
                           tolerance=tol(q)))
    return ec


# ----------------------------------------------------------------------------------- (d) premisse
def controle_premisse(part, n=300000):
    """Chemin independant : quadrature_components / coefficients / prior_and_sensor appelees
    separement, au lieu de `physique`, sur un sous-echantillon regulier."""
    T = pd.read_csv(O6 / 'PREMISSE_INSULINE_6E.csv', encoding='utf-8-sig')
    T = T[T.partition == part]
    V = variables(part); g0 = V['g0'].astype(float)
    A, rho = v5.sensor_matrix(core.K.tauC)
    pat = V['pat'].astype(int)
    ec = []
    for src in ('Pcal', 'Pord'):
        th = np.load(theta(src, part))[pat]
        out = {}
        for nom, zz in (('complet', V['z']), ('sans_I', None)):
            z = np.array(V['z'], copy=True)
            if nom == 'sans_I':
                z[:, 0:4] = 0
            nu = np.empty((len(g0), 7))
            for a in range(0, len(g0), BLOC):
                s = slice(a, a + BLOC)
                x = np.column_stack((V['gp0'][s], z[s], V['gp0'][s])).astype(float)
                L, R, Me = v5.quadrature_components(x, np.asarray(V['u'][s], float), core.K)
                t = th[s]
                q = v5.coefficients((L, R, Me), (t[:, 0:1], t[:, 1:2], t[:, 2:3]), t[:, 3:4])
                pr = v5.prior_and_sensor(x, q, core.K.tauC)[0]
                nu[s] = pr @ A[:, HK - 1] + g0[s][:, None] * rho[HK - 1]
            out[nom] = nu
        for j, h in enumerate(H):
            mc = out['complet'][:, j] - g0; mv = out['sans_I'][:, j] - g0
            contrib = mc - mv
            r = T[(T.bras == src) & (T.horizon == int(h))].iloc[0]
            for q, v in (('mouvement_complet_median', float(np.median(np.abs(mc)))),
                         ('contribution_sans_I_median', float(np.median(np.abs(contrib)))),
                         ('part_sans_I_pct',
                          100 * float(np.median(np.abs(contrib)) / np.median(np.abs(mc)))),
                         ('signe_change_sans_I_pct',
                          100 * float((np.sign(mc) != np.sign(mv)).mean()))):
                ec.append(dict(controle='d', partition=part, quoi=f'{src}|{h}|{q}',
                               fichier=float(r[q]), recalcul=round(v, 6),
                               ecart=abs(float(r[q]) - v), tolerance=tol(q)))
    return ec


# -------------------------------------------------------------------------------------- (e) strates
def controle_strates(part):
    T = pd.read_csv(O6 / 'INSULINE_STRATES_6E.csv', encoding='utf-8-sig')
    T = T[T.partition == part]
    Z = np.load(S6 / f'STRATES_INSULINE_{part}.npz')
    V = variables(part, ('z', 'y', 'g0', 'pat'))
    X = np.asarray(V['z'][:, 3], float)
    bx = np.quantile(X, [1 / 3, 2 / 3])
    ec = [dict(controle='e', partition=part, quoi='bornes_tercile_X',
               fichier=float(Z['bornes_X'][i]), recalcul=float(bx[i]),
               ecart=abs(float(Z['bornes_X'][i]) - float(bx[i])), tolerance=1e-9) for i in (0, 1)]
    ter = np.digitize(X, bx)
    ec.append(dict(controle='e', partition=part, quoi='labels_tercile_global',
                   fichier=int((Z['tercile_X'] != ter).sum()), recalcul=0,
                   ecart=float((Z['tercile_X'] != ter).sum()), tolerance=.5))
    # terciles PAR SUJET, recalcules par une boucle explicite sur les sujets
    pat0 = variables(part, ('pat',))['pat'].astype(int)
    ts = np.empty(len(X), np.int8)
    for s in np.unique(pat0):
        i = np.flatnonzero(pat0 == s)
        ts[i] = np.digitize(X[i], np.quantile(X[i], [1 / 3, 2 / 3]))
    ec.append(dict(controle='e', partition=part, quoi='labels_tercile_par_sujet',
                   fichier=int((Z['tercile_X_par_sujet'] != ts).sum()), recalcul=0,
                   ecart=float((Z['tercile_X_par_sujet'] != ts).sum()), tolerance=.5))
    # MARD par cellule, pour Pord graine 149, par pandas.groupby, sur les terciles PAR SUJET
    jeu = Jeu(part, NT, avec_q=False, bras='Pord')
    y = jeu.y.cpu().numpy().astype(float); g0 = jeu.g0.cpu().numpy().astype(float)
    net = creer('Pord', NT, W, 149, jeu.c.shape[1])
    net.load_state_dict(torch.load(M6C / 'Pord' / f'{NT}_{W}' / '149' / 'meilleur.pt',
                                   map_location=CARTE, weights_only=True))
    pr = prevoir(jeu, net).cpu().numpy().astype(float)
    del net, jeu; torch.cuda.empty_cache()
    pat = V['pat'].astype(int)
    det = lire(S6 / f'MARD_PAR_CELLULE_6E_{part}.json')['detail']
    for j, h in enumerate(H):
        e = 100 * np.abs(pr[:, j] - y[:, j]) / y[:, j]
        df = pd.DataFrame(dict(pat=pat, e=e, ter=Z['tercile_X_par_sujet']))
        m = df.groupby(['ter', 'pat']).e.mean().groupby('ter').mean()
        for i, nom in enumerate(('X bas', 'X moyen', 'X haut')):
            att = det[f'par_sujet|tercile|{int(h)}|{nom}']['Pord'][0]   # graine 149 = la premiere
            ec.append(dict(controle='e', partition=part, quoi=f'MARD_Pord|149|{h}|{nom}',
                           fichier=float(att), recalcul=round(float(m.loc[i]), 6),
                           ecart=abs(float(att) - float(m.loc[i])), tolerance=tol('MARD_Pord')))
    return ec


if __name__ == '__main__':
    quoi = sys.argv[1] if len(sys.argv) > 1 else 'tout'
    R = {}
    if quoi in ('tout', 'a'):
        R['a_ordre_des_etats'] = controle_ordre()
        for c in R['a_ordre_des_etats']:
            print(f'  (a) z[{c["slot"]}] = {c["claim"]:>2s}/{c["facteur_officiel"]:<5g} : effet sur Gp '
                  f'{c["amplitude_de_l_effet"]:7.3f} mmol/L, ecart relatif au DOP853 '
                  f'{c["ecart_relatif_claim"]:.2e} ; alternative {c["alternative"]:>2s} '
                  f'{c["rapport_alt_sur_claim"]:>8.0f} fois pire -> '
                  f'{"CONFIRME" if c["claim_retenu"] else "NON CONFIRME"}'
                  + ('  (alternative indiscernable)' if c['indiscernable'] else ''))
    ec = []
    if quoi in ('tout', 'b'):
        for p in ('DEV', 'VALIDATION'):
            ec += controle_balayage(p); print(f'  (b) {p} fait', flush=True)
    if quoi in ('tout', 'c'):
        ec += controle_alpha(); print('  (c) fait', flush=True)
    if quoi in ('tout', 'd'):
        for p in ('DEV', 'VALIDATION'):
            ec += controle_premisse(p); print(f'  (d) {p} fait', flush=True)
    if quoi in ('tout', 'e'):
        for p in ('DEV', 'VALIDATION'):
            ec += controle_strates(p); print(f'  (e) {p} fait', flush=True)
    E = pd.DataFrame(ec)
    if len(E):
        E['hors'] = E.ecart > E.tolerance
        hors = E[E.hors]
        print()
        print(f'  {len(E)} controles, {int(E.hors.sum())} hors tolerance')
        if len(hors):
            print(hors.to_string(index=False))
        marge = float((E.ecart / E.tolerance).max())
        print(f'  pire marge (ecart / tolerance) : {marge:.4f}')
        verdict = 'ACCORD' if not E.hors.any() else 'DIVERGENCE'
    else:
        marge = None; verdict = 'PARTIEL'
    print('  VERDICT DU RECALCUL :', verdict)
    f = S6 / 'RECALCUL_6E.json'
    anc = lire(f) if f.exists() else {}
    anc.update(dict(quand=maintenant(), verdict=verdict, pire_marge=marge,
                    nb_controles=int(len(E)), decimales=DEC, **R,
                    controles=E.to_dict('records') if len(E) else []))
    ecrire(f, anc)
