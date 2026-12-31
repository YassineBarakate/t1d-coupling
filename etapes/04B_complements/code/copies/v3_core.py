"""Literal audited routines from outputs/V3_FINAL/code/t1d_framework.py."""
import hashlib, io, re, zipfile
from pathlib import Path
from dataclasses import dataclass
import numpy as np
import pandas as pd
from numba import njit
from scipy.linalg import expm
from scipy.integrate import solve_ivp
COHORT = ['PAT1', 'PAT2', 'PAT3', 'PAT4']
NU = 1000. / 180.156
EXPECTED_SHA = 'f9725405a0761e4e6f51be7a0ea0a221e58afe8eda96ecedb213998cf382526c'
def json_write(path, value):
    import json
    Path(path).write_text(json.dumps(value, indent=2), encoding='utf-8')

@dataclass(frozen=True)
class Kinetics:
    SG: float = .02
    p2: float = .02
    ke: float = .138
    tauI: float = 55.
    tauG: float = 60.
    tauC: float = 8.2237

K = Kinetics()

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
