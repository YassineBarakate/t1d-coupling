"""Tests avant verrou : les 14 tests de 3B rejoues sur 3C, plus 4 tests propres a 3C.
Ecrit sorties\\TESTS_3C.json."""
from commun import *
import re, shutil, tempfile, acces, a_origines3c as bo, v3_core as core
from modeles3c import *
from scipy.integrate import solve_ivp
from c_plausibilite import rhs_sans_repas

R = {}


def t(n, ok, **k):
    R[n] = dict(resultat='PASS' if ok else 'FAIL', **k)
    print(R[n]['resultat'], n, k, flush=True)


L = verrou_3b('DECOUPAGE_3B_LOCK'); rng = np.random.default_rng(5); p = pop()
A, rho = v5.sensor_matrix(K.tauC)

# 1 causalite des entrees
mx = 0; diff = 0
for s in ('Loop', 'ReplaceBG', 'AZT1D'):
    r = bo.grille(acces.patient(s, L['DEV'][s][0], bo.P))
    _, k, _ = bo.origines(r, 'DEV', False)
    k = k[rng.choice(len(k), 6, replace=False)]
    a, _ = bo.variables(r, k)
    for j, kk in enumerate(k):
        q = {c: (v.copy() if isinstance(v, np.ndarray) else v) for c, v in r.items()}
        q['CGM'][kk + 1:] = rng.uniform(50, 390, len(q['CGM']) - kk - 1)
        for c in ('basal', 'bolus', 'insulin', 'carbs'):
            q[c][kk:] = rng.uniform(0, 30, len(q[c]) - kk)
        b, _ = bo.variables(q, np.array([kk]))
        mx = max(mx, *(float(np.nanmax(np.abs(a[c][j] - b[c][0]))) if np.isfinite(a[c][j]).any() else 0.
                       for c in a if c != 'k'))
        q2 = {c: (v.copy() if isinstance(v, np.ndarray) else v) for c, v in r.items()}
        q2['bolus'][kk - 1] = 7.
        diff += abs(bo.variables(q2, np.array([kk]))[0]['x'][0] - a['x'][j]).max() > 0
t('causalite : futur et ligne insuline t modifies', mx == 0, ecart_max=mx, origines=18)
t('la ligne t-5 est bien utilisee', diff == 18)

