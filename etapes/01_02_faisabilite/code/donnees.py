"""Chargement restreint (TRAIN, puis SELECT apres verrou), horloge brute, macros et activite."""
import os
import io,zipfile,json,hashlib
from pathlib import Path
import numpy as np,pandas as pd
import v3_core as core
O=Path(__file__).resolve().parent.parent
R=Path(os.path.join(os.environ['T1D_DONNEES'], 'archive_v5')); I=R/'T1D_V5_ADVANCED_COMPACT_EXTENDED/inputs'
Z=Path(os.path.join(os.environ['T1D_DONNEES'], 'ManchesterCSCoordinatedDiabetesStudy-V1.0.4 (1).zip')); ROOT='sharpic-ManchesterCSCoordinatedDiabetesStudy-ea52718/'
P=('PAT1','PAT2','PAT3','PAT4'); H=(5,10,15,30,60,90,120); HI=np.array(H)//5-1; MAC=('prot_g','fat_g','fibre_g')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def raw(pid,start_hour):
    fmt='%d/%m/%Y %H:%M'
    with zipfile.ZipFile(Z) as z:
        rd=lambda r:pd.read_csv(io.BytesIO(z.read(ROOT+r)),low_memory=False)
        f=dict(g=rd(f'Glucose Data/UoMGlucose{pid}.csv'),u=rd(f'Insulin Data/Basal Data/UoMBasal{pid}.csv'),b=rd(f'Insulin Data/Bolus Data/UoMBolus{pid}.csv'),n=rd(f'Nutrition Data/UoMNutrition{pid}.csv'),
               a=rd(f'Activity Data/UoMActivity{pid}.csv'),s=rd(f'Sleep Data/UoMsleep{pid}.csv'))
    for d in f.values():
        c=[c for c in d if c.endswith('_ts')][0]; d['t']=pd.to_datetime(d[c].astype(str).str.strip(),format=fmt,errors='coerce'); d.dropna(subset=['t'],inplace=True)
    start=max(f[k].t.min() for k in 'gubn').ceil('5min')
    assert abs(start.hour+start.minute/60-start_hour)<1e-6
    for d in f.values(): d['i']=((d.t-start).dt.total_seconds()/60).astype(int)
    return f
def load(pid,partition):
    """TRAIN : entrees TRAIN. SELECT : exige le verrou des choix ; tout ce qui suit SELECT est coupe au chargement."""
    if partition=='train': p=dict(np.load(I/f'train/{pid}_clinical.npz')); s=dict(np.load(I/f'train/{pid}_support.npz'))
    else:
        assert partition=='select'
        p=dict(np.load(I/f'evaluation/{pid}_clinical.npz')); s=dict(np.load(I/f'evaluation/{pid}_support.npz'))
        k=np.isin(s['split'],('train','select')); s={a:s[a][k] for a in ('t','y','mask','anchor','split')}
    end=int(s['t'].max())+121
    for a in ('u','B','D'): p[a]=p[a][:end].astype(float)
    m=(end-1)//5+1; p['y']=np.where(p['valid'][:m]&np.isfinite(p['y'][:m]),p['y'][:m],np.nan).astype(float); p['valid']=np.isfinite(p['y'])
    p['pid']=pid; p['n']=end; f=raw(pid,float(p['start_hour']))
    def onto(d,v):
        x=np.zeros(end); k=(d.i>=0)&(d.i<end)&v.notna(); np.add.at(x,d.i[k],v[k].astype(float)); return x
    n=f['n']; assert np.allclose(onto(n,n.carbs_g),p['D'])
    for c in MAC: p[c]=onto(n,n[c])
    p['mac_nan']=onto(n,n[list(MAC)].isna().any(axis=1).astype(float))
    # activite : valeur placee a la minute de FIN de l'intervalle (debut + duree) ; minutes sans donnee = 0 et act_n = 0
    a=f['a']; a=a.assign(i=a.i+(a.duration_s/60).round().astype(int))
    p['steps']=onto(a,a.step_count); p['kcal']=onto(a,a.active_Kcal); p['act_n']=onto(a,a.duration_s*0+1.); p['run']=onto(a,a.active_time_s.where(a.activity_type.isin(['WALKING','RUNNING']),0)/60)
    h=f['s']; h=h[h.heart_rate>0].assign(i=lambda d:d.i+5); p['hr']=onto(h,h.heart_rate); p['hr_n']=onto(h,h.heart_rate*0+1.)
    return p,s
def rows(s,period):
    t=s['t']; tr=s['split']=='train'; x=t[tr]; c6,c8=int(x[len(x)*60//100]),int(x[len(x)*80//100])
    if period=='P1': return np.flatnonzero(tr&(t+120<c6)),np.flatnonzero(tr&(t>=c6)&(t+120<c8))
    if period=='P2': return np.flatnonzero(tr&(t+120<c8)),np.flatnonzero(tr&(t>=c8))
    return np.flatnonzero(tr),np.flatnonzero(s['split']=='select')
def metrics(e,y,per):
    """e=prevision-cible ; per=erreur absolue de persistance."""
    m=100*np.mean(abs(e)/y); return dict(MARD=m,MAE=np.mean(abs(e)),RMSE=np.sqrt(np.mean(e**2)),biais=np.mean(e),ratio_persistance=m/(100*np.mean(per/y)),n=len(e))
def boot(err,day,seed=20261222,reps=2000):
    """err[pid]=(A,Href) tableaux (n,7) d'erreurs relatives en % avec NaN ; retourne delta et gain relatif par bloc d'horizons."""
    g=np.random.default_rng(seed); pt=[];bs=[]
    for pid in err:
        a,b=err[pid]; ok=np.isfinite(a)&np.isfinite(b); u,ix=np.unique(day[pid],return_inverse=True)
        S=np.zeros((3,len(u),7)); 
        for k,x in enumerate((np.where(ok,a,0),np.where(ok,b,0),ok.astype(float))): np.add.at(S[k],ix,x)
        w=np.vstack([np.ones(len(u)),g.multinomial(len(u),np.ones(len(u))/len(u),size=reps)]); q=np.einsum('rd,kdh->krh',w,S)
        bs.append(q[:2]/np.maximum(q[2],1))
    M=np.mean(bs,axis=0); return M,np.array(bs)   # M[bras, 0=observe|1..reps, horizon]
def resume(M,hs):
    j=[H.index(h) for h in hs]; a,b=M[0][:,j].mean(1),M[1][:,j].mean(1); d=a-b; g=100*(b-a)/b
    p=2*min((1+(d[1:]>=0).sum())/len(d),(1+(d[1:]<=0).sum())/len(d))
    return dict(MARD_bras=a[0],MARD_ref=b[0],delta_pt=d[0],delta_lo=np.quantile(d[1:],.025),delta_hi=np.quantile(d[1:],.975),gain_rel=g[0],gain_lo=np.quantile(g[1:],.025),gain_hi=np.quantile(g[1:],.975),p=min(1,p))
def holm(p):
    p=np.asarray(p,float); o=np.argsort(p); r=np.empty(len(p)); r[o]=np.minimum(1,np.maximum.accumulate(p[o]*(len(p)-np.arange(len(p))))); return r
