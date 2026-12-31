"""Bras D, Pcal et Pin. DERIVE de 6C par code\\b_deriver_modeles7.py : ne pas editer a la main.

Six substitutions sur modeles6c.py, et six seulement : le module commun (racine d'ecriture 7), le
bras Pin a lambda = 0, sa tete qui est celle de D, sa sortie qui est celle de D, les 25 colonnes de
contexte qui portent le prior, et la garde de VALIDATION. Tout le reste — encodeur, tete de D et de
Pcal, perte, horizons, optimiseur, planificateur, budget, taux, lot, selection d'epoque et reprise —
est celui de l'etape 5, au caractere pres, par l'intermediaire de 6C.
"""
from commun7 import *
import math, time, torch
from torch import nn
assert torch.cuda.is_available(), 'CUDA absent : arret'
import v3_core as core, v5_final as v5

DEV = v5.select_device('cuda')
# Windows (WDDM) laisse deborder en memoire systeme au lieu de refuser : les mesures deviennent du swap
# et aucune OutOfMemoryError n'est levee. On impose donc une limite dure a l'allocateur.
FRACTION = .82
torch.cuda.set_per_process_memory_fraction(FRACTION, 0)
BATCH = 2048; EPOCHS = 25; LR = None            # LR lu dans le verrou de 3B
LAM = {'D': 0., 'Pcal': .003, 'Pord': .003, 'Pin': 0.}   # Pin : couplage informatif, donc
#                                                          AUCUN terme physique dans la perte
BRAS = ('D', 'Pcal', 'Pin')                       # Pord n est pas un bras de l etape 7
DUR = (1, 3, 6, 12, 24)
K = core.K
# Taille de patch par contexte : 24 jetons, borne basse de la plage 24-64 demandee par le mandat.
# A 12 pas, patch 4 donne 3 jetons : hors plage, mais c'est l'encodeur de 3B/3C, qu'on veut reproduire.
PATCH = {12: 4, 48: 2, 288: 12, 2016: 84}
N_EVAL_DEV = 1550              # origines de DEV par sujet pour la selection d'epoque (voir rapport)


def jetons(nt): return nt // PATCH[nt]


def taux():
    return float(verrou_3b('TAUX_LOCK')['taux'])


def attention(w):
    return nn.TransformerEncoderLayer(w, 2, dim_feedforward=2 * w, dropout=0., activation='gelu',
                                      batch_first=True, norm_first=False)


class Encodeur(nn.Module):
    """Crossformer de A1, generalise au contexte nt et a la largeur w."""

    def __init__(s, nt, w, div=CANAUX):
        super().__init__()
        s.w = w; s.nt = nt; s.p = PATCH[nt]; s.nj = nt // s.p; s.div = div
        s.patch_start = nn.Linear(s.p, w)
        s.positions = nn.Parameter(torch.zeros(1, s.nj, w))
        s.core = attention(w); s.cross = attention(w)
        s.channel = nn.Parameter(torch.zeros(1, 1, div, w))
        s.average = nn.Linear(w * div, w)

    def forward(s, x):
        b, t, c = x.shape
        z = s.patch_start(x.transpose(1, 2).reshape(b * c, s.nj, s.p)) + s.positions
        vide = x[:, :, 1].reshape(b, s.nj, s.p).sum(-1) <= 0            # patch sans aucun glucose valide
        vide = vide[:, None].expand(-1, c, -1).clone(); vide[:, 3:] = False
        z = s.core(z, src_key_padding_mask=vide.reshape(b * c, s.nj))
        z = z.reshape(b, c, -1, s.w).transpose(1, 2) + s.channel
        z = s.cross(z.reshape(-1, c, s.w)).reshape(b, -1, c, s.w)
        return s.average(z[:, -1].reshape(b, -1))


class Reseau(nn.Module):
    def __init__(s, bras, nt, w, nc, A, rho):
        super().__init__(); s.bras = bras; s.nt = nt; s.enc = Encodeur(nt, w)
        tete_de_D = bras in ('D', 'Pin')           # Pin reprend la tete de D au caractere pres
        h = round((63 if tete_de_D else 48) * w / 24); n = 7 if tete_de_D else 24
        s.dec = nn.Sequential(nn.Linear(nc + w, h), nn.SiLU(), nn.Linear(h, n))
        s.register_buffer('A', A); s.register_buffer('rho', rho)

    def forward(s, x, c, prior, g0):
        a = torch.exp(1.2 * torch.tanh(s.dec(torch.cat([s.enc(x), c], 1))))
        if s.bras in ('D', 'Pin'):
            return g0[:, None] * a, None
        gp = torch.cat([prior[:, :1], prior[:, 1:] * a], 1)
        return (gp @ s.A + g0[:, None] * s.rho)[:, HK - 1], gp


