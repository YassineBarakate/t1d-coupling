"""Self-adaptive event-aware inverse PINN, local research implementation.

The notebook contains this complete scientific source. No clinical data are uploaded.
"""
# %% Configuration and imports
import os, sys, sys, io, re, json, time, math, copy, hashlib, platform, zipfile, types, ast, inspect, textwrap
# Full preflight reproduced OMP Error #15 during numerical work. Process-local
# sequential MKL is the verified workaround; no installed package is changed.
os.environ.setdefault('MKL_THREADING_LAYER','SEQUENTIAL')
from pathlib import Path
from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd
import scipy
from scipy.linalg import expm
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares
from numba import njit
import torch
from torch import nn
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import psutil

NU = 1000. / 180.156
COHORT = ['PAT1','PAT2','PAT3','PAT4']
HORIZONS = [30,60,90,120]
STATE_NAMES = ['Gp','X','I','S1','S2','Q1','Q2','Gsc']
DEFAULT_DATA = os.path.join(os.environ['T1D_DONNEES'], 'ManchesterCSCoordinatedDiabetesStudy-V1.0.4 (1).zip')
EXPECTED_SHA = 'f9725405a0761e4e6f51be7a0ea0a221e58afe8eda96ecedb213998cf382526c'
DEVICE = torch.device(os.getenv('T1D_DEVICE','cuda' if torch.cuda.is_available() else 'cpu'))
torch.set_num_threads(2)
torch.use_deterministic_algorithms(True)
DTYPE = torch.float64

@dataclass(frozen=True)
class Kinetics:
    SG: float = .02
    p2: float = .02
    ke: float = .138
    tauI: float = 55.
    tauG: float = 60.
    tauC: float = 8.2237

K = Kinetics()
CONFIG = dict(episode_minutes=360, basis_spacing=15., basis_sigma=15.,
              quadrature_step=1, window_lengths=[10,30,60,120], window_stride=10,
              epochs=1800, coefficient_lr=.015, gain_lr=.012, validation_every=100,
              adaptive_every=20, adaptive_ema=.9, adaptive_exponent=.5,
              weight_floor=.25, gradient_clip=10., seeds=[149,263,397],
              origin_stride=30, burn_in=1440, split=[.6,.2,.2],
              bootstrap_repetitions=40, nls_max_nfev=100, kinetic=asdict(K),
              gain_bounds=[[1e-4,1.],[1e-4,.3],[2.,60.]],
              initial_gains=[.02,.03], initialization_log_sd=.03,
              scale_floor=2., parameter_selection='validation_causal_60min',
              adaptation='bounded_inverse_gradient_norm', data_loss='mse')

def json_write(path, value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    def default(v):
        if isinstance(v,(np.integer,np.floating)): return v.item()
        if isinstance(v,np.ndarray): return v.tolist()
        if isinstance(v,Path): return str(v)
        if isinstance(v,torch.Tensor): return v.detach().cpu().tolist()
        raise TypeError(type(v).__name__)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,indent=2,default=default,allow_nan=False),encoding='utf8')
    tmp.replace(path)

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,default=str).encode()).hexdigest()

def implementation_hash():
    """AST and live method fingerprint, stable across kernels and Python hash seeds."""
    def code(c):
        if isinstance(c,types.CodeType):
            return [c.co_code.hex(),[code(x) for x in c.co_consts],c.co_names,c.co_varnames,c.co_freevars]
        if isinstance(c,(str,int,float,bool,type(None))): return c
        if isinstance(c,tuple): return [code(x) for x in c]
        if isinstance(c,(set,frozenset)): return sorted(code(x) for x in c)
        return repr(c)
    def source(obj):
        if obj.__code__ in _AST_CACHE: return _AST_CACHE[obj.__code__]
        try:
            value=ast.dump(ast.parse(textwrap.dedent(inspect.getsource(obj))),include_attributes=False)
        except (OSError,TypeError,IndentationError,SyntaxError):
            value=code(obj.__code__)
        _AST_CACHE[obj.__code__]=value
        return value
    items={}
    for name,obj in list(globals().items()):
        if 'SCIENTIFIC_NAMES' in globals() and name not in SCIENTIFIC_NAMES: continue
        if isinstance(obj,types.FunctionType) and obj.__module__==__name__:
            items[name]=[source(obj),repr(obj.__defaults__)]
        elif isinstance(obj,type) and obj.__module__==__name__:
            items[name]={n:source(v) for n,v in vars(obj).items() if isinstance(v,types.FunctionType)}
        elif hasattr(obj,'py_func') and obj.py_func.__module__==__name__:
            items[name]=source(obj.py_func)
    return digest(dict(code=items,nu=NU,cohort=COHORT,states=STATE_NAMES,
                       versions=[str(torch.__version__),np.__version__,scipy.__version__],
                       dtype=str(DTYPE),deterministic=torch.are_deterministic_algorithms_enabled()))

