
"""Local V4 group-1 paths and frozen, read-only V3 dependencies."""
import os
import sys
import time
import json
import hashlib
from pathlib import Path

CODE=Path(__file__).resolve().parent
ROOT=Path(os.environ.get("T1D_G1_ROOT",CODE.parent)).resolve()
WORKSPACE=ROOT.parents[1]
V3=Path(os.environ.get("T1D_V3_ROOT",WORKSPACE/"outputs/V3_FINAL")).resolve()
V2=Path(os.environ.get("T1D_V2_ROOT",V3.parent/"V2_FINAL")).resolve()
os.environ.update(T1D_V3_ROOT=str(V3),T1D_V2_ROOT=str(V2),MKL_THREADING_LAYER="SEQUENTIAL",
                  OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG",":4096:8")
sys.path.insert(1,str(V3/"code"))
import numpy as np
import pandas as pd
import torch
from setup_v3 import f, saved_npz, meta, read, digest, key, H
from forecast import Data, D

RAW=Path(os.environ.get("T1D_G1_RAW",f.DEFAULT_DATA))
KIT=ROOT/"kit"
R=ROOT/"results"
L=ROOT/"logs"
SEEDS=(149,263,397)
STARTS=(149,263,397,503,619,733,853,977,1093,1229)
PIDS=tuple(f.COHORT)
REGISTRY=V2/"P1/origin_registry_5min.csv.gz"
REG_SHA="b967d8230c2a03dc78a3299ab4d308aec9c91ae572298801c0ea935ac2a5f7e7"
PLAN=dict(group=1,horizons=H.tolist(),seeds=SEEDS,inverse_starts=STARTS,registry_sha256=REG_SHA,
          selected_reference="V3_MH frozen exact checkpoint seeds 149,263,397",
          primary_contrasts=[["E4","E0"],["E5","E0"],["E6","E6_no_distill"],
                             ["C2","C1"],["C3","C1"],["C4","C1"],["E0","Ridge_ARX"]],
          statistical_unit="participant, paired day clusters, 600 resamples; exact sign flip and Holm across primary horizon contrasts",
          information=["known past at origin","recorded future inputs only in Oracle","retrospective inverse"],
          E5=dict(steps=120,neighbors=48,draws=32,mc_check=[8,16,32],typical="mean input path",
                  point="median",analogue_pool="TRAIN reliable future journal; TRAIN gets only analogues ending before origin",
                  interval="empirical scenarios with validation-only additive absolute-error calibration"),
          E6=dict(hidden=32,epochs=16,batch=768,lr=.001,alpha=.35,prediction="anchor E0 plus residual",
                  patience=4,validation="macro normalized MSE at seven horizons",seeds=SEEDS),
          calibration=dict(factors=[.8,1.,1.2],tune_one="best common relative validation retrospective RMSE; >=1% improvement else nominal",
                           coupled_pool=[.02,.1,.5],kinetic_names=["SG","p2","ke","tauI","tauG","tauC"],
                           fit_stopping="L-BFGS-B, ftol 1e-11 gtol 1e-7, max 75",
                           solver_tolerance_025=.0005,bootstrap_draws=20,bootstrap_block_days=2),
          identifiability_rule="Boundary or >10-fold interval => indeterminate; conditional support requires interior profile, <=2-fold resampling span and <=2-fold perturbation sensitivity; otherwise weak",
          clocks="V3 source clock frozen. Separate ±30/60 minute sensitivities and conservative DST quarantine; no inferred raw offsets.",
          illustrations="First admissible TEST day and nearest ranks 10/50/90 of frozen E0 error per participant/horizon",
          thresholds=dict(short=7.,long=12.,relative_inclusive=False))

def init_dirs():
    for p in (R,L,ROOT/"figures",ROOT/"reports"):
        p.mkdir(parents=True,exist_ok=True)

def log(stage,**payload):
    from datetime import datetime,timezone
    row=dict(stage=stage,utc=datetime.now(timezone.utc).isoformat(),**payload)
    msg=json.dumps(row,default=str)
    print(msg,flush=True)
    with (L/(stage.split("_")[0]+".jsonl")).open("a",encoding="utf8") as out: out.write(msg+"\n")

def patients(provenance=None):
    assert digest(REGISTRY)==REG_SHA
    location=ROOT/"scratch"/f"clinical_{os.getpid()}" if provenance is None else provenance
    return f.audit_archive(RAW,location)[0]

def plan():
    init_dirs()
    dest=ROOT/"EXPERIMENT_PLAN.json"
    if not dest.exists():meta(dest, PLAN)
    assert key(read(dest))==key(PLAN)

def fingerprint(*config):
    phase=config[0]
    local={
        "oracle":("events_g1","physics_g1"),"anticipation":("events_g1","physics_g1"),
        "student":("distill_g1","events_g1","physics_g1"),"calibration":("inverse_g1","physics_g1"),
        "extended":("inverse_g1","extra_inverse","physics_g1")
    }
    paths=[CODE/(name+".py") for name in ("g1",*local[phase])]
    deps=[V3/"code"/(m+".py") for m in ("setup_v3","forecast","forecast_v3","common","t1d_framework",
          "inverse","linear_fast","inverse_v3","direct_v3")]
    return key(f.EXPECTED_SHA,REG_SHA,PLAN,[(p.name,digest(p)) for p in paths+deps], *config)

def save_run(folder, row, arrays=None):
    folder.mkdir(exist_ok=True,parents=True)
    if arrays is not None:saved_npz(folder/"checkpoint.npz",**arrays)
    meta(folder/"done.json",row)

def table(name, records):
    pd.DataFrame(records).to_csv(R/name,index=False)