def capteur():
    A, r = v5.sensor_matrix(K.tauC)
    return (torch.as_tensor(A, dtype=torch.float32, device=DEV),
            torch.as_tensor(r, dtype=torch.float32, device=DEV))


def pop(): return verrou_3b('PARAMETRES_POPULATION_LOCK')


def physique(z, u, gp0, th):
    """q (n,24,3) et prior (n,25), un theta PAR LIGNE. Identique a 3C.physique."""
    x = np.column_stack((gp0, z, gp0)).astype(float)
    L, R, Me = v5.quadrature_components(x, np.asarray(u, float), K)
    ki, km, ref, sg = (np.asarray(th[:, j:j + 1], float) for j in range(4))
    q = v5.coefficients((L, R, Me), (ki, km, ref), sg)
    return q, v5.prior_and_sensor(x, q, K.tauC)[0]


def contexte(c, tdd, p):
    """Identique a 3B/3C : le TDD passe et son statut sont fournis a TOUS les bras."""
    return np.column_stack((c, np.log(np.clip(np.where(np.isfinite(tdd), tdd, p['TDD_reference']), 1., None)
                                      / p['TDD_reference']), ~np.isfinite(tdd))).astype(np.float32)


def poids(pat):
    n = np.bincount(pat); w = 1 / n[pat]
    return (w / w.mean()).astype(np.float32)


def charge(part, q, ret=True):
    """Variables aux origines RETENUES (masque retenu.npy)."""
    garde_validation_7(part)
    a = np.load(D / part / f'{q}.npy', mmap_mode='r')
    if not ret:
        return np.array(a)
    return np.array(a[np.load(D / part / 'retenu.npy')])


def selection_dev(n_par_sujet=N_EVAL_DEV):
    """Sous-echantillon regulier de DEV, fixe, pour la selection d'epoque. DEV complet sert aux mesures
    rapportees. Evaluer DEV entier a chaque epoque couterait autant que l'entrainement lui-meme."""
    pat = charge('DEV', 'pat').astype(int); sel = []
    for p in np.unique(pat):
        i = np.flatnonzero(pat == p)
        sel.append(i if len(i) <= n_par_sujet else i[np.linspace(0, len(i) - 1, n_par_sujet).round().astype(int)])
    return np.concatenate(sel)


def normes():
    """Centre et echelle appris sur TRAIN hors DEV SEULEMENT, recette de 3B/3C."""
    f = S / 'NORMES.json'
    if f.exists():
        return lire(f)
    p = pop(); pat = charge('TRAIN', 'pat').astype(int); w = poids(pat).astype(float); w /= w.sum()
    ser = np.load(D / 'TRAIN' / 'serie.npy', mmap_mode='r')
    k = charge('TRAIN', 'k').astype(np.int64)
    g = np.stack([ser[k - j, 0] for j in range(11, -1, -1)], 1)      # fenetre de 12 pas, comme 3B
    m = float((w @ g).mean()); s = float(np.sqrt((w @ (g - m) ** 2).mean()))
    c = contexte(charge('TRAIN', 'c'), charge('TRAIN', 'tdd'), p)
    mu = w @ c; sd = np.sqrt(w @ (c - mu) ** 2).clip(.05)
    y = charge('TRAIN', 'y'); g0 = charge('TRAIN', 'g0')[:, None]
    e = np.sqrt(w @ (y - g0) ** 2)
    ecrire(f, dict(centre=m, echelle=s, ctx_mu=mu.tolist(), ctx_sd=sd.tolist(), echelle_horizon=e.tolist(),
                   source='TRAIN hors DEV, origines retenues'))
    return lire(f)


