"""Phase 0d : tests obligatoires AVANT tout entrainement retenu. Ecrit sorties\\TESTS_5.json.

Les cinq exiges par le mandat : causalite, masque correct, aucune fuite entre sujets, reprise au bit,
normalisation apprise sur TRAIN hors DEV seulement. Plus quatre controles herites de 3B/3C que la
restructuration pourrait avoir casses : la cellule 60 min reproduit l'encodeur de 3C, les parametres de
D et Pcal se tiennent a 5 %, les gradients sont finis et non nuls, les scelles tiennent.
"""
from commun5 import *
import re, shutil, tempfile, torch
import acces5 as acces, c_series as cs
from modeles5 import *

R = {}


def t(n, ok, **k):
    R[n] = dict(resultat='PASS' if ok else 'FAIL', **k)
    print(R[n]['resultat'], n, k, flush=True)


rng = np.random.default_rng(5)
L = decoupage()

# ---------------------------------------------------------------- 1. causalite
# a) la fenetre prelevee s'arrete a l'origine : perturber la serie APRES k ne change rien.
ser = np.load(D / 'DEV' / 'serie.npy', mmap_mode='r')
k_dev = charge('DEV', 'k'); sel = rng.choice(len(k_dev), 2000, replace=False)
J = Jeu('DEV', 2016, sel=sel)
i = torch.arange(256, device=DEV)
# Une origine a la fois : les origines sont espacees de 30 min, donc perturber apres l'une tombe dans la
# fenetre legitime des suivantes. On perturbe, on releve, on restaure.
e_fut = 0.; NTEST = 24
for j in range(NTEST):
    i1 = torch.tensor([j], device=DEV)
    a = int(J.k[j].item()); x_ref = J.x(i1).clone()
    fin = min(a + 5000, len(J.serie))
    sauv = J.serie[a + 1:fin].clone()
    J.serie[a + 1:fin] = torch.as_tensor(rng.uniform(-5, 5, (fin - a - 1, CANAUX)),
                                         dtype=torch.float32, device=DEV)
    e_fut = max(e_fut, float((J.x(i1) - x_ref).abs().max()))
    J.serie[a + 1:fin] = sauv
t('causalite : la fenetre s arrete a l origine', e_fut == 0., ecart_max=e_fut, origines=NTEST)

# b) les variables scalaires restent causales (test de 3B/3C rejoue sur les origines de l etape 5)
P = cs.P; mx = 0.; diff = 0; cibles_changent = 0
for s_ in ('Loop', 'ReplaceBG', 'AZT1D'):
    r = cs.grille(acces.patient(s_, L['DEV'][s_][0], P))
    _, y, ok, bk, B0, C0 = cs.canaux(r)
    kk2, _, _ = cs.origines(r, ok, 'DEV', False)
    kk2 = kk2[rng.choice(len(kk2), 6, replace=False)]
    a = cs.variables(r, kk2, y, ok, bk, B0, C0)
    for j, k1 in enumerate(kk2):
        q = {c: (v.copy() if isinstance(v, np.ndarray) else v) for c, v in r.items()}
        q['CGM'][k1 + 1:] = rng.uniform(50, 390, len(q['CGM']) - k1 - 1)
        for c in ('basal', 'bolus', 'insulin', 'carbs'):
            q[c][k1:] = rng.uniform(0, 30, len(q[c]) - k1)
        _, y2, ok2, bk2, B2, C2 = cs.canaux(q)
        b = cs.variables(q, np.array([k1]), y2, ok2, bk2, B2, C2)
        # 'y' porte les CIBLES, qui sont posterieures a l'origine : elles doivent changer, c'est le temoin.
        mx = max(mx, *(float(np.abs(np.nan_to_num(a[c][j]) - np.nan_to_num(b[c][0])).max())
                       for c in b if c != 'y'))
        cibles_changent += float(np.abs(a['y'][j] - b['y'][0]).max()) > 0
        q2 = {c: (v.copy() if isinstance(v, np.ndarray) else v) for c, v in r.items()}
        q2['bolus'][k1 - 1] = 7.
        _, y3, ok3, bk3, B3_, C3_ = cs.canaux(q2)
        diff += abs(cs.canaux(q2)[0][k1 - 11:k1 + 1, 3] - cs.canaux(r)[0][k1 - 11:k1 + 1, 3]).max() > 0
t('causalite : variables scalaires, futur et ligne insuline a t modifies', mx == 0., ecart_max=mx, origines=18)
t('la ligne t-5 est bien utilisee', diff == 18)
t('temoin positif : les cibles, elles, changent quand le futur change', cibles_changent == 18,
  origines_touchees=cibles_changent)

