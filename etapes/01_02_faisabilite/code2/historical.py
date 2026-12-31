"""Literal historical definitions with an isolated namespace and no historical entry-point side effects."""
import ast
import hashlib
import json
import os
import math
import sys
import time
from datetime import datetime,timezone
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional as F
from numba import njit
from dataclasses import asdict,replace
from protect import ROOT,sha,save
import v3_core as f
import v5_final as v5

SRC=Path(__file__).resolve().parent/"sources"
def definitions(group,name,selection,ns,observe=False):
    path=SRC/group/(name+".py")
    content=path.read_text(encoding="utf-8-sig")
    tree=ast.parse(content)
    selected=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in selection]
    assert {n.name for n in selected}==set(selection)
    if observe:
        fun=next(n for n in selected if n.name=="train_to")
        ep=next(n for n in fun.body if isinstance(n,ast.For) and getattr(n.target,"id","")=="epoch")
        capture=ast.parse("observe_epoch(locals())").body[0]
        ep.body.insert(-1,ast.copy_location(capture,ep.body[-1]))
    exec(compile(ast.fix_missing_locations(ast.Module(selected,type_ignores=[])),str(path),"exec"),ns)
def key(*parts):
    return hashlib.sha256(json.dumps(parts,sort_keys=True,default=str).encode()).hexdigest()
def tensor(a,device="cpu",dtype=torch.float32):
    return torch.as_tensor(a,dtype=dtype,device=device)
ns=dict(globals(),__name__="historical",STATE_SCALE=np.array([1.,1.,1.,.10,50.,50.]),BASE={"width":16},
        CONFIG=dict(burn_in=1440,episode_minutes=360,scale_floor=2.),STEPS=tuple(range(5,121,5)),
        H=tuple(v5.HORIZONS),DURS=(5,15,30,60,120),DEVICE=torch.device("cuda" if torch.cuda.is_available() else "cpu"))
definitions("g2","models_g2",["Encoder","CausalConv","attention"],ns)
definitions("g2","data_g2",["intervals","prefix_sum","tokenise","synth_context","Windows"],ns)
definitions("g3","physics_g3",["quad","factors","sensor_matrix","rolled","SplineNet","ode_prior"],ns)
definitions("g3","fit_g3",["observation","error","predict","gradient","Case"],ns)
definitions("v4","finalbase",["aflag","g3_model"],ns)
definitions("v4","train_final",["state_hash","stamp","train_to"],ns,observe=True)
definitions("v3","direct_v3",["propagate","profile_initial","DifferentialFit"],ns)
definitions("v3","inverse_v3",["initial"],ns)
definitions("v3","t1d_framework",["make_episodes"],ns)
definitions("v3","common",["root_tiles","episode","val_ep"],ns)
definitions("g1","inverse_g1",["system","val_mse","spans_for"],ns)
# The archived root_tiles calls the archived cascade and episode selection.
ns["f"]=SimpleNamespace(**{k:getattr(f,k) for k in ("K","NU","cascade","operators","cascade_matrix","reference_solution")},make_episodes=ns["make_episodes"])
old=SimpleNamespace(**ns)

