"""Read-only V3/G1/G2 integration and G3 protocol."""
import os,sys,time,json,hashlib
from pathlib import Path

CODE=Path(__file__).resolve().parent
ROOT=Path(os.environ.get("T1D_G3_ROOT",CODE.parent)).resolve()
WS=Path(os.environ.get("T1D_G3_WORKSPACE",ROOT.parents[1])).resolve()
G2=Path(os.environ.get("T1D_G2_ROOT",WS/"outputs/T1D_V4_G2")).resolve()
os.environ.update(T1D_G2_ROOT=str(G2),OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG",":4096:8")
sys.path.insert(1,str(G2/"code"))
import g2 as prev
from g2 import f,G1,V2,V3,REGISTRY,RAW,REG_SHA,SEEDS,H,PIDS,STEPS,DEVICE,meta,saved_npz,digest,read,key,np,pd,torch
from data_g2 import Windows,parameters,tokenise
from verify_g2 import audit as g2_metrics
R=ROOT/"results"
C=ROOT/"checkpoints"
LOG=ROOT/"logs"
S=ROOT/"scratch"
DURS=(5,15,30,60,120)
BASE=dict(batch=768,width=16,lr=.001,patience=8,min_delta=.018,epochs=24,extension=36,
          screen_epochs=8,rounding="float32 predicted storage, input doubles retained for scoring",
          optimizer="AdamW; 1e-4 decay; clipping 5; plateau patience 4, factor .5, min 1e-5",
          patience_relief="extend only at epoch 24 when best among last four and score improved >= .10 across six epochs",
          scheduler="ReduceLROnPlateau", seed_selection=149)
PLAN=dict(
 scope="G3 development only; final ten-seed campaign not dispatched",A=PIDS,seeds=SEEDS,H=H,durations=DURS,
 raw=f.EXPECTED_SHA,registry=REG_SHA,cohortB="separate G2 CGM only; no G3 inverse",
 provenance="G2 windows, V3 cascade and exact affine sensor, linear positive Gp spline",
 physical="Gauss-Legendre quadrature split at registered event jumps, reduced X and R2, multiply each effective gain once",
 residual_scale="per patient TRAIN RMS observed change at duration, floor .25 mmol/L; inverse equivalent on contiguous TRAIN",
 training=BASE,matched="same initialization, decoder/capacity, anchor, TRAIN, objective observation, sequence, batch and seed; stop at common 24 epoch budget unless common extension rule across families",
 train_stop_rule="screen and confirm best by SELECT; matched confirmation extends all three arms if any remains active at epoch 24 by threshold; no per-arm early termination",
 classifier="TRAIN only labels; robust alternative uses common fixed multiplicative risk weights when selected",
 selection="SELECT first 60% of historical VAL origins, strict 120-min purge. Last 40% CAL for only prediction interval. H30/60/90/120 normalized score, short 5/10/15 margin .15 versus matched G2, RMSE <=1.15 times matching G2 and positivity; compare balanced PINN even if historical D retained",
 rolling="three expanding TRAIN folds with quantile cuts (0.42,0.58), (.58,.74), (.74,.90), purge 120min; reported separate",
 regimes="causal anchor<5 or past slope magnitude >.08 mmol/L/min; otherwise middle; optional anchor>10 ambient",
 stages={"fixed":[0.,.003,.03,.30,3.],"adaptive":["local","minimax","AL08","AL10","AL12","progressive","balance","quality"],
         "controls":["frozen_local","frozen_global","direct_ablation","risk_huber","history120","history1440","swap_C0","swap_C1"]},
 adaptive=dict(bounds=[.25,4.],mean=1.,projection="clip-shift exact bisection per duration and causal regime",
  local="EMA of robust residual; rank of current residual within duration and regime; quality variant uses causal input freshness",
  minimax="projected ascent of quadratic regularized objective; dual update once per complete epoch",
  AL="inequality group mean dimensionless square; 0.8/1/1.2 RMS times TRAIN fixed reference; rho=0.1; projected multipliers"),
 cost="predictive confirmations 288 plus pilots; two independent CUDA workers if numerical smoke and <4GB per worker; compact model after G2 measured plateau, 24/36 budget more than median G2 best",
 intervals="80/90/95%; marginal split residual from chronological CAL, signed empirical quantiles; daily bootstrap sensitivity; no iid guarantee",
 equivalent_residual_relative=.05,stress="causal past 30% feature masks at deterministic intervals; no target deletion; inverse 12 DOP853 scenarios",
 scoring="historical TEST once choices locked; paired common seeds, sign permutation n=4, conditional paired day bootstrap, Holm",
 synthetic="12 scenarios, gains [0.002-.043; .018-.08], weak and strong excitation, noise, missing meal, clock bias, kinetics; 3 common seeds; same support for methods",
 contrasts=[["SA","FIXED"],["FIXED","ZERO"],["SA","ZERO"],["SA","G2_D_SP"],["FIXED","G2_D_SP"],["ZERO","Ridge_ARX"]])

def setup():
    for x in (R,C,LOG,S,ROOT/"reports",ROOT/"figures",ROOT/"configs"):x.mkdir(exist_ok=True,parents=True)
    assert DEVICE.type=="cuda" and digest(RAW)==f.EXPECTED_SHA and digest(REGISTRY)==REG_SHA
def log(stage,**info):
    print(json.dumps(dict(stage=stage,utc=pd.Timestamp.now(tz="UTC").isoformat(),**info),default=str),flush=True)
def csv(path,rows):
    pd.DataFrame(rows).to_csv(path,index=False)
def code_shas(*names):
    return {n:digest(CODE/(n+".py")) for n in names}
def patients():
    return f.audit_archive(RAW,S/f"raw_{os.getpid()}")[0]
def quantfold(t):
    q=np.quantile(t,[.42,.58,.74,.90])
    return [(np.where(t+120<a)[0],np.where((t>=a)&(t+120<b))[0]) for a,b in zip(q[:-1],q[1:])]
def valparts(d):
    val=d.ind["val"]
    cut=d.t[val[int(.6*len(val))]]
    a=val[d.t[val]+120<cut];b=val[d.t[val]>=cut]
    assert d.t[a].max()+120<d.t[b].min()
    return a,b