class Jeu:
    """Serie complete sur GPU ; chaque origine n'est qu'une position. q seulement si demande."""

    def __init__(s, part, nt, avec_q=False, sel=None, serie_gpu=True, bras='Pcal'):
        garde_validation_7(part)
        p = pop(); N = normes()
        t = lambda a, d=torch.float32: torch.as_tensor(np.ascontiguousarray(a), dtype=d, device=DEV)
        ch = lambda q: charge(part, q) if sel is None else charge(part, q)[sel]
        s.nt = nt; s.centre = N['centre']; s.echelle = N['echelle']
        ser = np.load(D / part / 'serie.npy', mmap_mode='r')
        s.serie = t(np.array(ser)) if serie_gpu else torch.as_tensor(np.array(ser)).pin_memory()
        s.serie_gpu = serie_gpu
        s.k = t(ch('k').astype(np.int64), torch.long)
        tdd = ch('tdd')
        s.c = t((contexte(ch('c'), tdd, p) - np.array(N['ctx_mu'], np.float32))
                / np.array(N['ctx_sd'], np.float32))
        s.y = t(ch('y')); s.g0 = t(ch('g0'))
        z, u, gp0 = ch('z'), ch('u'), ch('gp0')
        s.pat = ch('pat').astype(int); s.n = len(s.pat); s.w = t(poids(s.pat))
        th = np.load(theta(bras, part))[s.pat]      # 3C pour D et Pcal, 6B r=100 pour Pord
        s.q = torch.empty((s.n, 24, 3), device=DEV) if avec_q else None
        s.prior = torch.empty((s.n, 25), device=DEV)
        for a in range(0, s.n, 100000):
            j = slice(a, a + 100000)
            q, b = physique(z[j], u[j], gp0[j], th[j])
            s.prior[j] = t(b)
            if avec_q:
                s.q[j] = t(q)
        assert bool((s.prior > 0).all() & torch.isfinite(s.prior).all())
        if bras == 'Pin':
            # COUPLAGE INFORMATIF : le prior n entre que par le contexte scalaire. 24 mouvements
            # du prior nu dans l espace capteur, (prior @ A + g0*rho)_j - g0 pour j = 1..24, plus
            # gp0 - g0, le seul des huit etats a l origine qui n entrait pas deja. Normalisation
            # par NORMES_PIN.json, apprise sur TRAIN seulement avant tout entrainement.
            Ac, rc = capteur()
            nu = s.prior @ Ac + s.g0[:, None] * rc
            brut = torch.cat([nu - s.g0[:, None], (t(gp0) - s.g0)[:, None]], 1)
            NP = normes_pin()
            s.c = torch.cat([s.c, (brut - t(np.array(NP['mu'], np.float32)))
                             / t(np.array(NP['sd'], np.float32))], 1)
        s.ech = t(np.maximum(.25, np.array(N['echelle_horizon'])[[0, 2, 3, 4, 6]]))
        s.set_nt(nt)

    def set_nt(s, nt):
        """La serie et les index ne dependent pas du contexte : seule la fenetre prelevee change."""
        s.nt = nt
        s.decal = torch.arange(-nt + 1, 1, device=DEV, dtype=torch.long)

    def x(s, i):
        """Fenetre (b, nt, 6) prelevee dans la serie ; canal 0 normalise et mis a zero sur les trous."""
        idx = s.k[i][:, None] + s.decal
        v = s.serie[idx] if s.serie_gpu else s.serie[idx.cpu()].to(DEV, non_blocking=True)
        v = v.clone()
        v[:, :, 0] = (v[:, :, 0] - s.centre) / s.echelle * v[:, :, 1]
        return v

    def base(s, bras, i):
        return s.prior[i]


WT = torch.as_tensor(WA / WA.sum(), dtype=torch.float32, device=DEV)


def perte(J, net, i, lam):
    y, gp = net(J.x(i), J.c[i], J.base(net.bras, i), J.g0[i])
    t = J.y[i]; w = J.w[i]; e = ((y - t) / t.clamp_min(2.2)).abs()
    obs = (w * (torch.where(e < .15, e.square() / .30, e - .075) @ WT)).mean()
    if lam == 0:
        return obs, torch.zeros((), device=DEV)
    return obs, (w * (v5.integral_defect(gp, J.q[i], list(DUR)) / J.ech.square()).mean(1)).mean()


@torch.no_grad()
def prevoir(J, net, pas=4096):
    net.eval(); r = []
    for a in range(0, J.n, pas):
        i = torch.arange(a, min(a + pas, J.n), device=DEV)
        r.append(net(J.x(i), J.c[i], J.base(net.bras, i), J.g0[i])[0])
    y = torch.cat(r)
    assert bool(torch.isfinite(y).all() & (y > 0).all())
    return y


def mard_patient(J, y):
    e = ((y - J.y).abs() / J.y).double()
    p = torch.as_tensor(J.pat, dtype=torch.long, device=DEV); k = int(p.max()) + 1
    return (100 * torch.zeros((k, 7), dtype=torch.double, device=DEV).index_add_(0, p, e)
            / torch.bincount(p, minlength=k).clamp_min(1)[:, None]).cpu().numpy()


