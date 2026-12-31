
"""Right-closed historical tokens; independent target catalog for locked scoring."""
from dataclasses import replace
from functools import lru_cache
from g2 import *

GS=("SG","p2","ke","tauI","tauG","tauC")
STATE_SCALE=np.array([1.,1.,1.,.10,50.,50.])

def intervals(minutes):
    left=0; bins=[]
    for end,w in ((120,5),(360,15),(1440,60),(10080,360)):
        stop=min(end,minutes)
        for x in range(left,stop,w):bins.append((x//5,min(x+w,stop)//5))
        if minutes<=end:break
        left=end
    return bins[::-1]

def prefix_sum(x):
    return np.r_[0,np.cumsum(x,dtype=float)]

def tokenise(p,t,length,mode="common"):
    arr=np.asarray(p["y"]);ok=np.asarray(p["valid"],bool)&np.isfinite(arr)
    idx=t//5
    newest=np.maximum.accumulate(np.where(ok,np.arange(len(ok)),-1000000))
    a,b=np.array(intervals(length)).T
    end=idx[:,None]-a+1; begin=idx[:,None]-b+1
    e=end.clip(0,len(arr)); s=begin.clip(0,len(arr))
    good=prefix_sum(ok)[e]-prefix_sum(ok)[s]
    avg=(prefix_sum(np.where(ok,arr,0))[e]-prefix_sum(np.where(ok,arr,0))[s])/good.clip(min=1)
    last=e-1
    age=np.where(last>=0,last-newest[last.clip(min=0)],1000000)
    out=[avg,good/(b-a),np.clip(np.log1p(age*5)/np.log(1441),0,1)]
    if mode=="common" and "B" in p:
        high=t[:,None]-a*5+1;low=t[:,None]-b*5+1
        for field,strength in (("B",2.),("D",20.),("u",1.)):
            aa=high.clip(0,p["n"]);bb=low.clip(0,p["n"])
            win=(prefix_sum(p[field])[aa]-prefix_sum(p[field])[bb])
            if field=="u":win=win*60/np.maximum(1,aa-bb)
            else:win=np.log1p(win/strength)
            out.append(win)
    else:
        out.extend([np.zeros_like(avg)]*3)
    return np.stack(out,axis=-1).astype(np.float32)

def synth_context(p,t,anchor,z,mode="common"):
    t=np.asarray(t)
    hh=(p.get("start_hour",0)*60+t)%(24*60)
    phi=2*np.pi*hh/1440
    hist=np.array([-3,-2,-1,0])+t[:,None]//5
    partial=np.nan_to_num(p["y"][np.maximum(hist,0)],nan=0.)
    delta=(anchor-partial[:,0])/2
    records=[np.sin(phi),np.cos(phi),delta]
    if mode=="common" and "B" in p:
        for field in ("D","B"):
            last=np.maximum.accumulate(np.where(p[field]>0,np.arange(p["n"]),-1000000))
            records.append(np.clip(np.log1p(t-last[t])/np.log(1441),0,1))
            for width,scale in [(30,20. if field=="D" else 2.),(120,30. if field=="D" else 3.)]:
                c=prefix_sum(p[field])
                records.append(np.log1p((c[t+1]-c[(t+1-width).clip(min=0)])/scale))
        records.extend([z[t,k]/STATE_SCALE[k] for k in range(6)])
    else:
        records.extend([np.zeros_like(delta)]*12)
    return np.column_stack(records).astype(np.float32)

class Windows:
    """Fit access excludes all TEST labels, including the trajectory targets."""
    def __init__(self,p,cohort,length,mode="common",include_test=False):
        self.cohort=cohort;self.pid=p["pid"];self.p=p;self.length=length;self.mode=mode
        path=R/"registries"/cohort/(self.pid+".npz")
        with np.load(path) as src:
            self.t=src["t"];self.split=src["split"];self.revised=src["revised"]
        self.ind={l:np.flatnonzero(self.split==l) for l in ("train","val","test")}
        self.raw_token=tokenise(p,self.t,length,mode)
        self.anchor=np.asarray(p["y"][self.t//5],dtype=np.float32)
        self.z=f.cascade(p) if "B" in p else np.zeros((len(p["y"])*5,6))
        self.ctx=synth_context(p,self.t,self.anchor,self.z,mode)
        self.y=np.zeros((len(self.t),24),np.float32)
        self.mask=np.zeros_like(self.y,dtype=bool)
        allowed=np.arange(len(self.t)) if include_test else np.flatnonzero(self.split!="test")
        ix=self.t[allowed,None]//5+np.array(STEPS)//5
        observed=p["y"][ix]
        valid=p["valid"][ix]&np.isfinite(observed)
        # No intermediate target crossing the split; the final 120min endpoint lies within the registered block.
        self.y[allowed]=np.where(valid,observed,0)
        self.mask[allowed]=valid
        self.ic=torch.as_tensor(self.anchor,device=DEVICE)
        self.target=torch.as_tensor(self.y,device=DEVICE)
        self.valid=torch.as_tensor(self.mask,device=DEVICE)
        self.cache={};self.ps={}
        self.baseline=np.clip(self.anchor+f.K.tauC*(p["y"][self.t[:,None]//5+np.array([-3,-2,-1,0])]@
                                      np.array([-.06,-.02,.02,.06])),.1,30)
        self.baseline=np.where(np.isfinite(self.baseline),self.baseline,np.maximum(.1,self.anchor))
    def normalize(self, idx):
        tmax=int(self.t[idx].max())
        useful=self.p["valid"][:tmax//5+1]
        values=self.p["y"][:tmax//5+1][useful]
        c=float(np.mean(values));s=float(max(np.std(values),.3))
        e=self.y[idx]-self.anchor[idx,None]
        good=self.mask[idx]
        denom=np.maximum(1,good.sum(0))
        scales=np.sqrt(np.where(good,e**2,0).sum(0)/denom).clip(.08)
        mu=self.ctx[idx].mean(0)
        sd=np.maximum(.05,self.ctx[idx].std(0))
        return dict(center=c,scale=s,endpoint_scale=scales.tolist(),ctx_mean=mu.tolist(),ctx_scale=sd.tolist(),max_train_min=tmax)
    def transform(self,normal):
        signature=key(normal)
        if signature not in self.cache:
            x=self.raw_token.copy()
            x[:,:,0]=np.where(x[:,:,1]>0,(x[:,:,0]-normal["center"])/normal["scale"],0)
            c=(self.ctx-np.array(normal["ctx_mean"]))/np.array(normal["ctx_scale"])
            self.cache[signature]=(torch.as_tensor(x,device=DEVICE),torch.as_tensor(c,device=DEVICE,dtype=torch.float32))
        return self.cache[signature]

def parameters(pid,cal):
    d=pd.read_csv(G1/"results/calibration_estimates.csv",dtype={"pid":str})
    row=d[d.pid.eq(pid)&d.variant.eq(cal)].iloc[0]
    theta=np.array([row.kappa_I,row.kappa_M,row.G_ref],dtype=np.float32)
    kin=replace(f.K,**{k:float(row[k]) for k in GS})
    return theta,kin

def make_B(raw,ps):
    metadata=pd.read_csv(G1/"results/cohort_eligibility.csv",dtype={"pid":str})
    keep=metadata.loc[metadata.predictive_screen,"pid"].tolist()
    results=[];pfiles={}
    for pid in keep:
        src=raw[pid]["Glucose"].dropna(subset=["time","quantity"]).sort_values("time")
        anchor=src.time.min().floor("5min")
        length=int((src.time.max().ceil("5min")-anchor).total_seconds()//300)+1
        src=src.assign(bin=np.ceil((src.time-anchor).dt.total_seconds()/300).astype(int))
        cuts=[int(length*.6),int(length*.8),length]
        grouped=src.groupby("bin").quantity
        summary=grouped.agg(["median","min","max"])
        unambig=summary.index<cuts[0]
        fconf=float(np.mean((summary.loc[unambig,"max"]-summary.loc[unambig,"min"])>1.))
        y=np.full(length,np.nan)
        y[summary.index]=summary["median"]
        v=(y>2.2)&(y<22.2)&np.isfinite(y)
        initial_cut=cut=cuts[0]
        if pid in ps:
            astart=lo_time(raw[pid])
            end=astart+pd.to_timedelta(ps[pid]["cuts"][0],unit="min")
            cut=min(cut,int((end-anchor).total_seconds()//300)+1)
        arr=np.arange(23,length-24)
        history=(prefix_sum(v)[arr+1]-prefix_sum(v)[arr-23])==24
        arr=arr[history]
        zones=np.repeat("gap",len(arr)).astype("U5")
        for name,low,hi in (("train",0,cut),("val",initial_cut,cuts[1]),("test",cuts[1],cuts[2])):
            zones[(arr>=low)&(arr+24<hi)]=name
        good=(zones!="gap")
        arr=arr[good];zones=zones[good]
        counts={r:int((zones==r).sum()) for r in ("train","val","test")}
        eligible=fconf<=.02 and min(counts.values())>=100
        results.append(dict(pid=pid,admissible=eligible,conflicting_bin_fraction_TRAIN=fconf,
                            gap_A_protection_bins=int(initial_cut-cut),**counts,
                            reason="ambiguous overlapping samples" if fconf>.02 else ("coverage" if not eligible else "CGM validated")))
        if not eligible:continue
        folder=R/"registries/B"
        folder.mkdir(parents=True,exist_ok=True)
        saved_npz(folder/(pid+".npz"),t=5*arr,split=zones,revised=np.ones(len(arr),bool),y=y,v=v,start_hour=anchor.hour+anchor.minute/60)
    rows("cohort_B_eligibility.csv",results)
    return results

def patient_B(pid):
    with np.load(R/"registries/B"/(pid+".npz")) as source:
        return dict(pid=pid,y=source["y"],valid=source["v"],n=len(source["y"])*5,start_hour=float(source["start_hour"]))

def prepare():
    setup()
    ps=clinical()
    manifest=read(G1/"MANIFEST_SHA256.json")
    assert len(manifest["entries"])==2355
    for item in manifest["entries"]:
        file=G1/item["path"]
        assert file.stat().st_size==item["size"] and digest(file)==item["sha256"],item["path"]
    kit=ROOT/"kit"
    for file,entry in read(kit/"KIT_MANIFEST_SHA256.json")["files"].items():
        assert (kit/file).stat().st_size==entry["bytes"] and digest(kit/file)==entry["sha256"]
    frozen=R/"registries/A"
    frozen.mkdir(parents=True,exist_ok=True)
    seen=[]
    for pid,p in ps.items():
        g1=G1/"results/targets"/(pid+".npz")
        v2=V2/"results/runsB/P6"/pid/"targets.npz"
        with np.load(g1) as a,np.load(v2) as b:
            t,s,valid,y,rev=[a[k] for k in ("t","split","mask","y","revised")]
            for k in ("t","split","mask","y"):assert np.array_equal(a[k],b[k])
        inds=t[:,None]//5+np.array(H)//5
        assert np.array_equal(p["valid"][inds],valid) and np.array_equal(np.nan_to_num(p["y"][inds]),y)
        for zz in ("train","val","test"):
            g=t[s==zz]; bounds={"train":(0,p["cuts"][0]),"val":tuple(p["cuts"]),"test":(p["cuts"][1],p["n"])}
            assert g.min()>=bounds[zz][0] and g.max()+120<=bounds[zz][1]
        saved_npz(frozen/(pid+".npz"),t=t,split=s,revised=rev)
        for length in PLAN["histories"]:
            tok=tokenise(p,t,length)
            for sp in ("train","val","test"):
                ix=s==sp
                seen.append(dict(cohort="A",pid=pid,length_min=length,split=sp,origins=int(ix.sum()),
                     complete=int(np.sum(np.all(tok[ix,:,1]==1,axis=1))),
                     available_frac=float(tok[ix,:,1].mean()),partial_history_retained=True))
    bb=make_B(raw_data(),ps)
    for x in bb:
        if x["admissible"]:
            for sp in ("train","val","test"):
                seen.append(dict(cohort="B",pid=x["pid"],length_min=120,split=sp,origins=x[sp],complete=x[sp],available_frac=1.))
    rows("origin_coverage.csv",seen)
    meta(ROOT/"G2_INPUT_PROVENANCE.json",dict(raw=dict(file=str(RAW),bytes=RAW.stat().st_size,sha256=digest(RAW),version="V1.0.4 filename and DataCite V1.0.2",license="CC BY 4.0 from G1 audit"),
                     kit=read(kit/"KIT_MANIFEST_SHA256.json")["files"],G1=dict(path=str(G1),files_valid=2355,manifest=digest(G1/"MANIFEST_SHA256.json")),
                     V3=dict(path=str(V3),manifest=digest(V3/"DELIVERY_MANIFEST.json")),registry=dict(path=str(REGISTRY),sha256=REG_SHA),
                     environment=f.environment(),cuda_probe=float(torch.ones((8,8),device=DEVICE).sum().item())))
    meta(R/"feature_schema.json",dict(seq=["mean_valid_cgm","observed_fraction","age_last_measure","bolus_log_amount","meal_log_amount","mean_basal_U_h"],
                     context="time, past slope, past event recency/totals and six reduced cascade components for both A direct and physiological; B only CGM/time",
                     fill="missing CGM becomes neutral standardized value plus observed fraction and age; no CGM target interpolation",
                     time_index="relative minute right-closed",ages="log1p(5min age) / log(1441)",stats="fit prefix only"))
    log("P0_prepared",registry_A=67544,admissible_B=sum(r["admissible"] for r in bb))
if __name__=="__main__":prepare()
