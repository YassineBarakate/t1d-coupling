"""Causal multiscale integral PINN for four historical T1D-UOM time series."""
import os
os.environ.setdefault("MKL_THREADING_LAYER", "SEQUENTIAL")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

from dataclasses import asdict, replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional as F
from scipy.optimize import minimize

import v3_core as physical


ROOT = Path(os.environ.get("T1D_V5_FINAL_ROOT", Path(__file__).resolve().parent))
HORIZONS = (5, 10, 15, 30, 60, 90, 120)
HINDEX = np.array(HORIZONS) // 5 - 1
PATIENTS = ("PAT1", "PAT2", "PAT3", "PAT4")
SEEDS = (149, 263, 397)
DURATIONS = (1, 3, 6, 12, 24)
OBJECTIVES = (7., 7., 7., 7., 12., 12., 12.)
CONFIG = dict(horizons=HORIZONS, patients=PATIENTS, seeds=SEEDS, input_minutes=[60, 240, 1440],
              fit_fraction=.80, minimum_purge_min=120, width=32, attention_heads=4, dropout=.05,
              optimizer="AdamW", learning_rate=.001, weight_decay=.0001, batch=768, gradient_clip=5.,
              scheduler_patience=4, scheduler_factor=.5, min_lr=1e-5,
              physics_lambda=.003, horizon_weights=[1., 1., 1., 2., 2., 2., 2.], log_amplitude=1.2,
              huber_delta=.15, smooth_epsilon=.015, relative_floor=2.2, cpu_tolerance=.005,
              screening_epochs=36, loss_probe_epochs=6,
              epoch_rungs=[36, 60, 100, 150, 200, 240, 300, 360], initial_cap=240,
              checkpoint_interval=6, score_epsilon=.0005, progression_delta=.0018,
              conclusions_metric="100 * abs(predicted - observed) / observed",
              deployment_test="historical exploratory", cal="unused unless explicitly requested after lock")
ARMS = {
    "V5-A": {"name": "V5-A", "fusion": False, "physiology": "HUBER"},
    "V5-B": {"name": "V5-B", "fusion": True, "physiology": "HUBER"},
    "V5-C": {"name": "V5-C", "fusion": True, "physiology": "FREE_SG"},
}
TARGET_COUNTS = {"train": 40461, "select": 8067, "cal": 5440, "test": 13489}


def digest_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_read(path):
    return json.loads(path.read_bytes())


