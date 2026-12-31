
"""Paired calibration and inverse analyses on V3's chronological train support."""
from dataclasses import asdict,replace
from scipy.optimize import minimize,least_squares
from threadpoolctl import threadpool_limits
from g1 import *
from direct_v3 import DifferentialFit,propagate,profile_initial,initial
from common import root_tiles,val_ep
from physics_g1 import inputs,predict_state,rule_state

BOUNDS=np.log(np.array(f.CONFIG["gain_bounds"]))
NAMES=("kappa_I","kappa_M","G_ref")
KN=PLAN["calibration"]["kinetic_names"]

def values(row):
    return np.array([row[k] for k in NAMES],float)

def spans_for(p,size=None):
    tiles=root_tiles(p)
    groups=np.split(tiles,np.flatnonzero(np.diff(tiles)!=720)+1)
    spans=[(g[0],g[-1]+720) for g in groups]
    if size is not None:
        spans=[(i,min(i+size,b)) for a,b in spans for i in range(a,b,size)]
    return spans

def system(p,spans,k=f.K,weight=None,z=None):
    m=DifferentialFit(p,f.cascade(p,k) if z is None else z,spans,k=k,weights=weight)
    old=-1
    for coordinates,u,q,y,w in m.parts:
        if coordinates[0]==old:w[0]=0
        old=coordinates[-1]
    m.n=int(sum(np.count_nonzero(row[-1]) for row in m.parts))
    m.den=float(sum(row[-1].sum() for row in m.parts))
    return m

def val_mse(p,k,theta):
    spans=val_ep(p,f.cascade(p,k))["starts"]
    m=system(p,[(v,v+360) for v in spans],k)
    den,sq=0,0.
    for _,u,q,y,w in m.parts:
        weight=w.copy();weight[7:]=0
        ic=profile_initial(theta,u,q,y,weight,k.SG,k.tauC,k.tauG)
        z,_=propagate(theta,u,q,ic,k.SG,k.tauC,k.tauG)
        sq+=np.dot(w[7:],(z[7:]-y[7:])**2)
        den+=w[7:].sum()
    return float(sq/den)

def fit(m,seed,category,tag,base=None,fixed=None,penalty=None,solver="direct",validation=None):
    folder=R/"calibration_runs"/m.pid/category/tag
    xi=initial(seed) if base is None else np.array(base)
    anchors={} if fixed is None else fixed
    ident=fingerprint("calibration",m.pid,seed,category,tag,xi.tolist(),anchors,
                      asdict(m.k),m.n, None if penalty is None else [penalty[0],list(penalty[1])])
    if (folder/"done.json").exists() and read(folder/"done.json")["identity"]==ident:
        return read(folder/"done.json")
    clock=time.perf_counter()
    xx=np.log(xi)
    for j,v in anchors.items():xx[j]=np.log(v) if v else -np.inf
    free=[j for j in range(3) if j not in anchors]
    hist=[]
    def calculate(q):
        x=xx.copy();x[free]=q
        a,g=m.evaluate(x)
        if penalty is not None:
            strength,co=penalty
            dev=x[:2]-co
            a+=strength*(dev@dev)
            g[:2]+=2*strength*dev
        hist.append(dict(evaluation=len(hist),objective=a,grad_I=g[0],grad_M=g[1],grad_ref=g[2],
                         **dict(zip(NAMES,np.exp(x)))))
        return a,g[free]
    if solver=="nls":
        def residual(q):
            x=xx.copy();x[free]=q
            _,_,parts=m.evaluate(x,True)
            return np.concatenate([pred-y for t,pred,y,j,ic in parts])
        rr=least_squares(residual,xx[free],bounds=BOUNDS[free].T,ftol=1e-9,gtol=1e-7,xtol=1e-9,max_nfev=55)
    else:
        rr=minimize(calculate,xx[free],method="L-BFGS-B",bounds=BOUNDS[free],jac=True,
                    options=dict(ftol=1e-11,gtol=1e-7,maxiter=75,maxls=20))
    calculate(rr.x)
    xx[free]=rr.x
    loss,g,parts=m.evaluate(xx,True)
    vx=np.exp(xx)
    gradient=np.array([hist[-1]["grad_I"],hist[-1]["grad_M"],hist[-1]["grad_ref"]])
    pg=np.max(abs(xx[free]-np.clip(xx[free]-gradient[free],*BOUNDS[free].T)))
    v=val_mse(validation,m.k,vx)**.5 if validation is not None else None
    row=dict(identity=ident,phase="G1C",method=solver,pid=m.pid,category=category,tag=tag,seed=seed,
             seconds=time.perf_counter()-clock,device="CPU",status="COMPLETED" if np.isfinite(loss) else "FAILED",
             optimizer_success=bool(rr.success),evaluations=int(rr.nfev),stop=str(rr.message),mse=loss,n=m.n,
             gradient_I=g[0],gradient_M=g[1],projected_gradient=pg,at_lower_I=bool(vx[0]<=1.00001e-4),
             validation_RMSE=v,**dict(zip(NAMES,vx)),**asdict(m.k))
    folder.mkdir(exist_ok=True,parents=True)
    pd.DataFrame(hist).to_csv(folder/"history.csv",index=False)
    stamp,forecast,target=[np.concatenate([x[j] for x in parts]) for j in range(3)]
    save_run(folder,row,dict(theta=vx,initials=np.asarray([x[-1] for x in parts]),t=stamp,
                             prediction=forecast,observed=target,projected_gradient=pg))
    return read(folder/"done.json")

