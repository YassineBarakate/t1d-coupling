import os
for key,val in {"MKL_THREADING_LAYER":"SEQUENTIAL","CUBLAS_WORKSPACE_CONFIG":":4096:8","OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1"}.items():
    os.environ.setdefault(key,val)
import sys, time, json, hashlib, gzip, shutil
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import t1d_framework as f
ROOT=Path(os.getenv("T1D_FINAL_ROOT",Path(__file__).resolve().parents[1]))
R=ROOT/"results"
P1=ROOT/"P1"
H=np.array([5,10,15,30,60,90,120])
SEEDS=[149,263,397,503,619,733,853,977,1093,1229]
METHODS=["differential","fixed","progressive","adaptive"]
def digest(path):
    with open(path,"rb") as h:return hashlib.file_digest(h,"sha256").hexdigest()
def key(*values):
    return hashlib.sha256(json.dumps(values,sort_keys=True,default=str).encode()).hexdigest()
def meta(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data,indent=2,default=lambda v:v.item() if isinstance(v,np.generic) else v.tolist() if isinstance(v,np.ndarray) else str(v),allow_nan=False),encoding="utf8")
    tmp.replace(path)
def read(path):return json.loads(Path(path).read_text(encoding="utf8"))
def journal(stage,**kw):
    row=dict(stage=stage,utc=pd.Timestamp.now(tz="UTC").isoformat(),**kw)
    R.mkdir(exist_ok=True,parents=True)
    with open(R/"progress.jsonl","a",encoding="utf8") as log: log.write(json.dumps(row,default=str)+"\n")
    print(json.dumps(row,default=str),flush=True)
def saved_npz(path,**arr):
    path=Path(path); path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix(".partial.npz");np.savez_compressed(tmp,**arr);tmp.replace(path)
def load_data():
    assert digest(P1/"origin_registry_5min.csv.gz")==read(P1/"holdout_registry.json")["file_sha256"]
    patients,_=f.audit_archive(f.DEFAULT_DATA,R/"data_provenance")
    return patients
def root_tiles(p):
    z=f.cascade(p)
    eligible=set(f.make_episodes(p,z)["starts"].tolist())
    starts=[s for s in sorted(eligible) if (s-1440)%720==0 and s+360 in eligible]
    assert len(starts)>1
    return np.array(starts,dtype=int)
def episode(p,z,starts,L,unique=False):
    t=starts[:,None]+np.arange(0,L+1,5)
    mask=p["valid"][t//5].copy()
    if unique:
        _,ix=np.unique(t[mask],return_index=True)
        base=np.flatnonzero(mask); mask[:]=False;mask.flat[base[ix]]=True
    y=np.nan_to_num(p["y"][t//5])
    return dict(pid=p["pid"],L=L,starts=starts,Z=z[starts[:,None]+np.arange(L+1)],y=y,mask=mask,scale=max(2.,np.std(p["y"][np.unique(t[mask])//5])))
def starts_for(tiles,L,overlap=False):
    return np.unique(np.concatenate([np.arange(t,t+720-L+1,L//2 if overlap else L) for t in tiles]))
def val_ep(p,z):
    a,b=p["cuts"]
    s=np.arange(int(np.ceil(a/360))*360,int(b)-360+1,360,dtype=int)
    s=np.array([t for t in s if p["valid"][t//5:(t+360)//5+1].mean()>=.8 and not p["unreliable"][t:t+361].any() and p["valid"][t//5:t//5+7].sum()>=4])
    assert len(s)
    return episode(p,z,s,360)
def val_inverse(ep,theta):
    # Estimate IC on first 30 minutes, score later CGM recorded within the validation block.
    mask=ep["mask"].copy(); mask[:,7:]=False
    pr,_=f.profiled_episode_predictions(np.asarray(theta),ep["Z"],ep["y"],mask,f.K.SG,f.K.tauG,f.K.tauC)
    valid=ep["mask"].copy();valid[:,:7]=False
    return np.sqrt(np.mean((pr[valid]-ep["y"][valid])**2))
def registry(pid):
    d=pd.read_csv(P1/"origin_registry_5min.csv.gz",dtype={"pid":str})
    return d[d.pid.eq(pid)].reset_index(drop=True)