def json_save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def atomic_torch(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    torch.save(value, tmp)
    tmp.replace(path)


def atomic_npz(path, **arrays):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp.npz")
    np.savez_compressed(tmp, **arrays)
    tmp.replace(path)


def load_npz(path):
    with np.load(path, allow_pickle=False) as archive:
        return dict(archive)


def log(event, **kwargs):
    print(json.dumps(dict(event=event, utc=datetime.now(timezone.utc).isoformat(), **kwargs)), flush=True)


def select_device(preference=None):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    if hasattr(torch.backends, "mha"):
        torch.backends.mha.set_fastpath_enabled(False)
    device = torch.device(preference or ("cuda" if torch.cuda.is_available() else "cpu"))
    return device


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def hash_array(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def support_hash(support):
    h = hashlib.sha256()
    for key in ("t", "mask", "split"):
        h.update(np.ascontiguousarray(support[key]).tobytes())
    return h.hexdigest()


def history_hash(idx):
    return hashlib.sha256(json.dumps((idx.tolist(),), sort_keys=True, default=str).encode()).hexdigest()


def inner_split(support):
    t = support["t"]
    rows = np.flatnonzero(support["split"] == "train")
    cutoff = t[rows[int(CONFIG["fit_fraction"] * len(rows))]]
    fit = rows[t[rows] + CONFIG["minimum_purge_min"] < cutoff]
    validation = rows[t[rows] >= cutoff]
    assert len(fit) and len(validation) and t[fit].max() + 120 < t[validation].min()
    return fit, validation


def load_development(root, pid):
    paths = {k: f"inputs/development/{pid}_{k}.npz" for k in ("clinical", "support")}
    manifest = json_read(root / "inputs/INPUT_MANIFEST.json")
    for rel in paths.values():
        assert digest_file(root / rel) == manifest[rel]["sha256"], rel
    p, s = (load_npz(root / paths[k]) for k in ("clinical", "support"))
    s = dict(s, split=s["split"].astype("U6"))
    assert set(s["split"]) == {"train", "select"}
    verify_support(root, pid, p, s)
    return p, s


def verify_support(root, pid, p, s):
    t = s["t"]
    assert t.ndim == 1 and (np.diff(t) > 0).all() and (t % 5 == 0).all()
    assert s["y"].shape == s["mask"].shape == (len(t), 24)
    assert np.array_equal(s["anchor"], p["y"][t // 5].astype(s["anchor"].dtype))
    assert np.array_equal(s["mask"], p["valid"][t[:, None] // 5 + np.arange(1, 25)])
    np.testing.assert_allclose(s["y"], np.where(s["mask"], p["y"][t[:, None] // 5 + np.arange(1,25)], 0),
                               atol=2e-6, rtol=0)
    assert np.isfinite(s["y"][s["mask"]]).all() and (s["y"][s["mask"]] > 0).all()
    registry = pd.read_csv(root / "inputs/support_audit.csv", dtype={"pid": str}).set_index(["pid", "split"])
    for label in set(s["split"]):
        if label == "other":
            continue
        take = s["split"] == label
        spec = registry.loc[(pid, label)]
        tt = t[take]
        assert len(tt) == spec.origins and tt[0] == spec.start and tt[-1] == spec.end
        assert history_hash(tt) == spec.key
        assert s["mask"][take][:, HINDEX].sum(0).tolist() == json.loads(spec.valid_target_counts)


def data_normalization(p, s, rows):
    tmax = int(s["t"][rows].max())
    y = p["y"][:tmax // 5 + 1]
    good = p["valid"][:len(y)]
    e = s["y"][rows].astype(np.float32) - s["anchor"][rows, None].astype(np.float32)
    valid = s["mask"][rows]
    scale = np.sqrt(np.where(valid, e ** 2, 0).sum(0) / np.maximum(1, valid.sum(0))).clip(.08)
    return dict(center=float(y[good].mean()), scale=float(max(.3, y[good].std())),
                endpoint_scale=scale.tolist(), max_training_min=tmax)


def reference_parameters(root, pid, name):
    path = root / "inputs/calibration_estimates.csv"
    tab = pd.read_csv(path, dtype={"pid": str})
    row = tab[(tab.pid == pid) & (tab.variant == "C2")].iloc[0]
    kinetics = replace(physical.K, **{key: float(row[key]) for key in asdict(physical.K)})
    if name == "C2":
        theta = np.array([row.kappa_I, row.kappa_M, row.G_ref], dtype=np.float32).astype(float)
    elif name == "HUBER":
        theta = np.array(json_read(root/"inputs/huber.json")["gains"][pid]["HUBER"]["theta"])
    else:
        free = json_read(root/"inputs/free_sg.json")[pid]
        theta = np.array([free[k] for k in ("kappa_I", "kappa_M", "G_ref")])
        kinetics = replace(physical.K, SG=free["S_G"])
    return theta, kinetics


def initial_states(p, t, kin):
    idx = t // 5
    g = p["y"][idx]
    back = p["y"][idx[:, None] + np.array([-3,-2,-1,0])]
    slope = back @ np.array([-.06,-.02,.02,.06])
    gp = np.clip(g + physical.K.tauC * slope, .1, 30.)
    gp = np.where(np.isfinite(gp), gp, np.maximum(.1, g))
    return np.column_stack((gp, physical.cascade(p, kin)[t], g))


def quadrature_components(state, basal, kin):
    """GL5 coefficients for the two affine basis functions, and mean meal forcing."""
    nodes, weights = np.polynomial.legendre.leggauss(5)
    powers = np.array([np.linalg.matrix_power(physical.operators(kin, 5)[0], i) for i in range(24)])
    drive = physical.operators(kin, 5)[1]
    accumulated = np.r_[np.zeros((1,6)), np.cumsum(powers[:-1] @ drive, axis=0)]
    upstream = np.einsum("ni,tji->ntj", state[:,1:7], powers) + basal[:,None,None] * accumulated
    left, right, meal = (np.zeros(upstream.shape[:2]) for _ in range(3))
    for point, weight in zip((nodes + 1) * 2.5, weights * 2.5):
        m, b = physical.operators(kin, point)
        x = upstream @ m[3] + basal[:,None] * b[3]
        q = upstream @ m[5] + basal[:,None] * b[5]
        left += weight * x * (1 - point / 5)
        right += weight * x * point / 5
        meal += weight * q / kin.tauG
    return left, right, meal


def coefficients(components, theta, sg):
    left, right, meal = components
    ki, km, ref = theta
    return np.stack((2.5*sg+ki*left, 2.5*sg+ki*right, 5*sg*ref+km*meal), axis=-1)


def prior_and_sensor(state, q, tau):
    """Exact nominal legacy plasma step and analytic piecewise-affine sensor."""
    rate = q[..., :2].sum(-1)
    src = q[..., 2]
    prior = np.empty((len(rate), 25), dtype=np.float64)
    prior[:,0] = state[:,0]
    for j in range(24):
        prior[:,j+1] = np.exp(-rate[:,j])*prior[:,j] - np.expm1(-rate[:,j])*src[:,j]/rate[:,j]
    A, rho = sensor_matrix(tau)
    return prior, prior @ A + state[:,7,None]*rho


def sensor_matrix(tau):
    A = np.zeros((25,24), dtype=np.float64)
    rho = np.exp(-5/tau)
    c = 1 - tau*(-np.expm1(-5/tau))/5
    for j in range(24):
        if j:
            A[:,j] = rho*A[:,j-1]
        A[j,j] += 1-rho-c
        A[j+1,j] += c
    return A, rho ** np.arange(1,25)


def calibration_fit(root, pid, p, s, rows, name):
    """Chronological inner-fit calibration with declared neutral starts."""
    _, kin = reference_parameters(root, pid, "C2")
    if name == "FREE_SG":
        kin = physical.K
    rows = rows[s["t"][rows] % 30 == 0]
    t = s["t"][rows]
    states = initial_states(p, t, kin)
    terms = quadrature_components(states, p["u"][t], kin)
    y, mask = s["y"][rows][:,HINDEX], s["mask"][rows][:,HINDEX]
    neutral = np.log([.01,.03,8.,kin.SG])
    n = 4 if name == "FREE_SG" else 3
    bounds = np.log([[.0001,1.],[.0001,.3],[2.,60.],[.002,.04]])

    def objective(w):
        x = neutral.copy()
        x[:n] = w
        values = np.exp(x)
        _, obs = prior_and_sensor(states, coefficients(terms, values[:3], values[3]), kin.tauC)
        e = np.abs((obs[:,HINDEX]-y)/np.maximum(y,2.2))
        loss = np.where(e < .15, e**2/.30, e-.075)
        return float((np.where(mask,loss,0).sum(0)/mask.sum(0)).mean() + 5e-5*np.mean((w-neutral[:n])**2))

    rng = np.random.default_rng(149)
    fits = []
    for k in range(4):
        start = neutral[:n] if k == 0 else np.clip(neutral[:n]+rng.normal(0,.55,n), *bounds[:n].T)
        f = minimize(objective, start, bounds=bounds[:n], method="L-BFGS-B", options={"maxiter":100})
        fits.append(f)
    best = min(fits, key=lambda r:r.fun)
    values = neutral.copy()
    values[:n] = best.x
    values = np.exp(values)
    return dict(theta=values[:3].tolist(), kinetics=asdict(replace(kin, SG=values[3])), n_origins=len(rows),
                last_origin=int(t.max()), objective=float(best.fun),
                attempts=[dict(objective=float(f.fun), success=bool(f.success), nfev=int(f.nfev)) for f in fits])


def moments(y, valid, i, n):
    axis = np.arange(len(y),dtype=float)*5
    values = np.where(valid,y,0.)
    observed = cumulative_windows(valid,i,n)
    count = observed.clip(1)
    mean = cumulative_windows(values,i,n)/count
    sd = np.sqrt(np.maximum(0.,cumulative_windows(values**2,i,n)/count-mean**2))
    time_sum = cumulative_windows(axis*valid,i,n)
    variance = cumulative_windows(axis**2*valid,i,n)-time_sum**2/count
    cov = cumulative_windows(axis*values,i,n)-time_sum*mean
    slope = np.where(observed>=2,cov/np.maximum(1.,variance),0.)
    return mean, sd, slope, observed/n


def cumulative_windows(v, ends, length):
    c = np.r_[0., np.cumsum(v, dtype=float)]
    return c[ends+1]-c[(ends-length+1).clip(min=0)]


def features(p, t, state, center, scale):
    """Every prefix stops at the origin, including the event freshness indicators."""
    y, valid = p["y"], p["valid"]
    slots = t[:,None] - np.arange(55,-1,-5)
    i = slots // 5
    ok = valid[i]
    gly = np.where(ok, (y[i]-center)/scale, 0.)
    previous_ok = valid[(i-1).clip(min=0)] & (i > 0)
    delta = np.where(ok & previous_ok, (y[i]-y[(i-1).clip(min=0)])/scale, 0.)
    recent = np.stack((gly, ok, delta, p["u"][slots]*60,
                       np.log1p(cumulative_windows(p["B"],slots,5)),
                       np.log1p(cumulative_windows(p["D"],slots,5))/3.), axis=-1)
    mid = []
    long = []
    for length, dest in ((60,mid),(120,mid),(240,mid),(480,long),(720,long),(1440,long)):
        mu, sd, slope, coverage = moments(y,valid,t//5,length//5)
        dest.extend((np.where(coverage>0,(mu-center)/scale,0.), sd/scale, slope*60/scale, coverage,
                     np.log1p(cumulative_windows(p["B"],t,length)), np.log1p(cumulative_windows(p["D"],t,length))/3.,
                     cumulative_windows(p["u"],t,length)*60/length, np.minimum(t+1,length)/length))
    clock = 2*np.pi*(p["start_hour"]*60+t)/1440
    ages = []
    for name in ("B","D"):
        dose = p[name]
        last = np.maximum.accumulate(np.where(dose>0,np.arange(len(dose)),-1))[t]
        ages.extend((np.where(last>=0,np.minimum(t-last,1440)/1440,1.), last>=0))
    hidden = state[:,1:7]
    long.extend((np.sin(clock), np.cos(clock), *ages, *np.log1p(hidden).T))
    context = np.column_stack((*mid,*long))
    assert np.isfinite(recent).all() and np.isfinite(context).all()
    return recent.astype(np.float32), context


class TemporalAttention(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.n1 = nn.LayerNorm(width)
        self.n2 = nn.LayerNorm(width)
        self.qkv = nn.Linear(width, width*3)
        self.project = nn.Linear(width, width)
        self.ff = nn.Sequential(nn.Linear(width, 2*width), nn.SiLU(), nn.Dropout(CONFIG["dropout"]),
                                nn.Linear(2*width,width))

    def forward(self, x):
        b,t,w = x.shape
        nh = CONFIG["attention_heads"]
        q,k,v = self.qkv(self.n1(x)).reshape(b,t,3,nh,w//nh).permute(2,0,3,1,4).unbind()
        y = torch.softmax((q @ k.transpose(-1,-2))*(w//nh)**-.5, dim=-1) @ v
        z = x + self.project(y.transpose(1,2).reshape(b,t,w))
        return z + self.ff(self.n2(z))


class CompactCrossformer(nn.Module):
    """Three 20-min patches, then across-variable attention as in compact G2."""
    def __init__(self, width):
        super().__init__()
        self.width = width
        self.patch = nn.Linear(4,width)
        self.temporal = TemporalAttention(width)
        self.channel = TemporalAttention(width)
        self.position = nn.Parameter(torch.zeros(1,3,width))
        self.variables = nn.Parameter(torch.zeros(1,6,width))
        self.compress = nn.Linear(6*width,width)

    def forward(self, x):
        b = len(x)
        z = self.patch(x.transpose(1,2).reshape(b*6,3,4)) + self.position
        z = self.temporal(z)[:,-1].reshape(b,6,self.width)
        return self.compress(self.channel(z+self.variables).reshape(b,-1))


class IntegralPINN(nn.Module):
    def __init__(self, spec, context_dim):
        super().__init__()
        width = CONFIG["width"]
        self.encoder = CompactCrossformer(width)
        self.mid = nn.Sequential(nn.Linear(24,width), nn.LayerNorm(width), nn.SiLU())
        self.long = nn.Sequential(nn.Linear(context_dim-24,width), nn.LayerNorm(width), nn.SiLU())
        self.trunk = nn.Sequential(nn.Linear(3*width,2*width), nn.LayerNorm(2*width), nn.SiLU(),
                                   nn.Dropout(CONFIG["dropout"]), nn.Linear(2*width,width), nn.SiLU())
        self.physical = nn.Linear(width,24)
        self.fusion = spec["fusion"]
        if self.fusion:
            self.direct = nn.Linear(width,24)
            self.gate = nn.Linear(width,24)
            nn.init.constant_(self.gate.bias, 1.)
        nn.init.normal_(self.physical.weight, std=.01)
        nn.init.zeros_(self.physical.bias)

    def forward(self, x, context, prior, sensor0, A, rho):
        z = self.trunk(torch.cat((self.encoder(x), self.mid(context[:,:24]),self.long(context[:,24:])), dim=1))
        amplitude = CONFIG["log_amplitude"]
        gp_phys = prior[:,1:] * torch.exp(amplitude*torch.tanh(self.physical(z)))
        if self.fusion:
            gp_direct = prior[:,0:1] * torch.exp(amplitude*torch.tanh(self.direct(z)))
            alpha = torch.sigmoid(self.gate(z))
            future = alpha*gp_phys+(1-alpha)*gp_direct
        else:
            alpha = torch.ones_like(gp_phys)
            future = gp_phys
        gp = torch.cat((prior[:,0:1],future), dim=1)
        return gp @ A + sensor0[:,None]*rho, gp, alpha


def integral_defect(gp, q, widths):
    left,right,source = q.unbind(-1)
    a,b = gp[:,:-1], gp[:,1:]
    r = b-a+left*a+right*b-source
    initial = torch.zeros_like(r[:,:1])
    sums = torch.cat((initial,r.cumsum(1)), dim=1)
    return torch.stack([(sums[:,w:]-sums[:,:-w]).square().mean(1) for w in widths], dim=1)


class Dataset:
    def __init__(self, root, pid, p, s, parameters, norm=None, device="cpu"):
        self.s = s
        self.t = s["t"]
        self.device = device
        self.fit, self.validation = inner_split(s)
        self.reg_norm = data_normalization(p,s,np.flatnonzero(s["split"]=="train"))
        self.norm = data_normalization(p,s,self.fit) if norm is None else norm.copy()
        self.parameters = parameters
        kin = physical.Kinetics(**parameters["kinetics"])
        state = initial_states(p,self.t,kin)
        u = p["u"][self.t]
        prior_q = coefficients(quadrature_components(state,u,kin), np.asarray(parameters["theta"]), kin.SG)
        self.q_native = self.tensor(prior_q)
        if parameters.get("name") != "C2":
            c2_theta,c2 = reference_parameters(root,pid,"C2")
            q = coefficients(quadrature_components(initial_states(p,self.t,c2),u,c2),c2_theta,c2.SG)
        else:
            q = prior_q
        self.q_common = self.tensor(q)
        # Preserve the original analytic sensor discretization for both branches.
        prior, baseline = prior_and_sensor(state, prior_q, kin.tauC)
        self.baseline = baseline
        self.prior = self.tensor(prior)
        self.anchor = self.tensor(s["anchor"])
        self.y = self.tensor(s["y"])
        self.mask = torch.as_tensor(s["mask"],device=device)
        A,rho = sensor_matrix(kin.tauC)
        self.A, self.rho = self.tensor(A), self.tensor(rho)
        x,c = features(p,self.t,state,self.norm["center"],self.norm["scale"])
        if "context_mean" not in self.norm:
            assert norm is None
            self.norm["context_mean"] = c[self.fit].mean(0).tolist()
            self.norm["context_scale"] = np.maximum(.05,c[self.fit].std(0)).tolist()
        self.x = self.tensor(x)
        self.context = self.tensor((c-np.asarray(self.norm["context_mean"]))/np.asarray(self.norm["context_scale"]))
        assert np.isfinite(prior).all() and (prior>0).all()

    def tensor(self, value):
        return torch.as_tensor(value, dtype=torch.float32, device=self.device)

    def forward(self, model, rows, h):
        yp,gp,gate = model(self.x[rows],self.context[rows],self.prior[rows],self.anchor[rows],self.A,self.rho)
        j = HINDEX if h == 0 else [h//5-1]
        return yp[:,j], gp, gate


def loss_function(d, prediction, gp, rows, h, kind, lam):
    j = HINDEX if not h else [h//5-1]
    keep = d.mask[rows][:,j]
    y = d.y[rows][:,j]
    e = torch.abs((prediction-y)/y.clamp_min(CONFIG["relative_floor"]))
    if kind == "huber":
        point = torch.where(e<.15,e.square()/.30,e-.075)
    else:
        point = torch.sqrt(e.square()+CONFIG["smooth_epsilon"]**2)-CONFIG["smooth_epsilon"]
    weights = d.tensor(CONFIG["horizon_weights"] if not h else [1.])
    obs = (weights*(point*keep).sum(0)/keep.sum(0).clamp_min(1)).sum()/weights.sum()
    stop = h//5 if h else 24
    widths = [w for w in DURATIONS if w<=stop]
    norm = d.tensor(np.maximum(.25,np.asarray(d.norm["endpoint_scale"])[np.array(widths)-1]))
    raw = integral_defect(gp[:,:stop+1], d.q_native[rows,:stop], widths)
    phy = (raw/norm.square()).mean()
    return obs+lam*phy, obs, phy


@torch.no_grad()
def infer(d, model, rows, h, detailed=False, batch=768):
    model.eval()
    output = []
    for start in range(0,len(rows),batch):
        idx = rows[start:start+batch]
        y,g,a = d.forward(model,idx,h)
        if detailed:
            stop = h//5 or 24
            widths = tuple(w for w in DURATIONS if w<=stop)
            common = integral_defect(g[:,:stop+1],d.q_common[idx,:stop],widths)
            native = integral_defect(g[:,:stop+1],d.q_native[idx,:stop],widths)
            output.append([v.cpu().numpy() for v in (y,g,a,common,native)])
        else:
            output.append([y.cpu().numpy()])
    return tuple(np.concatenate(parts) for parts in zip(*output))


def mard_by_horizon(observed, mask, predicted):
    assert observed.shape==mask.shape==predicted.shape
    error = np.divide(np.abs(predicted.astype(float)-observed),observed,
                      out=np.zeros_like(observed,dtype=float),where=mask)
    assert np.all(mask.sum(0)>0)
    return 100*np.sum(error,0)/mask.sum(0)