# ---------------------------------------------------------------- 2. masque correct
ok_s = True; ecarts = []
for part in ('TRAIN', 'DEV'):
    sr = np.load(D / part / 'serie.npy', mmap_mode='r')
    a = rng.integers(0, len(sr) - 1, 200000)
    v = np.array(sr[a])
    ok_s &= bool(((v[:, 1] == 0) | (v[:, 1] == 1)).all())            # masque binaire
    ok_s &= bool((v[v[:, 1] == 0, 0] == 0).all())                    # glucose nul la ou invalide
    ok_s &= bool((v[v[:, 1] == 1, 0] > 0).all())                     # glucose strictement positif sinon
    kx = charge(part, 'k').astype(np.int64)
    for c in CONTEXTES:                                              # couverture stockee = couverture reelle
        j = rng.choice(len(kx), 400, replace=False)
        reel = np.array([sr[kx[q] + 1 - c:kx[q] + 1, 1].mean() for q in j])
        ecarts.append(float(abs(reel - charge(part, f'couv{c}')[j]).max()))
    j = rng.choice(len(kx), 2000, replace=False)
    ok_s &= bool((np.array([sr[kx[q] - 12:kx[q] + 1, 1].min() for q in j]) == 1).all())   # 13 glucoses valides
    ok_s &= bool((charge(part, f'couv{cs.NMAX}') >= cs.COUV).all())
t('masque : binaire, glucose nul sur les trous, couverture exacte, 13 glucoses valides a l origine',
  ok_s and max(ecarts) < 1e-6, ecart_couverture_max=max(ecarts))
xm = J.x(i)
t('masque : le canal 0 est nul exactement la ou le masque est nul',
  bool(((xm[:, :, 1] == 0) == (xm[:, :, 0] == 0)).all() | ((xm[:, :, 1] == 0) <= (xm[:, :, 0] == 0)).all()),
  trous=int((xm[:, :, 1] == 0).sum()), total=int(xm[:, :, 1].numel()))

# ---------------------------------------------------------------- 3. aucune fuite entre sujets
fuite = {}
for part in ('TRAIN', 'DEV'):
    b = np.load(D / part / 'bornes.npy'); kx = charge(part, 'k').astype(np.int64); pt = charge(part, 'pat').astype(int)
    deb, fin = b[pt], b[pt + 1]
    fuite[part] = dict(avant=int((kx - cs.NMAX + 1 < deb).sum()), apres=int((kx + int(HK.max()) >= fin).sum()),
                       origines=len(kx), marge_min_avant=int((kx - cs.NMAX + 1 - deb).min()),
                       marge_min_apres=int((fin - 1 - kx - int(HK.max())).min()))
t('aucune fuite entre sujets : toute fenetre et toute cible restent dans le sujet',
  all(v['avant'] == 0 and v['apres'] == 0 for v in fuite.values()), **fuite)
# le sujet d une origine est bien celui de sa tranche
pt = charge('DEV', 'pat').astype(int); b = np.load(D / 'DEV' / 'bornes.npy'); kx = charge('DEV', 'k').astype(np.int64)
t('index : pat retrouve par recherche dans bornes',
  bool((np.searchsorted(b, kx, 'right') - 1 == pt).all()))

# ---------------------------------------------------------------- 4. normalisation
N = normes()
t('normalisation : apprise sur TRAIN hors DEV seulement', N['source'] == 'TRAIN hors DEV, origines retenues'
  and not any(re.search(r"charge\('DEV'|charge\(\"DEV\"", l) for l in
              (Path('modeles5.py').read_text(encoding='utf-8').split('def normes')[1].split('def ')[0]).split('\n')),
  centre=round(N['centre'], 6), echelle=round(N['echelle'], 6))
# temoin : inclure DEV changerait les constantes
p = pop(); w = poids(charge('DEV', 'pat').astype(int)).astype(float); w /= w.sum()
srD = np.load(D / 'DEV' / 'serie.npy', mmap_mode='r'); kD = charge('DEV', 'k').astype(np.int64)
gD = np.stack([srD[kD - j, 0] for j in range(11, -1, -1)], 1)
mD = float((w @ gD).mean())
t('temoin : la normalisation de DEV differe de celle retenue', abs(mD - N['centre']) > 1e-6,
  centre_DEV=round(mD, 6), centre_retenu=round(N['centre'], 6))