def environment():
    return dict(python=sys.executable,python_version=platform.python_version(),platform=platform.platform(),
                torch=str(torch.__version__),numpy=np.__version__,scipy=scipy.__version__,pandas=pd.__version__,
                cuda_available=torch.cuda.is_available(),cuda_build=torch.version.cuda,device=str(DEVICE),
                gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                gpu_total_bytes=torch.cuda.get_device_properties(0).total_memory if torch.cuda.is_available() else 0,
                ram_total=psutil.virtual_memory().total,ram_available=psutil.virtual_memory().available,
                mkl_threading_layer=os.getenv('MKL_THREADING_LAYER'),torch_threads=torch.get_num_threads(),
                unsafe_omp_override=os.getenv('KMP_DUPLICATE_LIB_OK'),installed_or_modified_packages=False)

# %% Read-only archive audit and preprocessing
MODALITIES = {'Glucose':('Glucose Data/UoMGlucose','bg_ts','value'),
              'Basal':('Insulin Data/Basal Data/UoMBasal','basal_ts','basal_dose'),
              'Bolus':('Insulin Data/Bolus Data/UoMBolus','bolus_ts','bolus_dose'),
              'Nutrition':('Nutrition Data/UoMNutrition','meal_ts','carbs_g')}

def validate_values(frame, modality):
    col=MODALITIES[modality][2]
    v=pd.to_numeric(frame[col],errors='coerce')
    if modality in ('Basal','Bolus','Nutrition') and (v.dropna()<0).any():
        raise ValueError('Negative input: '+modality)
    pump=(frame['insulin_kind'].astype(str).str.strip()=='R') if 'insulin_kind' in frame else np.ones(len(frame),bool)
    if modality=='Basal' and ((v>20)&pump).any():
        raise ValueError('Impossible pump rate >20 U/h: review raw record')
    return v

