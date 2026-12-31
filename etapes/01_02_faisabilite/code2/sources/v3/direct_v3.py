"""Differentiable discrete ODE fit with analytic observation gradients."""
import argparse
import time
from dataclasses import replace

import numpy as np
import pandas as pd
from numba import njit
from scipy.optimize import minimize
from threadpoolctl import threadpool_limits

from setup_v3 import CODE, OUT, V2, SEEDS, f, read, meta, saved_npz, signature, digest, announce
from data_v3 import load_patients
from common import root_tiles
from inverse_v3 import initial

BOUNDS = np.log(np.array(f.CONFIG["gain_bounds"]))


@njit
def propagate(theta, ux, meal, ic, sg, tau_c, tau_g):
    """Propagate CGM and tangent states for log(gains, Gref) and initial Gp/Gsc."""
    n = len(ux) + 1
    yy = np.empty(n//5+1)
    jac = np.empty((len(yy),5))
    gp, gs = ic
    pg, sc = np.zeros(5),np.zeros(5)
    pg[3],sc[4] = 1.,1.
    yy[0],jac[0]=gs,sc
    ki,km,gr=theta
    rho=np.exp(-1/tau_c)
    c=1-tau_c*(1-rho)
    b=1-rho-c
    for i in range(n-1):
        insulin=ki*ux[i]
        glucose=km*meal[i]/tau_g
        a=sg+insulin
        e=np.exp(-a)
        gain=-np.expm1(-a)/a
        deriv=(a*e+np.expm1(-a))/(a*a)
        source=sg*gr+glucose
        gp2=e*gp+gain*source
        pg2=e*pg
        pg2[0]+=(-e*gp+deriv*source)*insulin
        pg2[1]+=gain*glucose
        pg2[2]+=gain*sg*gr
        gs=rho*gs+b*gp+c*gp2
        sc=rho*sc+b*pg+c*pg2
        gp,pg=gp2,pg2
        if (i+1)%5==0:
            yy[(i+1)//5],jac[(i+1)//5]=gs,sc
    return yy,jac


@njit
def profile_initial(theta, ux, meal, y, w, sg, tau_c, tau_g):
    pr,jac=propagate(theta,ux,meal,np.zeros(2),sg,tau_c,tau_g)
    u,v=jac[:,3].copy(),jac[:,4].copy()
    a=np.dot(w*u,u)+1e-12
    b=np.dot(w*u,v)
    c=np.dot(w*v,v)+1e-12
    d=np.dot(w*u,y-pr)
    e=np.dot(w*v,y-pr)
    den=a*c-b*b
    xs=np.array([(d*c-b*e)/den,.1,40.,(d-.1*b)/a,(d-40*b)/a])
    ys=np.array([(a*e-b*d)/den,(e-.1*b)/c,(e-40*b)/c,.1,40.])
    best=1e300
    ic=np.zeros(2)
    for j in range(5):
        x,y0=min(40.,max(.1,xs[j])),min(40.,max(.1,ys[j]))
        f=a*x*x+2*b*x*y0+c*y0*y0-2*d*x-2*e*y0
        if f<best:
            ic[0],ic[1]=x,y0
            best=f
    return ic


class DifferentialFit:
    def __init__(self,p,z,spans,scenario="nominal",k=f.K,weights=None):
        self.pid,self.scenario=p["pid"],scenario
        self.parts=[]
        self.k=k
        for lo,hi in spans:
            coords=np.arange(lo,hi+1,5)
            m=p["valid"][coords//5]
            y=np.nan_to_num(p["y"][coords//5])
            w=m.astype(float) if weights is None else m*weights[coords//1440]
            zz=z[lo:hi+1,[3,5]]
            u,mn=np.column_stack([.5*(zz[1:,0]+zz[:-1,0]), .5*(zz[1:,1]+zz[:-1,1])]).T
            self.parts.append((coords,u.copy(),mn.copy(),y,w))
        self.n=sum(np.sum(x[-1]>0) for x in self.parts)
        self.den=sum(np.sum(x[-1]) for x in self.parts)

    def evaluate(self,x,details=False):
        t=np.exp(x)
        total=0.
        grad=np.zeros(3)
        archives=[]
        sg,tauc,taug=self.k.SG,self.k.tauC,self.k.tauG
        for coords,u,meal,y,w in self.parts:
            ic=profile_initial(t,u,meal,y,w,sg,tauc,taug)
            pred,jac=propagate(t,u,meal,ic,sg,tauc,taug)
            e=pred-y
            total+=np.dot(w,e**2)
            grad+=2*((w*e) @ jac[:,:3])
            if details:
                valid=w>0
                archives.append((coords[valid],pred[valid],y[valid],jac[valid],ic))
        return (total/self.den,grad/self.den,archives) if details else (total/self.den,grad/self.den)


def fit(m,start,folder,fixed=None,seed=None):
    folder.mkdir(parents=True,exist_ok=True)
    fixed={} if fixed is None else fixed
    identity=signature(m.pid,m.scenario,list(start),[[j,v] for j,v in fixed.items()],m.n,
                       digest(CODE/"direct_v3.py"),digest(CODE/"inverse_v3.py"))
    if (folder/"done.json").exists():
        saved=read(folder/"done.json")
        assert saved["identity"]==identity
        return saved
    clock=time.perf_counter()
    x0=np.log(start)
    for j,v in fixed.items():
        x0[j]=np.log(v)
    free=[j for j in range(3) if j not in fixed]
    history=[]
    def obj(x):
        v=x0.copy()
        v[free]=x
        loss,g=m.evaluate(v)
        ki,km,ref=np.exp(v)
        history.append(dict(loss=loss,kappa_I=ki,kappa_M=km,G_ref=ref,
                            gradient_logI_obs=g[0],gradient_logM_obs=g[1],gradient_logRef_obs=g[2]))
        return loss,g[free]
    opt=minimize(obj,x0[free],jac=True,method="L-BFGS-B",bounds=BOUNDS[free],
                 options=dict(gtol=1e-8,ftol=1e-13,maxiter=100,maxls=25))
    x0[free]=opt.x
    loss,g,parts=m.evaluate(x0,True)
    cond=np.concatenate([j[:,:3] for _,_,_,j,_ in parts],axis=0)
    projected=[]
    for _,_,_,j,ic in parts:
        free_ic=(ic>.1+1e-8)&(ic<40-1e-8)
        nuis=j[:,3:][:,free_ic]
        v=j[:,:3]
        if nuis.shape[1]:
            v=v-nuis@np.linalg.lstsq(nuis,v,rcond=None)[0]
        projected.append(v)
    effective=np.concatenate(projected,axis=0)
    adj=effective[:,:2]-np.outer(effective[:,2],effective[:,2]@effective[:,:2])/np.dot(effective[:,2],effective[:,2])
    sv=np.linalg.svd(adj,compute_uv=False)
    ki,km,ref=np.exp(x0)
    pd.DataFrame(history).to_csv(folder/"history.csv",index=False)
    saved_npz(folder/"checkpoint.npz",theta=np.exp(x0),initial=np.array([p[4] for p in parts]),
              observed_minutes=np.concatenate([p[0] for p in parts]),pred=np.concatenate([p[1] for p in parts]))
    projected_gradient=np.max(abs(x0[free]-np.clip(x0[free]-g[free],*BOUNDS[free].T)))
    result=dict(identity=identity,pid=m.pid,scenario=m.scenario,seed=seed,kappa_I=ki,kappa_M=km,G_ref=ref,
                n=len(cond),mse=loss,seconds=time.perf_counter()-clock,func_evals=opt.nfev,
                succes=bool(opt.success),projected_gradient=projected_gradient,grad_I=g[0],grad_M=g[1],
                gradient_source="CGM observation through analytic tangent of midpoint flow",
                sv1=sv[0],sv2=sv[1],ratio=sv[0]/max(sv[1],1e-16),
                rms_I_cond=np.sqrt(np.mean(cond[:,0]**2)),rms_M_cond=np.sqrt(np.mean(cond[:,1]**2)),
                rms_I_projected=np.sqrt(np.mean(adj[:,0]**2)),rms_M_projected=np.sqrt(np.mean(adj[:,1]**2)))
    meta(folder/"done.json",result)
    return result


def sensitivity_inputs(p,k):
    rng=np.random.default_rng(771)
    out=[]
    for label in ("missing_meals20","shift_meals30","bolus_minus20","basal_minus20","tauI_plus20","tauG_plus20","tauCGM_minus20"):
        altered=dict(p)
        altk=k
        if label=="missing_meals20":
            altered["D"]=p["D"].copy()
            loc=np.flatnonzero(p["D"][:int(p["cuts"][0])])
            altered["D"][rng.choice(loc,max(1,int(.2*len(loc))),replace=False)]=0
        elif label=="shift_meals30":
            altered["D"]=np.r_[np.zeros(30),p["D"][:-30]]
        elif label=="bolus_minus20":
            altered["B"]=p["B"]*.8
        elif label=="basal_minus20":
            altered["u"]=p["u"]*.8
        elif label=="tauI_plus20":
            altk=replace(k,tauI=k.tauI*1.2)
        elif label=="tauG_plus20":
            altk=replace(k,tauG=k.tauG*1.2)
        else:
            altk=replace(k,tauC=k.tauC*.8)
        out.append((label,altered,altk))
    return out


def run(mode):
    patients=load_patients()
    main, profiles, stress, uncertainty, checks = [],[],[],[],[]
    for pid,p in patients.items():
        if mode=="smoke" and pid!="PAT2":
            continue
        z=f.cascade(p)
        historical_dir=V2/"results/matched_controls"/pid/"NLS_joined"
        nls=min((read(f0) for f0 in historical_dir.glob("*/done.json")),key=lambda a:a["sse"])
        tiles=root_tiles(p)
        chunks=np.split(tiles,np.flatnonzero(np.diff(tiles)!=720)+1)
        spans=[(s[0],s[-1]+720) for s in chunks]
        m=DifferentialFit(p,z,spans)
        assert m.n==nls["n"]
        xp=np.log(initial(149))
        eps=1e-5
        val,grad=m.evaluate(xp)
        fd=np.array([(m.evaluate(xp+e)[0]-m.evaluate(xp-e)[0])/(2*eps) for e in np.eye(3)*eps])
        error=abs(fd-grad).max()
        assert error<1e-5
        nls_theta=np.array([nls[k] for k in ("kappa_I","kappa_M","G_ref")])
        calc=m.evaluate(np.log(nls_theta))[0]
        assert abs(calc-nls["sse"]/m.n)<2e-10
        checks.append(dict(pid=pid,fd_gradient_max_delta=error,training_observations=m.n,
                           matched_initial_states=len(spans),matched_NLS_mse=calc,
                           archived_NLS_mse=nls["sse"]/m.n,nls_kappa_I=nls_theta[0],nls_kappa_M=nls_theta[1]))
        out=OUT/("direct" if mode=="main" else "direct_smoke")/pid
        rows=[fit(m,initial(seed),out/"fit"/str(seed),seed=seed) for seed in (SEEDS if mode=="main" else SEEDS[:1])]
        main.extend(rows)
        if mode=="main":
            optimum=min(rows,key=lambda r:r["mse"])
            best=np.array([optimum[k] for k in ("kappa_I","kappa_M","G_ref")])
            for j in range(2):
                grid=np.unique(np.r_[np.geomspace(np.exp(BOUNDS[j,0]),np.exp(BOUNDS[j,1]),11),best[j]])
                for i,value in enumerate(grid):
                    entity=fit(m,best,out/"profile"/str(j)/str(i),{j:value})
                    profiles.append(dict(**entity,fixed_gain=j,fixed_value=value,delta_pct=100*(entity["mse"]/optimum["mse"]-1)))
            for label,new,kinetics in sensitivity_inputs(p,f.K):
                s=DifferentialFit(new,f.cascade(new,kinetics),spans,label,kinetics)
                stress.append(fit(s,best,out/"stress"/label))
            for seed in range(20):
                rng=np.random.default_rng(20261128+seed)
                w=rng.exponential(1,len(p["y"])*5//1440+2)
                variant=DifferentialFit(p,z,spans,f"day_{seed}",weights=w)
                uncertainty.append(fit(variant,best,out/"day"/str(seed),seed=seed))
        announce("direct_"+mode,pid=pid,matched_observations=m.n,runs=len(rows))
    for label,rows in (("fit",main),("profiles",profiles),("stress",stress),("day",uncertainty),("checks",checks)):
        if rows:
            pd.DataFrame(rows).to_csv(OUT/f"direct_{mode}_{label}.csv",index=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["smoke","main"])
    with threadpool_limits(limits=1):
        run(parser.parse_args().mode)