def poids_sha(sd):
    h = hashlib.sha256()
    [h.update(v.detach().cpu().contiguous().numpy().tobytes()) for v in sd.values()]
    return h.hexdigest()


def creer(bras, nt, w, seed, nc):
    v5.seed_all(seed)
    return Reseau(bras, nt, w, nc, *capteur()).to(DEV)


def dim_contexte():
    """Nombre de colonnes du contexte scalaire, apres contexte() : 21 de b_origines + 2 de TDD."""
    p = pop(); a = np.load(D / 'DEV' / 'c.npy', mmap_mode='r')[:2]
    return contexte(np.array(a), np.load(D / 'DEV' / 'tdd.npy', mmap_mode='r')[:2], p).shape[1]


def nb_parametres(bras, nt, w, nc=None):
    v5.seed_all(0)
    nc = dim_contexte() if nc is None else nc
    return sum(v.numel() for v in Reseau(bras, nt, w, nc, *capteur()).parameters())


def entrainer(J, E, bras, nt, w, seed, lr, rd, stop=None, epochs=EPOCHS, batch=BATCH):
    """AdamW, cosinus, meilleure epoque sur DEV (MARD 60/90/120, poids egal par sujet). Reprise par epoque."""
    rd.mkdir(parents=True, exist_ok=True)
    net = creer(bras, nt, w, seed, J.c.shape[1]); init = poids_sha(net.state_dict())
    ide = dict(bras=bras, nt=nt, w=w, seed=seed, lr=lr, init=init, batch=batch, epochs=epochs, n=J.n)
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4)
    nb = math.ceil(J.n / batch); hist = []; e0 = 0; best = None
    f = rd / 'reprise.pt'; sec = 0.; bs = float('inf'); be = 0
    if f.exists():
        assert (rd / 'reprise.sha256').read_text() == sha(f), 'point de reprise corrompu'
        k = torch.load(f, map_location='cpu', weights_only=False)
        assert k['ide'] == ide, 'reprise d une autre configuration'
        net.load_state_dict(k['net']); opt.load_state_dict(k['opt'])
        hist, e0, sec, best, bs, be = k['hist'], k['ep'], k['sec'], k['best'], k['bs'], k['be']
    pas = e0 * nb
    for ep in range(e0 + 1, (stop or epochs) + 1):
        t0 = time.perf_counter(); net.train()
        o = torch.as_tensor(np.random.default_rng(seed + ep * 23171).permutation(J.n), device=DEV)
        tot = torch.zeros(2, device=DEV)
        for a in range(0, J.n, batch):
            i = o[a:a + batch]
            for g in opt.param_groups:
                g['lr'] = 1e-5 + .5 * (lr - 1e-5) * (1 + math.cos(math.pi * pas / (nb * epochs - 1)))
            opt.zero_grad(set_to_none=True)
            ob, ph = perte(J, net, i, LAM[bras])
            (ob + LAM[bras] * ph).backward()
            nn.utils.clip_grad_norm_(net.parameters(), 5., error_if_nonfinite=True)
            opt.step(); pas += 1
            tot += torch.stack((ob.detach(), ph.detach())) * len(i) / J.n
        m = mard_patient(E, prevoir(E, net)).mean(0); sc = float(m[4:].mean())
        torch.cuda.synchronize(); sec += time.perf_counter() - t0
        hist.append(dict(epoque=ep, obs=float(tot[0]), phys=float(tot[1]), DEV=m.round(4).tolist(),
                         DEV_long=sc, sec=sec))
        if sc < bs:
            bs, be, best = sc, ep, {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
        tmp = rd / 'reprise.tmp'
        torch.save(dict(ide=ide, net=net.state_dict(), opt=opt.state_dict(), hist=hist, ep=ep, sec=sec,
                        best=best, bs=bs, be=be), tmp)
        tmp.replace(f); (rd / 'reprise.sha256').write_text(sha(f))
    if len(hist) == epochs and not (rd / 'fini.json').exists():
        torch.save(best, rd / 'meilleur.pt')
        ecrire(rd / 'fini.json', dict(**ide, parametres=sum(v.numel() for v in net.parameters()),
                                      meilleure_epoque=be, DEV_long=bs, secondes=sec,
                                      sha_meilleur=sha(rd / 'meilleur.pt'),
                                      final=poids_sha(net.state_dict()), hist=hist))
    return net, hist
