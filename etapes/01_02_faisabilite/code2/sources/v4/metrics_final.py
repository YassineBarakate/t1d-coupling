"""Double-precision retrospective scoring, physical replay and paired statistics."""
from itertools import product
from collections import defaultdict
from sklearn.metrics import average_precision_score
from finalbase import *
from validate_final import bands
from score_final import fetch

SHORT={"ZERO","FIXED","DIRECT_MATCH","SELECTED_SP","G2_D_SP","G2_HYBRID_SP","G3_FIXED","G3_SA","V3_saved","Ridge_ARX","Persistence"}
MH={"ZERO_MH","FIXED_MH","DIRECT_MATCH_MH","SELECTED_MH","G2_D_MH"}
METRIC=["MARD_pct","RMSE","MAE","bias","med_relative_pct","p10_relative_pct","p25_relative_pct","p75_relative_pct",
        "p90_relative_pct","p95_relative_pct","under5_pct","under7_pct","under10_pct","under12_pct","under20_pct",
        "max_abs","max_relative_pct"]
COUNT=["n","n_origins","n_valid_target","n_missing_target","n_predictions_available"]

def metrics(y,p):
    if not len(y):
        return {k:None for k in METRIC}
    e=p-y;aa=abs(e);m=100*aa/y
    vals=np.quantile(m,[.1,.25,.5,.75,.9,.95])
    return dict(MARD_pct=float(m.mean()),RMSE=float(np.sqrt(np.mean(e**2))),MAE=float(aa.mean()),bias=float(e.mean()),
         med_relative_pct=float(vals[2]),p10_relative_pct=float(vals[0]),p25_relative_pct=float(vals[1]),p75_relative_pct=float(vals[3]),
         p90_relative_pct=float(vals[4]),p95_relative_pct=float(vals[5]),max_abs=float(aa.max()),max_relative_pct=float(m.max()),
         **{f"under{x}_pct":float(100*np.mean(m<x)) for x in (5,7,10,12,20)})

def physics(a,r,b):
    f0=R/"physics_support"/(r["pid"]+".npz")
    with np.load(f0,allow_pickle=False) as z,np.load(ROOT/r["container"],allow_pickle=False) as c:
        assert np.array_equal(z["t"],a["t"])
        gp=c["plasma_knots"].astype(float);y=c["prediction"].astype(float)
        h=y.shape[1];q=z["q"][:,:h].astype(float)
        a0=z["initial_sensor"].astype(float);tau=float(z["tauC"])
        rho=np.exp(-5/tau);cr=1-tau*(1-rho)/5
        gs=a0.copy();mag=0.
        for j in range(h):
            gs=rho*gs+(1-rho-cr)*gp[:,j]+cr*gp[:,j+1]
            mag=max(mag,float(abs(y[:,j]-gs).max()))
        assert mag<4e-5 and gp.min()>0.
        a1,b1,c1=np.moveaxis(q,-1,0)
        re=gp[:,1:]-gp[:,:-1]+a1*gp[:,:-1]+b1*gp[:,1:]-c1
        cum=np.concatenate([np.zeros_like(gp[:,:1]),re.cumsum(1)],axis=1)
        out=[]
        for dur,scale in zip(z["durations"],z["scale"]):
            step=int(dur)//5
            if step>h:continue
            raw=cum[:,step:]-cum[:,:-step]
            for label,inside in b.items():
                v=raw[inside]
                rms=float(np.sqrt(np.mean(v*v)))
                out.append(dict(fit=r["fit"],pid=r["pid"],seed=r["seed"],arm=r["family"],fit_h=r["fit_h"],split=label,
                               duration=int(dur),n_origins=int(inside.sum()),n_integral_windows=v.size,
                               raw_RMS_mmol_L=rms,normalized_RMS=rms/float(scale),scale_mmol_L=float(scale),
                               raw_abs_P90=float(np.percentile(abs(v),90)),raw_abs_max=float(abs(v).max()),
                               exact_sensor_max=mag,plasma_min=float(gp[inside].min()),plasma_max=float(gp[inside].max()),
                               note="free spline Gp; all sub-interval starts aligned to knots, not integrator truncation"))
    return out
def flags(a,y,h):
    d=abs(y-a["anchor"]);j=list(H).index(h)
    return [("target",np.where(y<3.9,"low",np.where(y>10.,"high","usual"))),
         ("excursion",np.where(d<=1,"<=1",np.where(d<=3,"(1,3]",">3"))),
         ("night",np.where(a["night"],"night","day")),("recent_meal",np.where(a["recent_meal"]>0,"yes","no")),
         ("recent_bolus",np.where(a["recent_bolus"]>0,"yes","no")),
         ("future_meal",np.where(a["future_meal_at_h"][:,j],"recorded","none_recorded")),
         ("future_bolus",np.where(a["future_bolus_at_h"][:,j],"recorded","none_recorded")),
         ("availability",np.where(a["day_mask_fraction"]>=.9,"high","reduced"))]

