"""Controle physiologique du prior : integration de official_rhs SANS reseau.

Depuis un etat de repos a 8 mmol/L (basal nul, cascades vides) :
  - effet maximal de 1 U seule  : min sur 6 h de (gp avec bolus - gp sans evenement)
  - effet maximal de 50 g seuls : max sur 6 h de (gp avec repas - gp sans evenement)
  - retour depuis 14 mmol/L sans evenement : temps pour couvrir 63,2 % de l'ecart a l'asymptote
L'ecart a une trajectoire sans evenement isole l'effet de l'evenement de la derive vers Gref.

ADMISSIBLE si : 1 U dans [-4,0 ; -1,0] mmol/L, 50 g dans [+1,5 ; +6,0] mmol/L,
retour dans [2 h ; 12 h].
"""
from commun import *
import v3_core as core
from scipy.integrate import solve_ivp

BORNES = dict(bolus_1U=(-4.0, -1.0), repas_50g=(1.5, 6.0), retour_h=(2.0, 12.0))
HEURES, RETOUR_H = 6.0, 48.0


def _trajectoire(theta, initial, bolus=0., repas=0., heures=HEURES, pas=1., k=core.K, Ag=.85):
    """gp(t) par le solveur de reference, basal nul, evenement unique a t=0."""
    t = np.arange(0., heures * 60. + pas, pas)
    ev = [(0., bolus, repas)] if (bolus or repas) else []
    return core.reference_solution(t, ev, [(0., 0.)], theta, k=k, initial=initial)[:, 0], t


def controles(theta, k=core.K, strict=True):
    """theta = (kappa_I, kappa_M, Gref). Les trois valeurs, puis l'admissibilite."""
    th = tuple(float(x) for x in theta)
    if strict:
        base, _ = _trajectoire(th, None, k=k)
        gb, _ = _trajectoire(th, None, bolus=1., k=k)
        gm, _ = _trajectoire(th, None, repas=50., k=k)
    else:
        base, gb, gm = (_rapide(th, b, m, k) for b, m in ((0., 0.), (1., 0.), (0., 50.)))
    eff_u = float((gb - base).min())
    eff_g = float((gm - base).max())
    # Sans evenement et sans basal, X=I=Q=0 : dgp/dt = -SG (gp - Gref), asymptote exacte Gref.
    cible = 14. - .632 * (14. - th[2])
    if th[2] >= 13.9:
        ret = float('nan')
    else:
        g14, t14 = _trajectoire(th, [14., 0, 0, 0, 0, 0, 0, 14.], heures=RETOUR_H, pas=5., k=k) if strict \
            else (_rapide(th, 0., 0., k, RETOUR_H, [14., 0, 0, 0, 0, 0, 0, 14.]),
                  np.arange(0., RETOUR_H * 60. + 5., 5.))
        j = np.flatnonzero(g14 <= cible)
        ret = float(t14[j[0]] / 60.) if len(j) else float('nan')
    v = dict(bolus_1U=eff_u, repas_50g=eff_g, retour_h=ret)
    ok = {q: bool(np.isfinite(v[q]) and BORNES[q][0] <= v[q] <= BORNES[q][1]) for q in v}
    return dict(**{q: round(v[q], 4) for q in v}, admissible=all(ok.values()),
                detail={q: ('ok' if ok[q] else 'hors bornes') for q in v})


def _rapide(theta, bolus, repas, k=core.K, heures=HEURES, initial=None, Ag=.85):
    """Meme integration, tolerance relachee : sert dans la penalite de E3."""
    x = np.zeros(8) if initial is None else np.array(initial, float)
    if initial is None:
        x[[0, 7]] = 8.
    x[3] += bolus
    x[5] += Ag * core.NU * repas
    pas = 1. if heures <= HEURES else 5.
    t = np.arange(0., heures * 60. + pas, pas)
    s = solve_ivp(lambda tt, xx: core.official_rhs(tt, xx, 0., k, *theta), [0., t[-1]], x,
                  method='DOP853', rtol=1e-8, atol=1e-10, t_eval=t)
    assert s.success
    return s.y[0]


def penalite(theta, k=core.K):
    """Residus >0 quand une borne est violee ; 0 a l'interieur. Pour E3."""
    c = controles(theta, k=k, strict=False)
    r = []
    for q, (lo, hi) in BORNES.items():
        x = c[q]
        if not np.isfinite(x):
            r.append(10.)
        else:
            e = max(lo - x, 0., x - hi) / (hi - lo)
            r.append(e)
    return np.array(r), c


if __name__ == '__main__':
    import time, sys
    p = verifier('PARAMETRES_POPULATION_LOCK')
    th = (p['kappa_I'], p['kappa_M'], p['Gref'])
    kin = v5_replace = None
    import v5_final as v5
    k = v5.replace(core.K, SG=p['SG'])
    t0 = time.perf_counter()
    strict = controles(th, k=k, strict=True)
    t1 = time.perf_counter()
    rapide = controles(th, k=k, strict=False)
    t2 = time.perf_counter()
    out = dict(date=maintenant(), bornes={q: list(v) for q, v in BORNES.items()},
               parametres_3B=dict(kappa_I=th[0], kappa_M=th[1], Gref=th[2], SG=p['SG']),
               controle_3B=strict, controle_3B_tolerance_relachee=rapide,
               secondes_strict=round(t1 - t0, 2), secondes_relache=round(t2 - t1, 2),
               ecart_strict_relache={q: round(abs(strict[q] - rapide[q]), 6)
                                     for q in ('bolus_1U', 'repas_50g', 'retour_h')},
               note='effet = ecart a la trajectoire sans evenement, basal nul, depart au repos a 8 mmol/L')
    (S / 'CONTROLE_PHYSIOLOGIQUE_3B.json').write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                      encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))