def best(rows):
    return min(rows,key=lambda r:r["mse"])

def condition(m,row,p=None,active_name=None):
    theta=values(row);k=m.k
    _,_,parts=m.evaluate(np.log(theta),True)
    low=[]
    svj=[]
    for (_,u,q,y,w),(_,pred,_,J,ic) in zip(m.parts,parts):
        ok=w>0
        active=(ic>.1+1e-8)&(ic<40-1e-8)
        nuis=J[:,3:][:,active]
        v=J[:,:3]
        if active_name and p:
            ndata=[]
            for direction in (-1,1):
                pert=replace(k,**{active_name:getattr(k,active_name)*np.exp(.0001*direction)})
                if not hasattr(m,"perturbed"):
                    m.perturbed={}
                if (active_name,direction) not in m.perturbed:
                    m.perturbed[(active_name,direction)]=(pert,f.cascade(p,pert))
                pert,z=m.perturbed[(active_name,direction)]
                coords=parts[len(low)][0]
                raw_z=z[np.arange(m.parts[len(low)][0][0],m.parts[len(low)][0][-1]+1)]
                x0=.5*(raw_z[:-1,3]+raw_z[1:,3]); q0=.5*(raw_z[:-1,5]+raw_z[1:,5])
                ndata.append(propagate(theta,x0,q0,ic,pert.SG,pert.tauC,pert.tauG)[0][ok])
            v=np.column_stack([v,(ndata[1]-ndata[0])/.0002])
        low.append(v-nuis@np.linalg.lstsq(nuis,v,rcond=None)[0] if nuis.shape[1] else v)
        svj.append(J[:,:2])
    all_j=np.concatenate(low)
    base=np.concatenate(svj)
    other=all_j[:,2:]
    projected=all_j[:,:2]-other@np.linalg.lstsq(other,all_j[:,:2],rcond=None)[0]
    _,s,dirs=np.linalg.svd(projected,full_matrices=False)
    return dict(pid=m.pid,category=row["category"],tag=row["tag"],I_cond_RMS=np.sqrt(np.mean(base[:,0]**2)),
                M_cond_RMS=np.sqrt(np.mean(base[:,1]**2)),I_projected_RMS=np.sqrt(np.mean(projected[:,0]**2)),
                M_projected_RMS=np.sqrt(np.mean(projected[:,1]**2)),smallest_singular=s[-1],largest_singular=s[0],
                condition=s[0]/max(s[-1],1e-15),weak_I=dirs[-1,0],weak_M=dirs[-1,1],kinetic_nuisance=active_name)

def choose_kinetics(p,spans,nominal):
    responses=[]
    for name in KN:
        for fac in (.8,1.2):
            k=replace(f.K,**{name:getattr(f.K,name)*fac})
            m=system(p,spans,k)
            result=fit(m,149,"kinetics",f"{name}_{fac}",values(nominal),validation=p)
            responses.append(dict(**result,parameter=name,factor=fac))
    for name,fac in [("ke",1.5/f.K.ke),("tauC",1.6),("tauC",.65),("tauG",1.5)]:
        k=replace(f.K,**{name:getattr(f.K,name)*fac})
        r=fit(system(p,spans,k),149,"stress_kinetic",f"{name}_{fac:.4g}",values(nominal),validation=p)
        responses.append(dict(**r,parameter=name,factor=fac))
    for frac in (.8,1.2):
        r=fit(system(p,spans),149,"Gref_profile",str(frac),values(nominal),
              fixed={2:float(values(nominal)[2]*frac)},validation=p)
        responses.append(dict(**r,parameter="Gref",factor=frac))
    return responses