def intervals(q,a,y,pred,tneed,choose,base):
    if not q or q["lo"] is None:return []
    n=q["nominal"]
    low=pred+q["lo"];high=pred+q["hi"];width=high-low
    below=(y<low);above=(y>high)
    e=width+2./(1-n)*(np.maximum(low-y,0)+np.maximum(y-high,0))
    out=[]
    for axis,lab in choose:
        for z in np.unique(lab[tneed]):
            m=tneed&(lab==z)
            out.append(dict(**base,axis=axis,regime=str(z),nominal=n,cal_n=q["n"],n=int(m.sum()),lo_offset=q["lo"],hi_offset=q["hi"],
                 coverage=float(np.mean(~(below[m]|above[m]))),below_rate=float(below[m].mean()),above_rate=float(above[m].mean()),
                 width=float(width[m].mean()),median_width=float(np.median(width[m])),interval_score=float(e[m].mean()),
                 exposure=q["exposure"]))
    return out

def v1_matched(index,targets,splits):
    anchors={(r["pid"],r["seed"],int(r["horizons"])):r for r in index
             if r["method"]=="DIRECT_MATCH" and r["seed"] in tuple(map(str,COMMON))}
    out=[];cache={}
    for r in index:
        if r["type"]!="HISTORICAL_REPLAY_INTERSECTION":continue
        yy,hh,actual=fetch(r)
        p=r["pid"];h=hh[0];j=h//5-1;a=targets[p]
        seeds=tuple(map(str,COMMON)) if r["seed"]=="deterministic" else (r["seed"],)
        for sd in seeds:
            k=(p,sd,h)
            if k not in anchors:continue
            if k not in cache:cache[k]=fetch(anchors[k])[0][:,0]
            yh=cache[k]
            for split,v in splits[p].items():
                g=v&a["mask"][:,j]&actual[:,0]
                if not g.any():continue
                z=a["y"][g,j]
                v1=metrics(z,yy[g,0]);v4=metrics(z,yh[g])
                out.append(dict(pid=p,horizon=h,split=split,V1_method=r["method"],V1_seed=r["seed"],V4_seed=sd,
                                n=int(g.sum()),union_origin_count=int(v.sum()),V1_MARD=v1["MARD_pct"],V4_MARD=v4["MARD_pct"],
                                V1_RMSE=v1["RMSE"],V4_RMSE=v4["RMSE"],delta_MARD_pp=v4["MARD_pct"]-v1["MARD_pct"],
                                status="descriptive on origin/time/target intersection only"))
    rows(R/"V1_V4_paired_intersection.csv",out)

