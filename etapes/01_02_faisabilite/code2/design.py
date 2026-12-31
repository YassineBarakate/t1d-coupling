"""Fixed design and causal right-closed multiresolution intervals."""
import numpy as np
import pandas as pd
from protect import ROOT, save
from stage_inputs import PIDS

H = (5,10,15,30,60,90,120)
HI = np.array(H)//5-1
LENGTHS = (30,60,120,180,240,360,1440,10080)
SEEDS = (149,263,397,431,587,641,733,829,947,1019)
MILESTONES = (1,5,10,20,36,60,100,150,200)
PERIODS = ("P1","P2")

def cuts(s):
    t = s["t"][s["split"]=="train"]
    assert np.all(np.diff(t)>0)
    return int(t[len(t)*60//100]),int(t[len(t)*80//100])

def rows(s, period):
    t=s["t"]
    tr=s["split"]=="train"
    c60,c80=cuts(s)
    if period=="P1":
        return np.flatnonzero(tr & (t+120<c60)),np.flatnonzero(tr & (t>=c60) & (t+120<c80))
    if period=="P2":
        return np.flatnonzero(tr & (t+120<c80)),np.flatnonzero(tr & (t>=c80))
    if period=="FULL":
        return np.flatnonzero(tr),np.empty(0,dtype=int)
    raise ValueError(period)

def intervals(length):
    assert length in LENGTHS
    intervals=[]
    for lo,hi,step in ((0,120,5),(120,360,15),(360,1440,60),(1440,10080,360)):
        intervals.extend((i,i+step) for i in range(lo,min(hi,length),step))
    return np.array(intervals[::-1])

def bins(p,t,length):
    """For each (t-b,t-a], six glucose/availability channels, bolus U, meal g, basal U and source coverage."""
    a,b=intervals(length).T
    def sums(val,low,high):
        cs=np.r_[0.,np.cumsum(val,dtype=float)]
        return cs[high]-cs[low]
    t=np.asarray(t,np.int64)
    idx=t[:,None]//5
    y=p["y"];valid=p["valid"]&np.isfinite(y)
    v=np.where(valid,y,0.)
    lo=(idx-b//5+1).clip(0,len(y));hi=(idx-a//5+1).clip(0,len(y))
    count=sums(valid,lo,hi)
    last=np.maximum.accumulate(np.where(valid,np.arange(len(y)),-1))[np.maximum(hi-1,0)]
    first=np.minimum.accumulate(np.where(valid,np.arange(len(y)),len(y))[::-1])[::-1][np.minimum(lo,len(y)-1)]
    found=count>0
    end=np.where(found,y[last.clip(0)],0.)
    begin=np.where(found,y[first.clip(max=len(y)-1)],0.)
    slope=np.where(count>=2,(end-begin)/np.maximum(1,5*(last-first)),0.)
    ml=(t[:,None]-b+1).clip(0,len(p["u"]));mh=(t[:,None]-a+1).clip(0,len(p["u"]))
    dur=mh-ml
    x=np.stack([end,sums(v,lo,hi)/count.clip(1),slope,found,count/((b-a)/5),count>=2,
                sums(p["B"],ml,mh),sums(p["D"],ml,mh),sums(p["u"],ml,mh),dur/(b-a)],axis=-1)
    assert np.isfinite(x).all()
    return x.astype(np.float32),count,dur

def normalized_bins(raw,norm):
    x=raw.copy()
    x[:,:,:2]=np.where(x[:,:,3:4]>0,(x[:,:,:2]-norm["center"])/norm["scale"],0.)
    x[:,:,2]*=5/norm["scale"]
    x[:,:,6:9]=np.log1p(np.maximum(0,x[:,:,6:9])/np.array([2.,20.,1.]))
    return x

def patient(pid):
    def load(kind):
        with np.load(ROOT/f"inputs/train/{pid}_{kind}.npz",allow_pickle=False) as z:
            return dict(z)
    p,s=load("clinical"),load("support")
    p.update(pid=pid,n=len(p["u"]),unreliable=np.load(ROOT/f"inputs/train/{pid}_unreliable.npy"))
    return p,s

def preflight_data():
    import v5_final as v5
    hist=[];counts=[];dense=[]
    for pid in PIDS:
        p,s=patient(pid);t=s["t"];m=s["mask"]
        v5.verify_support(ROOT,pid,p,s)
        assert set(s["split"])=={"train"} and t.max()+120<=p["train_end"]
        for period in ("FULL",*PERIODS):
            fit,val=rows(s,period)
            parts=[("fit",fit)]
            if len(val):
                assert t[fit[-1]]+120<t[val[0]]
                parts.append(("validation",val))
            for label,rr in parts:
                c60,c80=cuts(s)
                counts.append(dict(patient=pid,period=period,subset=label,origins=len(rr),c60=c60,c80=c80,
                                   first=t[rr[0]],last=t[rr[-1]],last_possible_target=t[rr[-1]]+120))
                dense.append(dict(patient=pid,period=period,subset=label,origins=len(rr),valid7=int(m[rr][:,HI].sum()),
                             valid24=int(m[rr].sum()),no_valid=int((~m[rr].any(1)).sum()),
                             **{f"n_{5*(i+1)}":int(m[rr,i].sum()) for i in range(24)}))
        for length in LENGTHS:
            _,n,duration=bins(p,t,length)
            for period in (*PERIODS,"FULL"):
                for label,rr in zip(("fit","validation"),rows(s,period)):
                    if len(rr)==0: continue
                    n1=n[rr];dt=duration[rr].sum(1)
                    hist.append(dict(patient=pid,period=period,subset=label,window_min=length,origins=len(rr),
                         observed_glucose_measurements=int(n1.sum()),empty_bins=int((n1==0).sum()),
                         missing_fraction=float(1-n1.sum()/(len(rr)*length/5)),mean_covered_min=float(dt.mean()),
                         min_covered_min=int(dt.min()),max_covered_min=int(dt.max()),
                         complete_fraction=float((n1.sum(1)==length//5).mean()),
                         eligible_secondary=int(((dt==length)&(n1.sum(1)>=.8*length/5)).sum())))
    agg=pd.DataFrame(counts).groupby(["period","subset"]).origins.sum()
    assert [agg[k] for k in (("P1","fit"),("P1","validation"),("P2","fit"),("P2","validation"),("FULL","fit"))]==[24179,7996,32271,8094,40461]
    df=pd.DataFrame(dense)
    assert df.loc[df.period=="FULL",["valid7","valid24","no_valid"]].sum().tolist()==[281748,964400,21]
    splits=pd.read_csv(ROOT/"inputs/support_audit.csv").groupby("split").origins.sum().to_dict()
    assert splits==dict(train=40461,select=8067,cal=5440,test=13489)
    assert sorted(pd.read_csv(ROOT/"evidence/history/V4_FINAL_RUN_LEDGER.csv").seed.unique())==list(SEEDS)
    for name,tab in (("DENSE_TARGETS_AUDIT",df),("TEMPORAL_FOLDS",pd.DataFrame(counts)),("HISTORY_WINDOWS_AUDIT",pd.DataFrame(hist))):
        tab.to_csv(ROOT/(name+".csv"),index=False)
    save(ROOT/"qa/data.json",dict(status="PASS",partitions_from_registry=splits,seeds=list(SEEDS),verified_train_targets=True))
if __name__=="__main__":
    preflight_data()