# 2 unites
n = 600; b = np.repeat(rng.uniform(.02, .2, n // 12), 12)
B = np.where(rng.random(n) < .03, rng.uniform(1, 6, n), 0)
C = np.where(rng.random(n) < .03, rng.uniform(10, 60, n), 0)
Z = bo.cascade5(b, B, C, bo.PHI, bo.GAM, core.NU)
q = dict(u=np.repeat(b / 5, 5), B=np.zeros(5 * n), D=np.zeros(5 * n)); q['B'][::5] = B; q['D'][::5] = C
z1 = core.cascade(q)
e = max(abs(Z[k] - (z1[5 * k] - np.r_[B[k], 0, 0, 0, core.NU * C[k], 0])).max() for k in range(1, n))
t('unites : cascade 5 min = cascade 1 min du projet (U/min, U, g)', e < 1e-9, ecart_max=float(e))
t('unites : 180,156 mg/dL = 10 mmol/L', abs(180.156 / MG - 10) < 1e-12)

# 3 solveur de reference, avec le theta DU patient
pas = 37717
sel = np.arange(0, 899138, pas)[:16]
z = np.array(charge('DEV', 'z')[sel], float); u = np.array(charge('DEV', 'u')[sel], float)
g = np.array(charge('DEV', 'gp0')[sel], float); g0 = np.array(charge('DEV', 'g0')[sel], float)
pt = np.array(charge('DEV', 'pat'))[sel]
TH = theta('DEV', 'PCAL')[pt]
_, pr = physique(z, u, g, TH)
eg = es = 0
for j in range(len(z)):
    ki, km, ref, sg = TH[j]
    kin = v5.replace(K, SG=sg)
    x0 = np.array([g[j], ki * z[j, 3], z[j, 2], z[j, 0], z[j, 1], .85 * z[j, 4], .85 * z[j, 5], g0[j]])
    s_ = core.reference_solution(np.arange(0, 121, 5.), [], [(0., u[j] * 60)], (ki, km, ref), kin, x0)
    eg = max(eg, abs(s_[:, 0] - pr[j]).max())
    es = max(es, abs(s_[1:, 7] - (pr[j] @ A + g0[j] * rho)).max())
t('solveur de reference : prior plasma et capteur (mmol/L)', eg < .05 and es < .05,
  plasma_max=float(eg), capteur_max=float(es), cas=len(z))

# 4 reseaux
JT = np.r_[0:6000, 1000000:1006000]; JE = np.r_[0:4000, 800000:804000]
J = Jeu('TRAIN', 'calibre', True, JT); E = Jeu('DEV', 'calibre', False, JE)
JM = Jeu('TRAIN', 'M', True, JT)
nets = {b: creer(b, 149, J.c.shape[1]) for b in BRAS}
np_ = {b: sum(v.numel() for v in n.parameters()) for b, n in nets.items()}
t('parametres a 5 % pres', max(np_.values()) / min(np_.values()) < 1.05, **np_)
t('initialisation : encodeur identique, Pcal=Pcal0=M',
  len({poids_sha(n.enc.state_dict()) for n in nets.values()}) == 1
  and len({poids_sha(nets[b].state_dict()) for b in ('Pcal', 'Pcal0', 'M')}) == 1)
i = torch.arange(256, device=DEV); pos = True; anc = 0.
for b, n in nets.items():
    Q = JM if b == 'M' else J
    m = creer(b, 1, J.c.shape[1]); [v.data.mul_(20) for v in m.parameters()]
    y, gp = m(Q.x[i] * 5, Q.c[i] * 5, Q.base(b, i), Q.g0[i])
    pos &= bool(torch.isfinite(y).all() & (y > 0).all())
    if gp is not None:
        pos &= bool((gp > 0).all()); anc = max(anc, float((gp[:, 0] - Q.gp0[i]).abs().max()))
t('positivite, poids x20 et entrees x5', pos)
gx = np.array([7., 8.6, 6.3, 9.7, 8.2]); cur = 6.2; vv = []
for j in range(4):
    cur = solve_ivp(lambda tt, yy: (gx[j] + (gx[j + 1] - gx[j]) * tt / 5 - yy) / K.tauC, (0, 5), [cur],
                    method='DOP853', rtol=1e-12, atol=1e-13).y[0, -1]
    vv.append(cur)
a4 = gx @ A[:5, :4] + 6.2 * rho[:4]
t('ancrage : plasma a t et capteur parti de la mesure', anc == 0 and abs(np.array(vv) - a4).max() < 1e-9,
  plasma=anc, capteur_vs_solveur=float(abs(np.array(vv) - a4).max()))


def fd(b):
    Q0 = JM if b == 'M' else J
    n = creer(b, 3, J.c.shape[1]).double(); i = torch.arange(64, device=DEV)
    Q = type('Q', (), {})()
    [setattr(Q, k, getattr(Q0, k).double() if torch.is_tensor(getattr(Q0, k)) else getattr(Q0, k))
     for k in ('x', 'c', 'y', 'g0', 'gp0', 'w', 'q', 'prior', 'ech')]
    Q.base = lambda bb, ii: Jeu.base(Q, bb, ii)
    import modeles3c as mm
    sv = mm.WT; mm.WT = sv.double()
    lam = 1. if b == 'Pcal' else 0.
    f = lambda: (lambda o, h: o + lam * h)(*perte(Q, n, i, lam))
    l = f(); gr = torch.autograd.grad(l, list(n.parameters())); e = 0
    nul = sum(float(v.abs().max()) == 0 for v in gr)
    for v, gg in list(zip(n.parameters(), gr))[::4]:
        k = int(gg.abs().argmax()); h = 1e-6; w = v.data.view(-1); o = w[k].item()
        w[k] = o + h; aa = f().item(); w[k] = o - h; cc = f().item(); w[k] = o
        e = max(e, abs((aa - cc) / 2 / h - gg.view(-1)[k].item()) / max(1e-6, abs(gg.view(-1)[k].item())))
    mm.WT = sv
    return e, nul


g_ = {b: fd(b) for b in BRAS}
t('gradients : autodiff = differences finies, aucun nul',
  all(e < 1e-3 and n == 0 for e, n in g_.values()), ecart_relatif_max=max(e for e, _ in g_.values()))
d = Path(tempfile.mkdtemp(dir=S))
a, _ = entrainer(J, E, 'Pcal', 149, 1e-3, d / 'a', epochs=3)
entrainer(J, E, 'Pcal', 149, 1e-3, d / 'b', stop=1, epochs=3)
c, _ = entrainer(J, E, 'Pcal', 149, 1e-3, d / 'b', epochs=3)
t('reprise : identique au bit pres',
  poids_sha(a.state_dict()) == poids_sha(c.state_dict()) and sha(d / 'a/meilleur.pt') != ''
  and lire(d / 'a/fini.json')['DEV_long'] == lire(d / 'b/fini.json')['DEV_long'])
shutil.rmtree(d)

# 5 fuites et scelles
kk = lambda x: {(s, i) for s, l in L[x].items() for i in l}
te = pd.read_pickle(A3 / 'sorties/passe1_test.pkl'); te = set(zip(te.s, te.i))
t('patients : TRAIN, DEV, VALIDATION disjoints ; DEV et VALIDATION absents de TEST',
  not kk('TRAIN') & kk('DEV') and not (kk('TRAIN') | kk('DEV')) & kk('VALIDATION')
  and not (kk('DEV') | kk('VALIDATION')) & te)
c0 = L['communs']['Loop'][0]
r = bo.grille(acces.patient('Loop', c0, bo.P)) if c0 in L['TRAIN']['Loop'] else None
if r is not None:
    _, k, _ = bo.origines(r, 'TRAIN', True)
    t('patients communs : derniere cible 24 h avant la fin', k.max() + 24 <= len(r['CGM']) - 288,
      marge_pas=int(len(r['CGM']) - (k.max() + 24)))
ok = True
for s, i in [(s, l[0]) for s, l in L['VALIDATION'].items()]:
    try:
        acces.patient(s, i, bo.P); ok = False
    except acces.ValidationFermee:
        pass
for s in ('PEDAP', 'OhioT1DM', 'T1D-UOM'):
    try:
        acces.patient(s, 'x', bo.P); ok = False
    except acces.EtudeFermee:
        pass
try:
    acces.lire_test(['CGM']); ok = False
except acces.TestScelle:
    pass
MO = re.compile(r'(ParquetFile|read_table|read_parquet|read_schema)\(')
ok &= not any(MO.search(f.read_text(encoding='utf-8-sig')) for f in Path('.').glob('*.py')
              if f.name not in ('acces.py', 'tests3c.py'))
t('scelles : VALIDATION, etudes reservees, TEST', ok)

# 6 TESTS PROPRES A 3C
# 6a causalite de la calibration : rien apres la fin du 14e jour valide n'entre dans l'estimation,
#     et rien avant cette fin n'entre dans les entrees de modele.
cal_ok = mod_ok = True; marge = 10 ** 9
for s in ('Loop', 'ReplaceBG', 'AZT1D'):
    for part in ('TRAIN', 'DEV'):
        i0 = L[part][s][0]
        r = bo.grille(acces.patient(s, i0, bo.P))
        cal, mod, lg = bo.origines(r, part, i0 in L['communs'].get(s, []))
        v, j = bo.jours_valides(r); jf = lg['jfin']
        if len(cal):
            cal_ok &= bool((j[cal] <= jf).all() and (j[np.minimum(cal + 24, len(r['CGM']) - 1)] <= jf).all()
                           and v[j[cal]].all())
        if len(mod):
            mod_ok &= bool((j[mod - 12] > jf).all())
            marge = min(marge, int((j[mod - 12] - jf).min()))
t('calibration causale : origines d ajustement dans la fenetre des 14 jours valides', cal_ok)
t('origines de modele strictement apres la fenetre (fenetre d entree de 60 min comprise)', mod_ok,
  marge_jours=int(marge))

# 6b le bras M n'a ni insuline ni repas : identique a la limite kappa_M -> 0 du chemin complet
gg = np.array(charge('DEV', 'gp0')[sel], float)
thm = theta('DEV', 'M')[pt]
_, pm = physique_M(gg, thm)
th0 = thm.copy(); th0[:, 0] = 0.; th0[:, 1] = 1e-12
_, pl = physique(z, u, gg, th0)
em = float(abs(pm - pl).max())
# et contre l'integration de rhs_sans_repas
er = 0.
for j in range(4):
    kin = v5.replace(K, SG=thm[j, 3])
    s_ = solve_ivp(lambda tt, xx: rhs_sans_repas(tt, xx, u[j] * 60, kin, 0., 0., thm[j, 2]),
                   [0, 120], np.array([gg[j], 0, 0, 0, 0, 0, 0, g0[j]]), method='DOP853',
                   rtol=1e-11, atol=1e-12, t_eval=np.arange(0, 121, 5.))
    er = max(er, abs(s_.y[0] - pm[j]).max())
t('bras M sans terme repas : egal a la limite kappa_M -> 0 et au solveur', em < 1e-9 and er < .05,
  quadrature_max=em, solveur_max=float(er))

# 6c chaque ligne utilise le theta de SON patient
pp = np.array(charge('DEV', 'pat'))[sel]
perm = TH[::-1].copy()
_, pr2 = physique(z, u, g, perm)
t('prior par patient : permuter les theta change le prior',
  float(abs(pr2 - pr).max()) > 1e-6 and len(set(map(tuple, TH.tolist()))) > 1,
  ecart_max=float(abs(pr2 - pr).max()), thetas_distincts=len(set(map(tuple, TH.tolist()))))

(S / 'TESTS_3C.json').write_text(json.dumps(dict(date=maintenant(), tests=R), ensure_ascii=False, indent=1),
                                 encoding='utf-8')
print('BILAN', 'PASS' if all(v['resultat'] == 'PASS' for v in R.values()) else 'FAIL', len(R))