def audit_archive(path, out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    sha=hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if sha!=EXPECTED_SHA: raise ValueError('Archive differs from the audited local snapshot')
    raw={}; rows=[]; anomalies=[]
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        names=[n for n in z.namelist() if not n.endswith('/')]
        root=names[0].split('/')[0]+'/'
        docs={n[len(root):]:z.read(n).decode('utf8',errors='replace') for n in names
              if n[len(root):] in ['README.md','LICENSE.md','CITATION.cff','Dataset Metadata DataCite.xml']}
        for rel,txt in docs.items():
            (out/('source_'+rel.replace(' ','_'))).write_text(txt,encoding='utf8')
        demo=pd.read_csv(io.BytesIO(z.read(root+'Demographics/UoMBMI.csv')))
        demo['pid']=demo.participant_id.astype(str).str.extract(r'(\d{4})')[0]
        for modality,(prefix,tscol,vcol) in MODALITIES.items():
            for name in sorted(n for n in names if n.startswith(root+prefix) and n.endswith('.csv')):
                pid=re.search(r'(\d{4})\.csv$',name)[1]
                b=z.read(name); df=pd.read_csv(io.BytesIO(b))
                parts=df[tscol].astype(str).str.extract(r'^\s*(\d{1,2})/(\d{1,2})/(\d{4})\s+(\d{1,2}):(\d{2})\s*$')
                first=pd.to_numeric(parts[0],errors='coerce'); second=pd.to_numeric(parts[1],errors='coerce')
                assert not (second>12).any(), 'Mixed date conventions require review'
                assert (first>12).any(), 'Ambiguous file date convention requires review'
                df['t']=pd.to_datetime(df[tscol].astype(str).str.strip(),format='%d/%m/%Y %H:%M',errors='coerce')
                df['v']=validate_values(df,modality)
                row=dict(pid=pid,modality=modality,rows=len(df),columns='|'.join(df.columns[:-2]),
                         sha256=hashlib.sha256(b).hexdigest(),first_field_gt12=int((first>12).sum()),
                         second_field_gt12=int((second>12).sum()),bad_timestamp=int(df.t.isna().sum()),
                         duplicates=int(df.duplicated(['t','v']).sum()),missing_value=int(df.v.isna().sum()),
                         below_2p2=int((df.v<2.2).sum()) if modality=='Glucose' else 0,
                         saturation=int(((df.v<=2.2)|(df.v>=22.2)).sum()) if modality=='Glucose' else 0)
                rows.append(row); raw.setdefault(pid,{})[modality]=df
        compatibility=[]
        for pid,d in sorted(raw.items()):
            reasons=[]
            if 'Basal' not in d: reasons.append('no basal')
            elif set(d['Basal'].insulin_kind.astype(str).str.strip())!={'R'}: reasons.append('long acting outside v1.2')
            for m in ['Glucose','Bolus','Nutrition']:
                if m not in d: reasons.append('no '+m)
            if pid not in set(demo.pid): reasons.append('no body weight')
            if 'Glucose' in d:
                delta=d['Glucose'].t.dropna().sort_values().drop_duplicates().diff().dt.total_seconds()/60
                if delta.median()>6: reasons.append('CGM interval >6 min')
            nmeal=0
            if all(m in d for m in MODALITIES):
                start=max(f.t.min() for f in d.values()); end=min(f.t.max() for f in d.values())
                nu=d['Nutrition']; nmeal=nu.loc[nu.t.between(start,end)&nu.v.notna(),'t'].dt.normalize().nunique()
                if nmeal<14: reasons.append('fewer than 14 meal-recorded days')
            compatibility.append(dict(pid=pid,included=not reasons,reasons='; '.join(reasons),meal_days=nmeal))
        comp=pd.DataFrame(compatibility)
        assert sorted(comp.loc[comp.included,'pid'])==COHORT, 'Cohort changed; review before training'
        pd.DataFrame(rows).to_csv(out/'audit_files.csv',index=False)
        comp.to_csv(out/'audit_cohort.csv',index=False)
        metadata=dict(path=str(Path(path).resolve()),sha256=sha,bytes=Path(path).stat().st_size,
                      root=root,files=len(names),participants=len(raw),demographics=len(demo),
                      license='CC-BY-4.0',zip_name_version='V1.0.4',internal_metadata_version='V1.0.2',
                      raw_data_modified=False,source='local ZIP only')
        json_write(out/'archive.json',metadata)
    patients={}
    for pid in COHORT:
        patients[pid]=preprocess(raw[pid],pid,float(demo.loc[demo.pid==pid,'weight_kg'].iloc[0]))
    pd.DataFrame([p['audit'] for p in patients.values()]).to_csv(out/'preprocessing.csv',index=False)
    return patients,metadata

def preprocess(d,pid,weight):
    clean={m:f.dropna(subset=['t']).copy() for m,f in d.items()}
    start=max(f.t.min() for f in clean.values()).ceil('5min')
    end=min(f.t.max() for f in clean.values()).floor('5min')
    n=int((end-start).total_seconds()/60)+1
    grid=pd.date_range(start,periods=n,freq='min')
    b=clean['Basal'].dropna(subset=['v']).sort_values('t',kind='stable').drop_duplicates('t',keep='last')
    u=pd.Series(b.v.values,index=b.t).reindex(grid,method='ffill').to_numpy()/60
    assert np.isfinite(u).all() and (u>=0).all()
    B=np.zeros(n); D=np.zeros(n); unreliable=np.zeros(n,dtype=bool)
    for modality,arr in [('Bolus',B),('Nutrition',D)]:
        f=clean[modality]; f=f[f.t.between(start,end)]
        if modality=='Bolus': f=f.drop_duplicates(['t','v'])
        ok=f.v.notna(); idx=((f.t-start).dt.total_seconds()/60).astype(int).to_numpy()
        np.add.at(arr,idx[ok],f.v[ok])
        for i in idx[~ok]: unreliable[max(0,i):min(n,i+240)]=True
    nu=clean['Nutrition']; meal_days=set(nu.loc[nu.v.notna()&nu.t.between(start,end),'t'].dt.normalize())
    no_meal=~pd.Series(grid.normalize()).isin(meal_days).to_numpy()
    for day in set(grid[no_meal].normalize()):
        a=max(0,int((day-start).total_seconds()/60)); stop=min(n,int((day-start).total_seconds()/60)+1680)
        unreliable[a:stop]=True
    for tr in pd.to_datetime(['2023-10-29 01:00','2024-03-31 01:00']):
        if start<=tr<=end:
            i=int((tr-start).total_seconds()/60); unreliable[max(0,i-240):min(n,i+240)]=True
    g=clean['Glucose'].dropna(subset=['v'])
    ix=np.ceil((g.t-start).dt.total_seconds().to_numpy()/300).astype(int)
    sel=(ix>=0)&(ix<=((n-1)//5))
    gb=pd.Series(g.v.to_numpy()[sel]).groupby(ix[sel]).median()
    y=np.full((n-1)//5+1,np.nan); y[gb.index]=gb.values
    invalid=y<2.2; cens=(y<=2.2)|(y>=22.2); y[invalid]=np.nan
    valid=np.isfinite(y)&~cens
    cuts=[1440+f*(n-1-1440) for f in [.6,.8]]
    audit=dict(pid=pid,minutes=n,days=(n-1)/1440,cgm_bins=int(np.isfinite(y).sum()),
               observed_uncensored=int(valid.sum()),invalid_bins=int(invalid.sum()),censored_bins=int(cens.sum()),
               days_without_meals=len(set(grid[no_meal].normalize())),
               basal_integral_mean_U_per_day=float(u[:-1].sum()/((n-1)/1440)),
               train_cut_min=cuts[0],validation_cut_min=cuts[1],mean_basal_Uh=float(u.mean()*60))
    return dict(pid=pid,n=n,u=u,B=B,D=D,y=y,valid=valid,unreliable=unreliable,
                cuts=cuts,W=weight,audit=audit,start_hour=start.hour+start.minute/60)

# %% Exact event cascade and independent eight-state reference
def cascade_matrix(k):
    A=np.zeros((6,6)); a=1/k.tauI; b=1/k.tauG
    A[0,0]=-a; A[1,0]=a; A[1,1]=-a
    A[2,1]=a; A[2,2]=-k.ke; A[3,2]=k.p2; A[3,3]=-k.p2
    A[4,4]=-b; A[5,4]=b; A[5,5]=-b
    return A

def operators(k,h=1.):
    M=np.zeros((7,7)); M[:6,:6]=cascade_matrix(k); M[0,6]=1.
    E=expm(M*h); return E[:6,:6].copy(),E[:6,6].copy()

@njit(cache=False)
def cascade_scan(u,B,D,Phi,Gamma,nu):
    Z=np.zeros((len(u),6)); Z[0,0]=B[0]; Z[0,4]=nu*D[0]
    for i in range(1,len(u)):
        Z[i]=Phi@Z[i-1]+Gamma*u[i-1]
        Z[i,0]+=B[i]; Z[i,4]+=nu*D[i]
    return Z

def cascade(p,k=K):
    phi,gam=operators(k)
    return cascade_scan(p['u'],p['B'],p['D'],phi,gam,NU)

def official_rhs(t,x,u,k,kI,kM,Gref,VI=1.,Ag=.85):
    gp,X,I,S1,S2,Q1,Q2,gs=x
    SI=kI*VI; VG=Ag/kM
    return np.array([-(k.SG+X)*gp+k.SG*Gref+Q2/(k.tauG*VG),
                     -k.p2*X+k.p2*SI*I,-k.ke*I+S2/(k.tauI*VI),
                     u/60-S1/k.tauI,(S1-S2)/k.tauI,-Q1/k.tauG,
                     (Q1-Q2)/k.tauG,(gp-gs)/k.tauC])

def reference_solution(times,events,basals,theta,k=K,initial=None,VI=1.,Ag=.85):
    """DOP853 in original coordinates, segment at every arbitrary event/rate change."""
    x=np.zeros(8) if initial is None else np.array(initial,dtype=float)
    if initial is None: x[[0,7]]=8.
    requested=np.asarray(times); end=float(requested.max()); segments=[]; post={}
    breaks=sorted(set([0.,end]+[e[0] for e in events if 0<=e[0]<=end]+[b[0] for b in basals if 0<=b[0]<=end]))
    for i,t in enumerate(breaks):
        for te,bol,meal in events:
            if te==t: x[3]+=bol; x[5]+=Ag*NU*meal
        post[t]=x.copy()
        if i+1<len(breaks):
            u=[v for tb,v in basals if tb<=t][-1]
            sol=solve_ivp(lambda tt,xx:official_rhs(tt,xx,u,k,*theta,VI,Ag),[t,breaks[i+1]],x,
                          method='DOP853',rtol=1e-11,atol=1e-12,dense_output=True)
            assert sol.success
            segments.append((t,breaks[i+1],sol.sol)); x=sol.y[:,-1]
    ans=[]
    for t in requested:
        if float(t) in post: ans.append(post[float(t)])
        else: ans.append(next(sol(t) for a,b,sol in segments if a<t<b))
    return np.asarray(ans)

def event_propagator(times,events,basals,theta,k=K,h=.25):
    """Independent exponential midpoint glucose, exact affine upstream on event-split grid."""
    times=np.asarray(times); breaks=sorted(set([0.,float(times.max())]+list(times)+
                [e[0] for e in events if e[0]<=times.max()]+[b[0] for b in basals if b[0]<=times.max()]))
    z=np.zeros(6); gp=gs=8.; stored={}
    for j,t in enumerate(breaks):
        for te,bol,meal in events:
            if te==t: z[0]+=bol; z[4]+=NU*meal
        stored[t]=np.r_[gp,theta[0]*z[3],z[2],z[0],z[1],.85*z[4],.85*z[5],gs]
        if j==len(breaks)-1: break
        dt=breaks[j+1]-t; count=max(1,int(np.ceil(dt/h))); step=dt/count
        P,G=operators(k,step); Ph,Gh=operators(k,step/2)
        u=[v for tb,v in basals if tb<=t][-1]/60
        for _ in range(count):
            zm=Ph@z+Gh*u; zn=P@z+G*u
            a=k.SG+theta[0]*zm[3]; f=k.SG*theta[2]+theta[1]*zm[5]/k.tauG
            gn=gp*np.exp(-a*step)+f/a*(-np.expm1(-a*step))
            r=np.exp(-step/k.tauC); c=1-k.tauC*(1-r)/step
            gs=r*gs+(1-r-c)*gp+c*gn; gp=gn; z=zn
    return np.array([stored[float(t)] for t in times])

# %% Shared data blocks, causal forecasts and classical inverse estimate
def make_episodes(p,Z,cfg=CONFIG,limit=None):
    L=cfg['episode_minutes']; starts=[]
    for s in range(cfg['burn_in'],int(p['cuts'][0])-L+1,L):
        m=p['valid'][s//5:(s+L)//5+1]
        if m.mean()>=.8 and not p['unreliable'][s:s+L+1].any(): starts.append(s)
    if limit is not None: starts=starts[:limit]
    assert starts, 'No admissible training episodes'
    starts=np.array(starts,dtype=int)
    zz=Z[starts[:,None]+np.arange(L+1)[None,:]]
    yy=p['y'][starts[:,None]//5+np.arange(L//5+1)[None,:]]
    mask=p['valid'][starts[:,None]//5+np.arange(L//5+1)[None,:]]
    scale=max(cfg['scale_floor'],float(np.nanstd(yy[mask])))
    return dict(starts=starts,Z=zz,y=np.nan_to_num(yy),mask=mask,scale=scale,L=L,pid=p['pid'])

def make_origins(p,cfg=CONFIG):
    rows=[]; feat=[]; yy=[]; mask=[]
    for t in range(cfg['burn_in'],p['n']-120,cfg['origin_stride']):
        g=t//5
        if not p['valid'][g-23:g+1].all(): continue
        split='train' if t+120<=p['cuts'][0] else ('val' if t>=p['cuts'][0] and t+120<=p['cuts'][1] else ('test' if t>=p['cuts'][1] else 'gap'))
        if split=='gap': continue
        history=p['y'][g-23:g+1]; slope=np.polyfit(np.arange(4)*5,history[-4:],1)[0]
        recent=[p[q][t-w+1:t+1].sum() for q in ['B','D'] for w in [30,120,240]]
        tod=2*np.pi*((p['start_hour']*60+t)%1440)/1440
        rows.append(dict(t0=t,day=t//1440,split=split,y0=history[-1],slope=slope,
                         meal_past2h=float(p['D'][t-119:t+1].sum()),unreliable_past4h=bool(p['unreliable'][t-239:t+1].any())))
        feat.append(np.r_[history,recent,p['u'][t]*60,np.sin(tod),np.cos(tod)])
        ix=g+np.array(HORIZONS)//5
        yy.append(p['y'][ix]); mask.append(p['valid'][ix])
    return dict(frame=pd.DataFrame(rows),features=np.asarray(feat),y=np.nan_to_num(yy),mask=np.asarray(mask))

@njit(cache=False)
def forecast_loop(Zpaths,g0,s0,kI,kM,Gref,SG,tauG,tauC):
    n,H1,_=Zpaths.shape; out=np.zeros((n,H1,2)); out[:,0,0]=g0; out[:,0,1]=s0
    r=np.exp(-1/tauC); c=1-tauC*(1-r)
    for j in range(n):
        for t in range(H1-1):
            a=SG+kI*.5*(Zpaths[j,t,3]+Zpaths[j,t+1,3])
            f=SG*Gref+kM*.5*(Zpaths[j,t,5]+Zpaths[j,t+1,5])/tauG
            gp=out[j,t,0]; gn=gp*np.exp(-a)+f/a*(-np.expm1(-a))
            out[j,t+1,0]=gn
            out[j,t+1,1]=r*out[j,t,1]+(1-r-c)*gp+c*gn
    return out

def forecast_paths(p,Z,orig,k=K,oracle=False,rows=None):
    fr=orig['frame'] if rows is None else orig['frame'].iloc[rows]
    tt=fr.t0.to_numpy()
    if oracle: return Z[tt[:,None]+np.arange(121)[None,:]]
    P,G=operators(k); powers=np.stack([np.linalg.matrix_power(P,i) for i in range(121)])
    accum=np.vstack([np.zeros((1,6)),np.cumsum(powers[:-1]@G,axis=0)])
    return np.einsum('hij,nj->nhi',powers,Z[tt])+accum[None]*p['u'][tt,None,None]

def predict_physics(theta,p,Z,orig,k=K,oracle=False,rows=None,paths=None,return_states=False):
    fr=orig['frame'] if rows is None else orig['frame'].iloc[rows]
    zz=forecast_paths(p,Z,orig,k,oracle,rows) if paths is None else paths
    s0=fr.y0.to_numpy(); g0=np.maximum(.1,s0+k.tauC*fr.slope.to_numpy())
    states=forecast_loop(zz,g0,s0,*theta,k.SG,k.tauG,k.tauC)
    return (states,zz) if return_states else states[:,HORIZONS,1]

@njit(cache=False)
def profiled_episode_predictions(theta,zz,yy,mask,SG,tauG,tauC):
    """Variable projection of two positive initial glucose values per episode.
    Exact minimizer of the bounded 2-variable quadratic (interior and four edges).
    """
    E,T,_=zz.shape; N=yy.shape[1]; pred=np.zeros_like(yy); initial=np.zeros((E,2))
    r=np.exp(-1/tauC); c=1-tauC*(1-r)
    for ep in range(E):
        basis=np.zeros((N,3)); gp=np.array([1.,0.,0.]); gs=np.array([0.,1.,0.]); basis[0]=gs
        for t in range(T-1):
            a=SG+theta[0]*.5*(zz[ep,t,3]+zz[ep,t+1,3]); e=np.exp(-a)
            f=SG*theta[2]+theta[1]*.5*(zz[ep,t,5]+zz[ep,t+1,5])/tauG
            gn=gp*e; gn[2]+=f/a*(1-e)
            gs=r*gs+(1-r-c)*gp+c*gn; gp=gn
            if (t+1)%5==0: basis[(t+1)//5]=gs
        h00=1e-12; h01=0.; h11=1e-12; b0=0.; b1=0.
        for j in range(N):
            if mask[ep,j]:
                a0=basis[j,0]; a1=basis[j,1]; target=yy[ep,j]-basis[j,2]
                h00+=a0*a0; h01+=a0*a1; h11+=a1*a1; b0+=a0*target; b1+=a1*target
        det=h00*h11-h01*h01
        x=(b0*h11-b1*h01)/det; y=(b1*h00-b0*h01)/det
        candidates=np.zeros((5,2)); candidates[0,0]=min(40.,max(.1,x)); candidates[0,1]=min(40.,max(.1,y))
        candidates[1,0]=.1; candidates[1,1]=min(40.,max(.1,(b1-h01*.1)/h11))
        candidates[2,0]=40.; candidates[2,1]=min(40.,max(.1,(b1-h01*40.)/h11))
        candidates[3,1]=.1; candidates[3,0]=min(40.,max(.1,(b0-h01*.1)/h00))
        candidates[4,1]=40.; candidates[4,0]=min(40.,max(.1,(b0-h01*40.)/h00))
        best=1e300; bx=by=0.
        for j in range(5):
            x=candidates[j,0]; y=candidates[j,1]
            loss=h00*x*x+2*h01*x*y+h11*y*y-2*b0*x-2*b1*y
            if loss<best: best=loss; bx=x; by=y
        initial[ep,0]=bx; initial[ep,1]=by
        pred[ep]=basis[:,0]*bx+basis[:,1]*by+basis[:,2]
    return pred,initial

def nls_fit(ep,k=K,cfg=CONFIG,starts=None,fixed=None):
    bounds=np.log(np.array(cfg['gain_bounds'])); fixed={} if fixed is None else fixed
    free=[j for j in range(3) if j not in fixed]
    init=[.02,.03,15.] if starts is None else list(starts)
    def decode(x):
        t=np.array(init); t[free]=np.exp(x)
        for j,v in fixed.items(): t[j]=v
        return t
    def residual(x):
        pr,_=profiled_episode_predictions(decode(x),ep['Z'],ep['y'],ep['mask'],k.SG,k.tauG,k.tauC)
        return ((pr-ep['y'])/ep['scale'])[ep['mask']]
    clock=time.perf_counter()
    fit=least_squares(residual,np.log(init)[free],bounds=(bounds[free,0],bounds[free,1]),
                      max_nfev=cfg['nls_max_nfev'],xtol=1e-8,ftol=1e-8,gtol=1e-7)
    theta=decode(fit.x); pred,initial=profiled_episode_predictions(theta,ep['Z'],ep['y'],ep['mask'],k.SG,k.tauG,k.tauC)
    return dict(theta=theta,pred=pred,initial=initial,seconds=time.perf_counter()-clock,
                success=bool(fit.success),status=int(fit.status),optimality=float(fit.optimality),
                nfev=int(fit.nfev),sse=float(np.sum((pred-ep['y'])[ep['mask']]**2)),
                boundary=bool(np.any((theta/np.exp(bounds[:,0])<1.01)|(theta/np.exp(bounds[:,1])>.99))))

# %% Positive trajectory network and nontrivial integral/differential losses
def rbf_basis(t,centers,sigma):
    w=torch.softmax(-.5*((t[:,None]-centers[None,:])/sigma)**2,dim=1)
    mu=(w*centers).sum(1,keepdim=True)
    dw=w*(centers[None,:]-mu)/sigma**2
    return w,dw

class TrajectoryPINN(nn.Module):
    """One fixed Gaussian hidden layer, independent positive output weights per shooting block.
    The two outputs are trajectories; neither is produced by an ODE solver.
    """
    def __init__(self,ep,cfg=CONFIG,seed=149,device=DEVICE):
        super().__init__(); rng=np.random.default_rng(seed)
        centers=np.arange(0,ep['L']+.1,cfg['basis_spacing'])
        self.register_buffer('centers',torch.tensor(centers,dtype=DTYPE,device=device))
        self.sigma=cfg['basis_sigma']; self.L=ep['L']; self.n_episodes=len(ep['starts'])
        coeff=[]
        for e in range(self.n_episodes):
            ok=ep['mask'][e]; val=ep['y'][e,ok]; tt=np.arange(ep['L']//5+1)[ok]*5
            logy=np.log(np.maximum(.2,np.interp(centers,tt,val)))
            coeff.append(np.stack([logy,logy])+rng.normal(0,cfg['initialization_log_sd'],(2,len(centers))))
        self.coeff=nn.Parameter(torch.tensor(np.array(coeff),dtype=DTYPE,device=device))
        Gref=np.clip(float(np.median(ep['y'][ep['mask']]))*1.4,3.,40.)
        init=np.array([*cfg['initial_gains'],Gref])*np.exp(rng.normal(0,.1,3))
        self.register_buffer('bounds',torch.tensor(np.log(cfg['gain_bounds']),dtype=DTYPE,device=device))
        self.logtheta=nn.Parameter(torch.tensor(np.log(init),dtype=DTYPE,device=device))
    def theta(self): return torch.exp(self.logtheta)
    def forward(self,t):
        w,dw=rbf_basis(t,self.centers,self.sigma)
        logg=self.coeff@w.T; g=torch.exp(logg)
        derivative=g*(self.coeff@dw.T)
        return g,derivative
    def project_parameters(self):
        with torch.no_grad():
            self.logtheta.clamp_(self.bounds[:,0],self.bounds[:,1])
            self.coeff.clamp_(math.log(.1),math.log(60.))

class LossContext:
    def __init__(self,ep,k=K,cfg=CONFIG,device=DEVICE):
        self.ep=ep; self.cfg=cfg; self.k=k; self.device=device
        h=cfg['quadrature_step']; self.h=h
        self.t=torch.arange(0,ep['L']+.1,h,dtype=DTYPE,device=device)
        self.obs=torch.arange(0,ep['L']+1,5,dtype=torch.long,device=device)//h
        self.y=torch.tensor(ep['y'],dtype=DTYPE,device=device)
        self.mask=torch.tensor(ep['mask'],device=device)
        self.Z=torch.tensor(ep['Z'][:,::h],dtype=DTYPE,device=device)
        aa=[]; bb=[]; lengths=[]
        for L in cfg['window_lengths']:
            for a in range(0,ep['L']-L+1,cfg['window_stride']): aa.append(a//h); bb.append((a+L)//h); lengths.append(L)
        self.a=torch.tensor(aa,device=device); self.b=torch.tensor(bb,device=device)
        self.lengths=torch.tensor(lengths,dtype=DTYPE,device=device)
    def components(self,net,method='integral_fixed'):
        g,dg=net(self.t); gp=g[:,0]; gs=g[:,1]; theta=net.theta(); k=self.k
        ld=(((gs[:,self.obs]-self.y)/self.ep['scale'])[self.mask]**2).mean()
        fp=-(k.SG+theta[0]*self.Z[:,:,3])*gp+k.SG*theta[2]+theta[1]*self.Z[:,:,5]/k.tauG
        fs=(gp-gs)/k.tauC
        if method=='differential':
            defects=torch.stack([dg[:,0]-fp,dg[:,1]-fs],dim=1)*30/self.ep['scale']
        else:
            f=torch.stack([fp,fs],dim=1)
            cum=torch.cat([f.new_zeros((f.shape[0],2,1)),torch.cumsum(.5*(f[:,:,1:]+f[:,:,:-1])*self.h,dim=2)],dim=2)
            defects=(g[:,:,self.b]-g[:,:,self.a]-(cum[:,:,self.b]-cum[:,:,self.a]))*(30/self.lengths)/self.ep['scale']
        lp=defects.square().mean()
        return ld,lp

class AdaptiveWeights:
    def __init__(self,cfg=CONFIG):
        self.cfg=cfg; self.ema=None; self.weights=np.ones(2)
    def update(self,norms):
        v=np.maximum(np.asarray(norms),1e-12)
        self.ema=v if self.ema is None else self.cfg['adaptive_ema']*self.ema+(1-self.cfg['adaptive_ema'])*v
        score=self.ema**(-self.cfg['adaptive_exponent']); score/=score.sum()
        floor=self.cfg['weight_floor']; self.weights=floor+2*(1-floor)*score
        assert np.isfinite(self.weights).all() and self.weights.min()>=floor and abs(self.weights.sum()-2)<1e-10
        return self.weights

def gradient_norm(loss,parameters):
    grads=torch.autograd.grad(loss,list(parameters),retain_graph=True,allow_unused=True)
    return float(torch.sqrt(sum((g*g).sum() for g in grads if g is not None)).detach().cpu())

def checkpoint_identity(ep,cfg,method,seed,data_sha):
    return digest(dict(implementation=implementation_hash(),config=cfg,method=method,seed=seed,
                       sha=data_sha,episode_starts=ep['starts'].tolist(),
                       episode_mask=hashlib.sha256(ep['mask'].tobytes()).hexdigest(),
                       episode_y=hashlib.sha256(ep['y'].tobytes()).hexdigest(),device=str(DEVICE)))

def train_pinn(ep,method,seed,cfg,folder,data_sha,validator=None,stop_after=None):
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    ident=checkpoint_identity(ep,cfg,method,seed,data_sha); path=folder/(method+'_'+str(seed)+'.pt')
    net=TrajectoryPINN(ep,cfg,seed); ctx=LossContext(ep,Kinetics(**cfg['kinetic']),cfg)
    opt=torch.optim.Adam([dict(params=[net.coeff],lr=cfg['coefficient_lr']),dict(params=[net.logtheta],lr=cfg['gain_lr'])])
    adaptive=AdaptiveWeights(cfg); history=[]; begin=0; best=float('inf'); best_state=None; elapsed=0.
    if path.exists():
        ck=torch.load(path,map_location=DEVICE,weights_only=False)
        if ck['identity']!=ident: raise ValueError('INCOMPATIBLE_CHECKPOINT: '+str(path))
        net.load_state_dict(ck['network']); opt.load_state_dict(ck['optimizer'])
        adaptive.ema=ck['adaptive']['ema']; adaptive.weights=ck['adaptive']['weights']
        history=ck['history']; begin=ck['epoch']+1; best=ck['best']; best_state=ck['best_state']; elapsed=ck['elapsed']
        torch.set_rng_state(ck['torch_rng'].cpu())
        if ck.get('cuda_rng') and torch.cuda.is_available(): torch.cuda.set_rng_state_all([s.cpu() for s in ck['cuda_rng']])
    clock=time.perf_counter(); last_ld=last_lp=0.
    if DEVICE.type=='cuda': torch.cuda.reset_peak_memory_stats()
    def save(epoch):
        payload=dict(identity=ident,implementation=implementation_hash(),config=cfg,network=net.state_dict(),
                     optimizer=opt.state_dict(),adaptive=dict(ema=adaptive.ema,weights=adaptive.weights),history=history,epoch=epoch,best=best,
                     best_state=best_state,elapsed=elapsed+time.perf_counter()-clock,
                     torch_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [])
        tmp=path.with_suffix('.tmp'); torch.save(payload,tmp); tmp.replace(path)
    final_epoch=begin-1
    for epoch in range(begin,cfg['epochs']):
        opt.zero_grad(set_to_none=True); ld,lp=ctx.components(net,method)
        norms=None
        if epoch%cfg['adaptive_every']==0 or epoch%cfg['validation_every']==0 or epoch+1==cfg['epochs']:
            norms=[gradient_norm(ld,net.parameters()),gradient_norm(lp,net.parameters())]
            if method=='integral_adaptive': adaptive.update(norms)
        weights=adaptive.weights if method=='integral_adaptive' else np.ones(2)
        if method=='no_physics': weights=np.array([1.,0.])
        loss=weights[0]*ld+weights[1]*lp
        if not torch.isfinite(loss): raise FloatingPointError('Nonfinite loss')
        loss.backward(); gn=float(nn.utils.clip_grad_norm_(net.parameters(),cfg['gradient_clip']).detach().cpu())
        if not np.isfinite(gn): raise FloatingPointError('Nonfinite gradient')
        opt.step(); net.project_parameters(); final_epoch=epoch
        if epoch%cfg['validation_every']==0 or epoch+1==cfg['epochs']:
            theta=net.theta().detach().cpu().numpy()
            val=float(validator(theta)) if validator else float(loss.detach().cpu())
            if val<best:
                best=val; best_state={n:t.detach().cpu().clone() for n,t in net.state_dict().items()}
            history.append(dict(epoch=epoch,data=float(ld.detach().cpu()),physics=float(lp.detach().cpu()),
                                weighted_data=weights[0]*float(ld.detach().cpu()),weighted_physics=weights[1]*float(lp.detach().cpu()),
                                weight_data=weights[0],weight_physics=weights[1],gradient_data=norms[0],gradient_physics=norms[1],
                                gradient_total=gn,validation=val,kappa_I=theta[0],kappa_M=theta[1],G_ref=theta[2],
                                seconds=elapsed+time.perf_counter()-clock))
            pd.DataFrame(history).to_csv(folder/(method+'_'+str(seed)+'_history.csv'),index=False)
            save(epoch)
        if stop_after is not None and epoch+1>=stop_after: break
    if final_epoch>=0: save(final_epoch)
    total=elapsed+time.perf_counter()-clock
    if best_state is not None: net.load_state_dict(best_state)
    theta=net.theta().detach().cpu().numpy()
    with torch.no_grad(): ld,lp=ctx.components(net,method); trajectories=net(ctx.t)[0].detach().cpu().numpy()
    return dict(net=net,theta=theta,history=history,seconds=total,epochs=final_epoch+1,
                checkpoint=str(path),identity=ident,best_validation=best,data_loss=float(ld.cpu()),physics_loss=float(lp.cpu()),
                trajectories=trajectories,peak_gpu_bytes=torch.cuda.max_memory_allocated() if DEVICE.type=='cuda' else 0,
                peak_host_bytes=getattr(psutil.Process().memory_info(),'peak_wset',psutil.Process().memory_info().rss),
                status='BUDGET_COMPLETE_NOT_CONVERGENCE_CERTIFIED' if final_epoch+1>=cfg['epochs'] else 'INTERRUPTED_CHECKPOINTED')

# %% Metrics: observed CGM only, and percent error definitions
def metrics(y,pred,mask):
    yy=np.asarray(y)[mask]; pp=np.asarray(pred)[mask]
    if not len(yy): return dict(n=0,MAE=None,RMSE=None,MARD_pct=None,bias=None,q50_abs=None,q90_abs=None,q95_abs=None)
    err=pp-yy
    return dict(n=len(yy),MAE=float(np.mean(abs(err))),RMSE=float(np.sqrt(np.mean(err**2))),
                MARD_pct=float(100*np.mean(abs(err)/yy)),bias=float(err.mean()),
                q50_abs=float(np.quantile(abs(err),.5)),q90_abs=float(np.quantile(abs(err),.9)),q95_abs=float(np.quantile(abs(err),.95)))

_AST_CACHE = {}
SCIENTIFIC_NAMES = tuple(globals())