def aggregate(index,targets,cal):
    cal_index={(q["fit"],q["pid"],q["seed"],q["horizon"],q["nominal"]):q for q in cal["quantiles"]}
    results=[];regs=[];ins=[];classes=[];errors=[];ds=[];phy=[]
    splits={p:bands(a) for p,a in targets.items()}
    simple=["train","select","cal","test"]
    work=0
    for r in index:
        a=targets[r["pid"]]
        p,hz,pvalid=fetch(r)
        assert len(a["t"])==len(p) and np.isfinite(p[pvalid]).all()
        cuts=splits[r["pid"]]
        method=r["method"]
        if r["type"]=="NEW_FIT" and r["family"] in ("ZERO","FIXED"):
            phy.extend(physics(a,r,cuts))
        for j,h in enumerate(hz):
            k=h//5-1;y=a["y"][:,k];v=a["mask"][:,k];pr=p[:,j];avail=pvalid[:,j]
            label={**{k:r[k] for k in ("pid","seed","family","fit_h","method","fit","protocol","type","source","container")},"horizon":h}
            for label0 in simple:
                for version in ("frozen","dst_revised"):
                    so=cuts[label0]&(a["revised"] if version=="dst_revised" else True)
                    need=so&v&avail
                    f1=metrics(y[need],pr[need])
                    n=int(need.sum());nobs=int((so&v).sum());n0=int(so.sum())
                    results.append(dict(**label,split=label0,registry=version,n=n,n_origins=n0,n_valid_target=nobs,
                          n_missing_target=n0-nobs,n_predictions_available=int((so&avail).sum()),coverage=n/max(n0,1),**f1))
                    work+=n
            tt=cuts["test"]&v&avail
            if not tt.any():continue
            aofficial=method in (SHORT|MH)
            rr=flags(a,y,h) if aofficial else []
            if aofficial:
                for ax,lab in rr:
                    for z in np.unique(lab[tt]):
                        keep=tt&(lab==z)
                        regs.append(dict(**label,axis=ax,label=str(z),n=int(keep.sum()),**metrics(y[keep],pr[keep])))
                for tag,actual,forecast,vote in (("low",y[tt]<3.9,pr[tt]<3.9,-pr[tt]),("high",y[tt]>10,pr[tt]>10,pr[tt])):
                    tp=int((actual&forecast).sum());fp=int((~actual&forecast).sum())
                    fn=int((actual&~forecast).sum());tn=int((~actual&~forecast).sum())
                    classes.append(dict(**label,threshold=tag,TP=tp,FP=fp,FN=fn,TN=tn,n=len(actual),
                         sensitivity=tp/(tp+fn) if tp+fn else None,specificity=tn/(tn+fp) if tn+fp else None,
                         precision=tp/(tp+fp) if tp+fp else None,
                         AUCPR=float(average_precision_score(actual,vote)) if actual.any() else None))
            if method in ("SELECTED_SP","SELECTED_MH"):
                origin=np.flatnonzero(tt)
                ee=100*abs(pr[tt]-y[tt])/y[tt]
                top=origin[np.argsort(ee)[-5:][::-1]]
                for i in top:
                    errors.append(dict(**label,origin=int(a["t"][i]),target_min=int(a["t"][i]+h),y=y[i],prediction=pr[i],
                           relative_pct=100*abs(pr[i]-y[i])/y[i],absolute=abs(pr[i]-y[i]),low=bool(y[i]<3.9)))
            if method in ("ZERO","FIXED","DIRECT_MATCH","Ridge_ARX","ZERO_MH","FIXED_MH","DIRECT_MATCH_MH","G3_SA","G3_FIXED"):
                e=pr[tt]-y[tt]
                days=pd.DataFrame(dict(day=a["t"][tt]//1440,n=1,rel=100*abs(e)/y[tt],sq=e**2)).groupby("day").sum()
                ds.extend(dict(pid=r["pid"],seed=r["seed"],method=method,horizon=h,day=int(day),**data.to_dict()) for day,data in days.iterrows())
            if r["protocol"]=="CAUSAL" and (r["type"]=="NEW_FIT" or method in ("SELECTED_SP","SELECTED_MH")):
                groups=[("all",np.full(len(y),"all"))]
                if rr:groups+=rr[:2]
                for level in (.8,.9,.95):
                    q=cal_index.get((r["fit"],r["pid"],r["seed"],h,level))
                    ins.extend(intervals(q,a,y,pr,tt,groups,label))
    m=pd.DataFrame(results)
    m.to_csv(ROOT/"V4_FINAL_BENCHMARK_ALL_HORIZONS.csv",index=False)
    variants=[("archived_seeds",m[m.type.str.startswith("HISTORICAL")].copy()),
              ("10_new",m[~m.type.str.startswith("HISTORICAL")].copy()),
              ("3_common",m[m.seed.isin(tuple(map(str,COMMON))+("deterministic",))].copy()),
              ("policy_locked",m[m.method.isin(("SELECTED_SP","SELECTED_MH"))].copy())]
    report=[];by=[];micro=[]
    allfields=["method","split","registry","horizon","protocol","type"]
    values=METRIC+COUNT+["coverage"]
    for label,df in variants:
        if label=="10_new":df=df[(df.source=="FINAL")&~df.fit.str.startswith("V1/")]
        if label=="archived_seeds":df=df[~df.source.eq("FINAL")|df.fit.str.startswith("V1/")]
        if df.empty:continue
        df=df[df.n.gt(0)]
        gp=df.groupby(allfields+["pid"],dropna=False)
        g=gp[values].mean().reset_index()
        g["seed_count"]=gp.seed.nunique().to_numpy()
        g["MARD_seed_SD"]=gp.MARD_pct.std(ddof=1).to_numpy()
        g["analysis_set"]=label
        by.append(g)
        mm=g.groupby(allfields)[values].mean().reset_index()
        mm["patient_count"]=g.groupby(allfields).pid.nunique().to_numpy()
        mm["MARD_patient_SD"]=g.groupby(allfields).MARD_pct.std(ddof=1).to_numpy()
        mm["analysis_set"]=label
        report.append(mm)
        for metric in ("MARD_pct","MAE","bias","RMSE"):
            df=df.assign(**{metric+"_sum":(df[metric]**(2 if metric=="RMSE" else 1))*df.n})
        out=df.groupby(allfields)[["n",*[k+"_sum" for k in ("MARD_pct","MAE","bias","RMSE")]]].sum().reset_index()
        for metric in ("MARD_pct","MAE","bias","RMSE"):
            out[metric]=(out[metric+"_sum"]/out.n)**(.5 if metric=="RMSE" else 1.)
        out["analysis_set"]=label
        micro.append(out.drop(columns=[k+"_sum" for k in ("MARD_pct","MAE","bias","RMSE")]))
    pd.concat(by,ignore_index=True).to_csv(ROOT/"V4_FINAL_PATIENT_RESULTS.csv",index=False)
    pd.concat(report,ignore_index=True).to_csv(ROOT/"V4_FINAL_MACRO_RESULTS.csv",index=False)
    pd.concat(micro,ignore_index=True).to_csv(R/"micro_results.csv",index=False)
    rows(ROOT/"V4_FINAL_REGIME_METRICS.csv",regs)
    rows(ROOT/"V4_FINAL_INTERVALS.csv",ins)
    rows(ROOT/"V4_FINAL_PHYSICS_METRICS.csv",phy)
    rows(R/"event_classification.csv",classes)
    rows(R/"worst_prediction_windows.csv",errors)
    pd.DataFrame(ds).to_csv(R/"paired_day_sufficient.csv.gz",index=False)
    paired(pd.DataFrame(ds))
    v1_matched(index,targets,splits)
    return dict(metric_rows=len(m),logical_valid_values_across_scoring_groups=work,regime_rows=len(regs),physics_rows=len(phy),interval_rows=len(ins))

def paired(d):
    rng=np.random.default_rng(20261204)
    sign=np.array(list(product((-1,1),repeat=4)))
    pairs=[tuple(q) for q in POLICY["stats"]["pairs"]]
    final=[]
    for kind,scope,pp in (("primary_SP_10","10",pairs),
                         ("primary_SP_common","3",pairs),
                         ("secondary_MH_10","10",[(a+"_MH",b+"_MH" if b!="Ridge_ARX" else b) for a,b in pairs]),
                         ("historical_G3_SA_fixed","3",[("G3_SA","G3_FIXED")])):
        out=[]
        for x,y in pp:
            for h in H:
                source=d[d.horizon.eq(h)]
                if scope=="3":source=source[source.seed.isin((*map(str,COMMON),"deterministic"))]
                a=source[source.method.eq(x)];b=source[source.method.eq(y)]
                key0=["pid","seed","day"]
                if (b.seed=="deterministic").all():
                    key0.remove("seed");b=b.drop(columns="seed")
                m=a.merge(b,how="inner",on=key0,suffixes=("_x","_y"),validate="one_to_one" if "seed" in key0 else "many_to_one")
                assert len(m)==len(a) and np.array_equal(m.n_x,m.n_y),(kind,x,y,h)
                p=m.groupby(["pid","day"])[["rel_x","rel_y","sq_x","sq_y","n_x"]].sum()
                means=[];errors=[];ma=[];mb=[];mc=[];md=[]
                for pid in PIDS:
                    s=p.loc[pid];v=s.to_numpy()
                    z=v.sum(0);means.append((z[0]-z[1])/z[-1])
                    errors.append((z[2]/z[-1])**.5-(z[3]/z[-1])**.5)
                    ma.append(z[0]/z[-1]);mb.append(z[1]/z[-1])
                    for z,f in ((v,mc),(s.groupby(s.index//2).sum().to_numpy(),md)):
                        zz=z[rng.integers(0,len(z),(1400,len(z)))].sum(1)
                        f.append((zz[:,0]-zz[:,1])/zz[:,-1])
                obs=float(np.mean(means));pval=float(np.mean(abs(sign@means/4)>=abs(obs)-1e-12))
                lo,hi=np.quantile(np.array(mc).mean(0),[.025,.975])
                l2,h2=np.quantile(np.array(md).mean(0),[.025,.975])
                out.append(dict(group=kind,A=x,B=y,horizon=h,n_patients=len(PIDS),days=len(p),n_origin_seed=int(m.n_x.sum()),
                           delta_MARD_pp=obs,delta_RMSE=float(np.mean(errors)),relative_error_reduction=-obs/np.mean(mb)*100,
                           CI_1d_low=lo,CI_1d_high=hi,CI_2d_low=l2,CI_2d_high=h2,p_exact=pval,patient_deltas=means))
        ix=np.argsort([j["p_exact"] for j in out])
        pv=np.array([j["p_exact"] for j in out])[ix]
        for z,p in zip(ix,np.minimum(1,np.maximum.accumulate(pv*np.arange(len(pv),0,-1)))):
            out[z]["p_Holm"]=float(p)
        final+=out
    rows(ROOT/"V4_FINAL_PAIRED_CONTRASTS.csv",final)