def pooled(models,ind,ps):
    initial_x=np.mean([np.log(values(v)) for v in ind.values()],axis=0)
    hist=[]
    def cost(x):
        raw=[m.evaluate(x) for m in models.values()]
        loss=float(np.mean([v[0] for v in raw]))
        gradient=np.mean([v[1] for v in raw],axis=0)
        hist.append([loss,*np.exp(x)])
        return loss,gradient
    t0=time.perf_counter()
    opt=minimize(cost,initial_x,jac=True,method="L-BFGS-B",bounds=BOUNDS,options=dict(maxiter=75,ftol=1e-11,gtol=1e-7))
    root=R/"pooled"
    root.mkdir(exist_ok=True)
    save_run(root,dict(status="COMPLETED",pid="ALL",phase="G1C",method="C3_shared",device="CPU",seconds=time.perf_counter()-t0,
                      identity=fingerprint("calibration","C3_shared"),evaluations=int(opt.nfev),stop=str(opt.message)),
             dict(theta=np.exp(opt.x),history=np.array(hist)))
    cs={}
    trials=[]
    for pid in PIDS:
        trial=[]
        for strength in PLAN["calibration"]["coupled_pool"]:
            row=fit(models[pid],149,"pool",str(strength),values(ind[pid]),penalty=(strength,opt.x[:2]),validation=ps[pid])
            trial.append(row)
            trials.append(dict(**row,strength=strength))
        win=min(trial,key=lambda r:r["validation_RMSE"])
        cs[pid]=[dict(**dict(zip(NAMES,np.exp(opt.x))),pid=pid,variant="C3_shared",free_parameters_cohort=3,
                      validation_RMSE=val_mse(ps[pid],f.K,np.exp(opt.x))**.5),
                 dict(**win,variant="C3",free_parameters_cohort=12)]
    return cs,trials

def calibration():
    plan()
    ps=patients()
    models={}
    nom={}
    mult=[]
    sensitivity=[]
    staged={}
    coeff=[]
    nls=[]
    for pid in PIDS:
        p=ps[pid];spans=spans_for(p)
        models[pid]=m=system(p,spans)
        guess=[fit(m,s,"main",str(s),validation=p) for s in STARTS]
        mult.extend(guess)
        nom[pid]=row=best(guess)
        classical=[fit(m,s,"NLS",str(s),solver="nls",validation=p) for s in SEEDS]
        nls.extend(classical)
        response=choose_kinetics(p,spans,row)
        sensitivity.extend(response)
        staged[pid]=response
        coeff.append(condition(m,row))
        log("inverse_calibration_patient",pid=pid,fit_count=len(mult)+len(sensitivity)+len(nls),
                              gainI=row["kappa_I"],gainM=row["kappa_M"])
    possible=pd.DataFrame(sensitivity)
    candidates=possible[possible.category.eq("kinetics")].copy()
    candidates["ratio"]=candidates.validation_RMSE/candidates.pid.map({pid:r["validation_RMSE"] for pid,r in nom.items()})
    choice=candidates.groupby(["parameter","factor"]).ratio.mean().idxmin()[0]
    theta_rows=[]
    for pid in PIDS:
        p=ps[pid]; best_fit=nom[pid]
        for s in SEEDS:
            ck=torch.load(V3/"results/forecast"/pid/"V3_MH"/str(s)/"checkpoint.pt",map_location="cpu",weights_only=False)
            th=np.array(ck["config"]["theta"])
            theta_rows.append(dict(pid=pid,variant="C0",seed=s,validation_RMSE=val_mse(p,f.K,th)**.5,
                                 **dict(zip(NAMES,th)),**asdict(f.K),free_parameters_cohort=0))
        theta_rows.append(dict(**best_fit,variant="C1",free_parameters_cohort=12))
        x=min((z for z in staged[pid] if z["parameter"]==choice and z["category"]=="kinetics"),
              key=lambda r:r["validation_RMSE"])
        selected=x if x["validation_RMSE"]<=.99*best_fit["validation_RMSE"] else best_fit
        theta_rows.append(dict(**selected,variant="C2",tested_kinetic=choice,
                               kinetic_selected=selected is not best_fit,free_parameters_cohort=16))
        if selected is not best_fit:
            k=replace(f.K,**{name:selected[name] for name in KN})
            coeff.append(condition(system(p,spans_for(p),k),selected,p,choice))
    pooled_cfg,pool_candidates=pooled(models,nom,ps)
    for rows in pooled_cfg.values():theta_rows.extend(rows)
    table("inverse_multistart.csv",mult+nls)
    table("kinetic_sensitivity.csv",sensitivity+pool_candidates)
    table("calibration_estimates.csv",theta_rows)
    table("projected_sensitivities.csv",coeff)
    meta(R/"calibration_lock.json",dict(global_candidate=choice,threshold=.01,evidence="prefix-state validation on V3 same contiguous support",
                                        optimized="TRAIN",selected="VALIDATION"))

def run(phase):
    if phase=="pilot":
        p=patients()["PAT2"]
        spans=spans_for(p)
        m=system(p,spans)
        r=fit(m,149,"pilot","smoke",validation=p)
        prior=pd.read_csv(V3/"results/direct_main_fit.csv",dtype={"pid":str})
        y=prior[prior.pid.eq("PAT2")].mse.min()
        assert abs(r["mse"]-y)<1e-7
        meta(R/"inverse_pilot.json",dict(ms_delta=r["mse"]-y,n=m.n,seconds=r["seconds"]))
        log("inverse_pilot",mse=r["mse"],seconds=r["seconds"],n=m.n)
    else:calibration()
if __name__=="__main__":
    with threadpool_limits(limits=1):run(sys.argv[1])
