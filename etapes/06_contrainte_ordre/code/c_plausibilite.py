"""Controle de plausibilite du prior calibre. python c_plausibilite.py TRAIN|DEV|VALIDATION

DESCRIPTIF : ne sert jamais a selectionner un patient.

Pour chaque patient, reference_solution depuis Gp = Gs = 9 mmol/L, basal constant au debit median
du patient, cascades insuline et repas vides. Les trois quantites sont des ECARTS a la trajectoire
SANS evenement, de meme basal : c'est le seul moyen d'isoler l'evenement de la derive vers Gref.
  a) bolus de 1 U seul   : baisse maximale de Gp sur 300 min (sensibilite a l'insuline, en mmol/L/U)
  b) repas de 10 g seul  : hausse maximale de Gp sur 300 min
  c) repas de 60 g + bolus de 6 U : ecart maximal sur 120 min, rapporte a l'amplitude de la derive
     vers Gref sur 120 min -> part des evenements

La colonne *_brut donne aussi l'extremum absolu de la trajectoire, pour comparaison.
"""
from commun import *
import sys, time
import v3_core as core, v5_final as v5

NOMS = ('kappa_I', 'kappa_M', 'Gref', 'SG')
SENS_OK = (0.5, 6.0)          # bornes cliniques annoncees par le mandat, pour la part des patients
SEUIL_PART = .25              # si la mediane de la part des evenements reste sous ce seuil : prior inerte


def rhs_sans_repas(t, x, u, k, kI, kM, Gref, VI=1., Ag=.85):
    """official_rhs prive du terme d'apparition du glucose. Pour le bras M, ou kappa_M = 0 rendrait
    VG = Ag/kM infini : on retire le terme au lieu de diviser par zero."""
    gp, X, I, S1, S2, Q1, Q2, gs = x
    SI = kI * VI
    return np.array([-(k.SG + X) * gp + k.SG * Gref,
                     -k.p2 * X + k.p2 * SI * I, -k.ke * I + S2 / (k.tauI * VI),
                     u / 60 - S1 / k.tauI, (S1 - S2) / k.tauI, -Q1 / k.tauG,
                     (Q1 - Q2) / k.tauG, (gp - gs) / k.tauC])


def trajectoire(theta, kin, basal_u_min, bolus=0., repas=0., minutes=300., pas=5., g=9.):
    """Gp(t) par le solveur de reference. basal en U/min (converti en U/h pour official_rhs)."""
    t = np.arange(0., minutes + pas, pas)
    ev = [(0., bolus, repas)] if (bolus or repas) else []
    x0 = np.array([g, 0, 0, 0, 0, 0, 0, g], float)
    return core.reference_solution(t, ev, [(0., basal_u_min * 60.)], tuple(theta[:3]), kin, x0)[:, 0], t


def controle(theta, basal_u_min, g=9.):
    """Les trois quantites du point 4, plus leurs versions brutes."""
    kin = v5.replace(core.K, SG=float(theta[3]))
    b300, _ = trajectoire(theta, kin, basal_u_min, minutes=300.)
    u300, _ = trajectoire(theta, kin, basal_u_min, bolus=1., minutes=300.)
    m300, _ = trajectoire(theta, kin, basal_u_min, repas=10., minutes=300.)
    b120 = b300[:25]
    c120, _ = trajectoire(theta, kin, basal_u_min, bolus=6., repas=60., minutes=120.)
    derive = abs(b120[-1] - g)
    ecart = float(abs(c120 - b120).max())
    return dict(sensibilite_1U=float((b300 - u300).max()),
                repas_10g=float((m300 - b300).max()),
                evenements_60g_6U=ecart,
                derive_120min=float(derive),
                part_evenements=float(ecart / derive) if derive > 1e-9 else float('nan'),
                sensibilite_1U_brut=float(g - u300.min()),
                repas_10g_brut=float(m300.max() - g))


def resume(df, col):
    v = df[col].to_numpy(float)
    v = v[np.isfinite(v)]
    q = np.percentile(v, [0, 25, 50, 75, 100]) if len(v) else [np.nan] * 5
    return dict(n=int(len(v)), min=round(float(q[0]), 4), q1=round(float(q[1]), 4),
                mediane=round(float(q[2]), 4), q3=round(float(q[3]), 4), max=round(float(q[4]), 4))


if __name__ == '__main__':
    part = sys.argv[1]
    d = D / (part + '_CAL')
    th = np.load(d / 'theta_PCAL.npy')
    mt = pd.read_pickle(d / 'patients.pkl')
    bas = mt.basal_median_U_par_min.to_numpy(float)
    t0 = time.perf_counter()
    L = [dict(partition=part, indice=p, **{NOMS[q]: float(th[p, q]) for q in range(4)},
              basal_median_U_par_min=float(bas[p]), **controle(th[p], bas[p])) for p in range(len(th))]
    T = pd.DataFrame(L)
    p3b = verrou_3b('PARAMETRES_POPULATION_LOCK')
    pop = np.array([p3b[q] for q in NOMS], float)
    cp = pd.DataFrame([dict(partition='population_3B', indice=-1, **{NOMS[q]: float(pop[q]) for q in range(4)},
                            basal_median_U_par_min=float(np.median(bas)),
                            **controle(pop, float(np.median(bas))))])
    T = pd.concat([T, cp], ignore_index=True)
    T.round(6).to_csv(S / f'PLAUSIBILITE_{part}.csv', index=False, encoding='utf-8-sig')
    pat = T[T.partition == part]
    med = float(np.nanmedian(pat.part_evenements))
    out = dict(date=maintenant(), partition=part, patients=int(len(pat)),
               protocole='reference_solution depuis Gp=Gs=9 mmol/L, basal constant au debit median '
                         'du patient, cascades vides ; ecart a la trajectoire sans evenement',
               distributions={c: resume(pat, c) for c in ('sensibilite_1U', 'repas_10g',
                                                          'evenements_60g_6U', 'derive_120min',
                                                          'part_evenements', 'sensibilite_1U_brut',
                                                          'repas_10g_brut')},
               part_sensibilite_dans_0p5_6=round(float(((pat.sensibilite_1U >= SENS_OK[0]) &
                                                        (pat.sensibilite_1U <= SENS_OK[1])).mean()), 4),
               bornes_sensibilite=list(SENS_OK),
               population_3B={c: round(float(cp.iloc[0][c]), 4) for c in
                              ('sensibilite_1U', 'repas_10g', 'evenements_60g_6U', 'derive_120min',
                               'part_evenements')},
               mediane_part_evenements=round(med, 4), seuil_inerte=SEUIL_PART,
               verdict_inerte=bool(med < SEUIL_PART), secondes=round(time.perf_counter() - t0, 1))
    (S / f'PLAUSIBILITE_{part}.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))