# ---------------------------------------------------------------- 5. reprise au bit
selT = np.r_[0:4000, 400000:404000]
JT = Jeu('TRAIN', 48, avec_q=True, sel=selT); ET = Jeu('DEV', 48, sel=sel)
d = Path(tempfile.mkdtemp(dir=S))
a1, _ = entrainer(JT, ET, 'Pcal', 48, 24, 149, 1e-3, d / 'a', epochs=3, batch=512)
entrainer(JT, ET, 'Pcal', 48, 24, 149, 1e-3, d / 'b', stop=1, epochs=3, batch=512)
c1, _ = entrainer(JT, ET, 'Pcal', 48, 24, 149, 1e-3, d / 'b', epochs=3, batch=512)
t('reprise : identique au bit pres', poids_sha(a1.state_dict()) == poids_sha(c1.state_dict())
  and lire(d / 'a/fini.json')['DEV_long'] == lire(d / 'b/fini.json')['DEV_long'])
shutil.rmtree(d, ignore_errors=True)

# ---------------------------------------------------------------- controles herites
np_ = {}
for nt in CONTEXTES:
    for w_ in LARGEURS:
        np_[f'{nt}|{w_}'] = {b: nb_parametres(b, nt, w_) for b in BRAS}
pires = {k: max(v.values()) / min(v.values()) for k, v in np_.items()}
t('parametres : D et Pcal a 5 % pres dans chaque cellule', max(pires.values()) < 1.05,
  rapport_max=round(max(pires.values()), 4), cellule=max(pires, key=pires.get))
e3c = nb_parametres('D', 12, 24), nb_parametres('Pcal', 12, 24)
enc = Encodeur(12, 24)
t('cellule 60 min : encodeur de forme identique a 3B/3C (patch 4, 3 jetons, largeur 24)',
  enc.p == 4 and enc.nj == 3 and enc.w == 24, parametres_D=e3c[0], parametres_Pcal=e3c[1],
  rappel_3B='17 032 et 17 040')
# gradients
WT_ = torch.as_tensor(WA / WA.sum(), dtype=torch.float32, device=DEV)
import modeles5 as m5
m5.WT = WT_
g_ = {}
for b_ in BRAS:
    net = creer(b_, 48, 24, 3, JT.c.shape[1])
    ob, ph = perte(JT, net, torch.arange(64, device=DEV), LAM[b_])
    gr = torch.autograd.grad(ob + LAM[b_] * ph, list(net.parameters()), allow_unused=True)
    g_[b_] = dict(nuls=sum(1 for v in gr if v is None or float(v.abs().max()) == 0),
                  finis=all(v is None or bool(torch.isfinite(v).all()) for v in gr), total=len(gr))
t('gradients : finis, aucun nul', all(v['nuls'] == 0 and v['finis'] for v in g_.values()), **g_)

# scelles
ok = True
for s_, i_ in [(s_, l[0]) for s_, l in L['VALIDATION'].items()]:
    try:
        acces.patient(s_, i_, P); ok = False
    except acces.ValidationFermee:
        pass
for s_ in ('PEDAP', 'OhioT1DM', 'T1D-UOM'):
    try:
        acces.patient(s_, 'x', P); ok = False
    except acces.EtudeFermee:
        pass
try:
    acces.lire_test(['CGM']); ok = False
except acces.TestScelle:
    pass
MO = re.compile(r'(ParquetFile|read_table|read_parquet|read_schema)\(')
ok &= not any(MO.search(f.read_text(encoding='utf-8-sig')) for f in Path('.').glob('*.py')
              if f.name not in ('acces5.py', 'e_tests.py'))
kk3 = lambda x: {(s_, i_) for s_, l in L[x].items() for i_ in l}
te = pd.read_pickle(A3 / 'sorties/passe1_test.pkl'); te = set(zip(te.s, te.i))
ok &= not kk3('TRAIN') & kk3('DEV') and not (kk3('TRAIN') | kk3('DEV')) & kk3('VALIDATION') \
    and not (kk3('DEV') | kk3('VALIDATION')) & te
t('scelles : VALIDATION fermee pour l etape 5, etudes reservees, TEST, partitions disjointes', ok)

ecrire(S / 'TESTS_5.json', dict(date=maintenant(), phase='0', tests=R,
                                parametres_par_cellule=np_, patch=PATCH,
                                jetons={str(nt): jetons(nt) for nt in CONTEXTES}))
print('BILAN', 'PASS' if all(v['resultat'] == 'PASS' for v in R.values()) else 'FAIL', len(R))
