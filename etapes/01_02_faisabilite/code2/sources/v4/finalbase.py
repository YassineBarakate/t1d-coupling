"""Frozen G3 scientific dependencies. All new writes belong to the final workspace."""
import os,sys,time,json,hashlib
from pathlib import Path

CODE=Path(__file__).resolve().parent
ROOT=CODE.parent
WS=Path(os.environ.get("T1D_FINAL_WORKSPACE",ROOT.parents[1])).resolve()
G3=Path(os.environ.get("T1D_FINAL_G3",WS/"outputs/T1D_V4_G3")).resolve()
G2=Path(os.environ.get("T1D_G2_ROOT",WS/"outputs/T1D_V4_G2")).resolve()
os.environ.update(T1D_G3_ROOT=str(G3),T1D_G2_ROOT=str(G2),T1D_G3_WORKSPACE=str(WS),
                 MKL_NUM_THREADS="1",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG",":4096:8")
sys.path.insert(1,str(G3/"code"))
from g3 import f,G1,V2,V3,REGISTRY,RAW,REG_SHA,H,PIDS,DEVICE,meta,saved_npz,digest,read,key,np,pd,torch,DURS
from g3 import BASE as G3_BASE
from fit_g3 import Case,gradient,predict,error,observation
from direct_g3 import DirectCase
from train_g2 import atomic_torch

LOG=ROOT/"logs"
R=ROOT/"results"
C=ROOT/"checkpoints"
S=ROOT/"scratch"
SEEDS=(149,263,397,431,587,641,733,829,947,1019)
COMMON=SEEDS[:3]
ARMS=("ZERO","FIXED","DIRECT_MATCH")
PLATEAUS=(36,60,100,150,200)
RAW_SHA="f9725405a0761e4e6f51be7a0ea0a221e58afe8eda96ecedb213998cf382526c"
REGISTRY_SHA="b967d8230c2a03dc78a3299ab4d308aec9c91ae572298801c0ea935ac2a5f7e7"
PLAN=ROOT/"V4_FINAL_EXECUTION_PLAN.json"
PROTOCOL=ROOT/"V4_FINAL_PROTOCOL_LOCK.json"
SELECTION=ROOT/"V4_FINAL_SELECTION_LOCK.json"
CALIBRATION=ROOT/"V4_FINAL_CALIBRATION_LOCK.json"
PILOT=("PAT2",149,120)
POLICY=dict(rungs=PLATEAUS,min_delta=.018,best_recent_epochs=8,recent_LR_decrease_epochs=4,
      improvement="min(last 6 scores) < min(previous 6 scores)-0.018; strictly greater improvement than .018",
      continuation="extend all three when any arm triggers recent best, improvement, or scheduler LR drop",
      max_budget="classify each arm separately at 200; inactive arms below max only stop simultaneously",
      score="10 * mean(MARD_h / goal_h) on h>=30 for MH, own h for specialist",
      scheduler_order="save LR before and after each SELECT scheduler update, including rung last epoch",
      primary="minimum SELECT MARD with G2 guards per H or normalized long score for full MH",
      tie="within 1e-9 prefer DIRECT_MATCH then FIXED then ZERO",guard_MARD=.15,guard_RMSE_multiplier=1.15,
      chronology="entire frozen TRAIN and G3 SELECT/CAL with strict 120-min purge; CAL/TEST masked in fit",
      stats={"pairs":[["FIXED","ZERO"],["FIXED","DIRECT_MATCH"],["DIRECT_MATCH","Ridge_ARX"]],
             "holms":21,"block_days":[1,2],"patients":4},
      intervals={"levels":[.8,.9,.95],"quantile":"inverted_cdf of signed y-yhat","minimum_valid":30},
      visuals="typical origin nearest SELECT-median feature day or fixed 70th percentile; difficult origin first valid excursion >3.0 at 120 min for patient/h archive, descriptive")

def dirs():
    for p in (LOG,R,C,S,ROOT/"reports",ROOT/"figures",ROOT/"configs"):p.mkdir(exist_ok=True,parents=True)
    assert ROOT!=G3 and DEVICE.type=="cuda"
def log(stage,**info):
    print(json.dumps(dict(stage=stage,utc=pd.Timestamp.now(tz="UTC").isoformat(),**info),default=str),flush=True)
def rows(path,rs):
    tmp=path.with_suffix(".tmp")
    pd.DataFrame(rs).to_csv(tmp,index=False)
    tmp.replace(path)
def code_shas(*names):
    return {n:digest(CODE/(n+".py")) for n in names}
def patients():
    return f.audit_archive(RAW,S/f"raw_{os.getpid()}")[0]
def grid():
    return [(str(p),int(s),int(h)) for p in PIDS for h in (0,*H) for s in SEEDS]
def run_path(p,s,h,arm):
    return C/p/("MH" if not h else f"H{h}")/str(s)/arm
def trip_path(p,s,h):
    return run_path(p,s,h,ARMS[0]).parent/"triplet.json"
def make_case(p,h,arm,test=False):
    cfg=dict(cal="C2",history=30,h=h)
    cl=DirectCase if arm=="DIRECT_MATCH" else Case
    return cl(p,cfg,test=test)
def g3_model(case,arm):
    return case.model({"no_hard":False})
def aflag(hist,best_epoch):
    q=hist[-12:]
    return dict(recent_best=(len(hist)-best_epoch<8),improving=(min(x["score"] for x in q[:6])-min(x["score"] for x in q[6:])>.018),
       recent_lr_drop=any(x["lr_after"]<x["lr_before"] for x in hist[-4:]))
