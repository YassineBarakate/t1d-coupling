"""Matched inverse fits with free endpoint slopes and an analytic CGM sensor."""
import argparse
import time
from contextlib import contextmanager
from dataclasses import replace

import numpy as np
import pandas as pd
from numba import njit
from scipy.interpolate import BSpline
from scipy.integrate import solve_ivp
from scipy.optimize import minimize
from scipy import sparse as sp
from threadpoolctl import threadpool_limits

from setup_v3 import ROOT, V2, OUT, SEEDS, f, read, meta, saved_npz, signature, announce, digest
from data_v3 import load_patients
import inverse
from common import episode, root_tiles, val_inverse, starts_for, val_ep
from linear_fast import FastInverse


def rbf_free(t, length, step):
    """V2 radial basis with a gate that vanishes linearly at an endpoint."""
    t = np.asarray(t, float)
    delta = t[:, None] - np.arange(0, length+1, step)
    r = abs(delta)/(2*step)
    core = np.maximum(1-r,0)
    weight = core**4*(1+4*r)
    dw = -20*r*core**3*np.sign(delta)/(2*step)
    for dist, col, orient in ((t,0,1),(length-t,-1,-1)):
        u=np.clip(dist/step,0,1)
        dg=2*(1-u)*orient/step
        other=np.arange(weight.shape[1]) != np.arange(weight.shape[1])[col]
        gate=u*(2-u)
        dw[:,other]=dw[:,other]*gate[:,None]+weight[:,other]*dg[:,None]
        weight[:,other]*=gate[:,None]
    norm=weight.sum(1,keepdims=True)
    return weight/norm,(dw-weight/norm*dw.sum(1,keepdims=True))/norm


def cubic(t, length, step):
    knots=np.r_[np.zeros(3),np.arange(0,length+1,step),np.full(3,length)]
    obj=BSpline(knots,np.eye(len(knots)-4),3)
    return obj(t),obj(t,1)


def linear(t, length, step):
    knots=np.arange(0,length+1,step)
    left=np.minimum(np.searchsorted(knots,t,side="right")-1,len(knots)-2)
    a=(np.asarray(t)-knots[left])/step
    result=np.zeros((len(a),len(knots)))
    slope=result.copy()
    row=np.arange(len(a))
    result[row,left], result[row,left+1]=1-a,a
    slope[row,left], slope[row,left+1]=-1/step,1/step
    return result,slope


@contextmanager
def basis_used(selected):
    previous = inverse.basis
    inverse.basis = selected
    try:
        yield
    finally:
        inverse.basis = previous


def sensor_matrix(groups, indices, number, step, dtype=float):
    """Analytic convolution of a linear spline along each uninterrupted segment."""
    row, col, data = [], [], []
    rho=np.exp(-step/f.K.tauC)
    c=1-f.K.tauC*(1-rho)/step
    b=1-rho-c
    order={index:j for j,index in enumerate(indices)}
    for seg, group in enumerate(groups):
        for k, index in enumerate(group):
            if index not in order:
                continue
            output=order[index]
            if k == 0:
                row.append(output); col.append(number+seg); data.append(1.)
                continue
            row.extend([output,output]); col.extend([number+seg,index]); data.extend([rho**k,c])
            n=min(80,k)
            lags=np.arange(1,n+1)
            coeff=(b+c*rho)*rho**(lags-1)
            if n==k:
                coeff[-1]=b*rho**(k-1)
            row.extend([output]*n); col.extend(group[k-lags]); data.extend(coeff)
    return sp.coo_matrix((data,(row,col)),shape=(len(indices),number+len(groups)+2),dtype=dtype).tocsr()


def group_coefficients(model):
    offsets=np.r_[0,1+np.flatnonzero(np.diff(model.ep["starts"])!=model.L),len(model.ids)]
    parts=[model.ids[a:b] for a,b in zip(offsets[:-1],offsets[1:])]
    return [np.r_[part[:, :-1].ravel(),part[-1,-1]] for part in parts]


class ExactSensor(FastInverse):
    def __init__(self,p,z):
        with basis_used(linear):
            super().__init__(p,z,180,5,"hard")
        self.groups = group_coefficients(self)
        n=self.n
        old_p, old_i = self.P, self.I
        shape=(old_p.shape[0],len(self.groups))
        def compact(matrix):
            return sp.hstack([matrix[:,:n],sp.csr_matrix(shape),matrix[:,-2:]],format="csr")
        self.P,self.I=compact(old_p),compact(old_i)
        times=(self.ep["starts"][:,None]+np.arange(0,181,5)).ravel()
        _, unique = np.unique(times,return_index=True)
        ids=self.ids.ravel()[unique]
        visible=np.isin(times[unique],self.obs_times)
        self.obs=sensor_matrix(self.groups,ids[visible],n,5)/np.sqrt(visible.sum())
        self.y=p["y"][self.obs_times//5]/(self.s*np.sqrt(visible.sum()))
        width=self.obs.shape[1]
        self.G=sp.csr_matrix((0,width))
        self.J=self.jj=sp.csr_matrix((0,width))
        self.OH=self.obs.T@self.obs
        self.PH=self.P.T@self.P
        cross=self.I.T@self.P
        self.cross=cross+cross.T
        self.IH=self.I.T@self.I
        self.GH=self.JH=sp.csr_matrix((width,width))
        self.rhs=np.asarray(self.obs.T@self.y)
        self.low=np.r_[np.full(width-2,.1/self.s),.0001/.04,2/self.s]
        self.high=np.r_[np.full(width-2,60/self.s),.3/.04,60/self.s]
        self.high[[g[0] for g in self.groups]]=40/self.s
        self.high[n:-2]=40/self.s

    def free_solve(self,H,free,target):
        from scipy.sparse.linalg import splu
        st=np.flatnonzero(free[:-2])
        tail=np.flatnonzero(free[-2:])+len(free)-2
        lu=splu(H[st][:,st].tocsc())
        cross=H[st][:,tail].toarray()
        tmp=lu.solve(np.column_stack((target[st],cross)))
        out=np.zeros(H.shape[0])
        if len(tail):
            C=H[tail][:,tail].toarray()-cross.T@tmp[:,1:]
            out[tail]=np.linalg.solve(C,target[tail]-cross.T@tmp[:,0])
        out[st]=tmp[:,0]-tmp[:,1:]@out[tail]
        return out

    def trajectories(self,x):
        gp=(x[self.ids]@self.B.T)*self.s
        gs=np.empty_like(gp)
        rho=np.exp(-1/f.K.tauC)
        c=1-f.K.tauC*(1-rho)
        b=1-rho-c
        segment=-1
        for j,row in enumerate(gp):
            if j==0 or self.ep["starts"][j]-self.ep["starts"][j-1]!=self.L:
                segment+=1
                gs[j,0]=self.s*x[self.n+segment]
            else:
                gs[j,0]=gs[j-1,-1]
            for i in range(self.L):
                gs[j,i+1]=rho*gs[j,i]+b*row[i]+c*row[i+1]
        return gp,gs


def independent(p,z,kind):
    with basis_used(rbf_free if kind=="rbf_free" else cubic):
        m=FastInverse(p,z,180,5,"hard")
    starts=[g[0] for g in group_coefficients(m)]
    m.high[np.r_[starts,np.array(starts)+m.n]]=40/m.s
    return m


def trajectory_metrics(m,x,theta,kind):
    if kind=="spline_sensor":
        gp,gs=m.trajectories(x)
        gp_left=(gp[:,1]-gp[:,0]);gp_right=(gp[:,-1]-gp[:,-2])
        s_left=(gp[:,0]-gs[:,0])/f.K.tauC
        s_right=(gp[:,-1]-gs[:,-1])/f.K.tauC
    else:
        basis=rbf_free if kind=="rbf_free" else cubic if kind=="cubic_free" else inverse.basis
        B,D=basis(np.arange(181),180,5)
        gp=(x[m.ids]@B.T)*m.s
        gs=(x[m.ids+m.n]@B.T)*m.s
        gp_left,gp_right=(x[m.ids]@D[[0,-1]].T*m.s).T
        s_left,s_right=(x[m.ids+m.n]@D[[0,-1]].T*m.s).T
    ki,km,ref=theta
    z=m.ep["Z"]
    plasma=-(f.K.SG+ki*z[:,:,3])*gp+f.K.SG*ref+km*z[:,:,5]/f.K.tauG
    sensor=(gp-gs)/f.K.tauC
    adj=np.flatnonzero(np.diff(m.ep["starts"])==m.L)
    mid=slice(5,-5)
    if kind=="spline_sensor":
        width=np.array([5,15,30,60,120])
        rho=np.exp(-1/f.K.tauC)
        c=1-f.K.tauC*(1-rho)
        ref_sensor=rho*gs[:,:-1]+(1-rho-c)*gp[:,:-1]+c*gp[:,1:]
        exact_err=max(abs(ref_sensor-gs[:,1:]).ravel())
    else:
        B,D=basis(np.arange(181),180,5)
        exact_err=np.max(abs((x[m.ids+m.n]@D.T*m.s)-sensor))
    rms=lambda values:float(np.sqrt(np.mean(np.asarray(values)**2))) if np.size(values) else 0.
    rows=[]
    for j in adj:
        prev=j
        nxt=j+1
        row=dict(boundary_min=m.ep["starts"][nxt],jump_gp=gp[nxt,0]-gp[prev,-1],jump_gsc=gs[nxt,0]-gs[prev,-1],
                 gp_slope_left=gp_right[prev],gp_slope_right=gp_left[nxt],
                 sensor_slope_left=s_right[prev],sensor_slope_right=s_left[nxt],
                 sensor_before=s_right[prev]-sensor[prev,-1],sensor_after=s_left[nxt]-sensor[nxt,0],
                 plasma_before=gp_right[prev]-plasma[prev,-1],plasma_after=gp_left[nxt]-plasma[nxt,0],
                 plasma_last5=(gp[prev,-1]-gp[prev,-6]-np.trapezoid(plasma[prev,-6:])),
                 plasma_first5=(gp[nxt,5]-gp[nxt,0]-np.trapezoid(plasma[nxt,:6])))
        rows.append(row)
    defects={}
    for dur in (5,15,30,60,120):
        ic=np.arange(0,181-dur,5)
        cumulative=np.c_[np.zeros(len(gp)),np.cumsum((plasma[:,:-1]+plasma[:,1:])*.5,axis=1)]
        defects[f"plasma_rms_{dur}"]=rms(gp[:,ic+dur]-gp[:,ic]-cumulative[:,ic+dur]+cumulative[:,ic])
    return pd.DataFrame(rows),dict(g_min=float(min(gp.min(),gs.min())),g_max=float(max(gp.max(),gs.max())),
         sensor_equation_check_max=float(exact_err),boundary_sensor_rms=rms([r[k] for r in rows for k in ("sensor_before","sensor_after")]),
         boundary_plasma_rms=rms([r[k] for r in rows for k in ("plasma_before","plasma_after")]),
         jump_max=max((abs(r[k]) for r in rows for k in ("jump_gp","jump_gsc")),default=0.),**defects)


def initial(seed):
    rng=np.random.default_rng(seed)
    return np.exp(rng.uniform(np.log([.00014,.002,3.]),np.log([.45,.21,40.])))


def profile_fit(m,kind,method,seed,base,weights,limit=None,model_fingerprint="nominal"):
    base.mkdir(parents=True,exist_ok=True)
    cfg=dict(kind=kind,method=method,seed=seed,weights=list(weights),constraint=limit,support_len=len(m.obs_times),scenario=model_fingerprint)
    identity=signature(cfg,digest(ROOT/"code/inverse_v3.py"))
    if (base/"done.json").exists():
        record=read(base/"done.json")
        assert record["identity"]==identity
        return record
    clock=time.perf_counter()
    w=np.array(weights,float)
    lo,hi=.0001/.03,1/.03
    q=initial(seed)[0]/.03
    hist=[]
    x=None
    stages=6 if limit is not None else 1
    for stage in range(stages):
        def obj(qq):
            nonlocal x
            q0=float(qq[0])
            x,data=m.conditional(q0*.03,w)
            grad=w[0]*data["gradient_logI_plasma"]/q0
            hist.append(dict(outer_stage=stage,projected_I=abs(q0-np.clip(q0-grad,lo,hi)),**data))
            return data["objective"], np.array([grad])
        fit=minimize(obj,[q],jac=True,method="L-BFGS-B",bounds=[(lo,hi)],
                     options=dict(maxiter=18,ftol=1e-13,gtol=1e-8,maxls=20))
        q=fit.x[0]
        obj([q])
        data=hist[-1]
        if limit is not None and stage+1<stages:
            # Projected dual ascent on squared-residual budget. Scale the step by budget.
            w[0]=min(1500.,max(weights[0],w[0]+25*(data["plasma"]/limit-1)))
    t=np.array([data[k] for k in ("kappa_I","kappa_M","G_ref")])
    bounds, quality=trajectory_metrics(m,x,t,kind)
    vv=val_inverse(m.val,t)
    pd.DataFrame(hist).to_csv(base/"history.csv",index=False)
    bounds.to_csv(base/"boundaries.csv",index=False)
    saved_npz(base/"checkpoint.npz",coeff=x,theta=t,block_starts=m.ep["starts"],ids=m.ids,scale=m.s)
    record=dict(**{**cfg,**data,**quality},identity=identity,pid=m.p["pid"],validation_RMSE=vv,seconds=time.perf_counter()-clock,
                constraint_met=bool(limit is not None and data["plasma"]<=1.015*limit),
                stationary=bool(data["projected_I"]<1e-6 and data["coefficient_KKT"]<1e-6))
    meta(base/"done.json",record)
    return record


def numerical_check():
    t=np.arange(0,181)
    gp=8.+.81*np.sin(np.arange(37)/2.7)
    continuous=lambda a:np.interp(a,np.arange(0,181,5),gp)
    y=6.6
    rho=np.exp(-5/f.K.tauC)
    c=1-f.K.tauC*(1-rho)/5
    output=[y]
    dop=[y]
    for k in range(36):
        output.append(rho*output[-1]+(1-rho-c)*gp[k]+c*gp[k+1])
        sol=solve_ivp(lambda a,b:(continuous(a)-b)/f.K.tauC,(5*k,5*k+5),[dop[-1]],method="DOP853",
                      rtol=1e-12,atol=1e-13)
        dop.append(sol.y[0,-1])
    matrix=sensor_matrix([np.arange(37)],np.arange(37),37,5)
    linear_err=np.max(abs(matrix@np.r_[gp,y,0,0]-output))
    doperr=np.max(abs(np.array(output)-dop))
    b0,d0=rbf_free([0,180],180,5)
    b1,d1=cubic([0,180],180,5)
    events=[(0.,.5,20.),(12.,1.3,18.),(26.5,0.,10.)]
    basals=[(0.,1.),(10.25,.75),(21.5,1.25)]
    theta=[.02,.035,8.]
    times=np.unique(np.r_[t[:61],12.,26.5,10.25,21.5])
    ref=f.reference_solution(times,events,basals,theta)
    calc=f.event_propagator(times,events,basals,theta,h=.125)
    err=np.max(abs(ref-calc),axis=0)
    assert doperr<1e-9 and linear_err<1e-12 and err[[0,7]].max()<1e-4
    assert np.linalg.norm(d0[0])>0 and np.linalg.norm(d1[0])>0
    meta(OUT/"inverse_numerical_checks.json",dict(sensor_dop853_max=doperr,sensor_matrix_vs_recurrence=linear_err,
         rbf_endpoint_derivative_norm=np.linalg.norm(d0,axis=1),cubic_endpoint_derivative_norm=np.linalg.norm(d1,axis=1),
         eight_state_event_DOP853_max=err,known_event_configuration=dict(events=events,basals=basals,theta=theta)))


def campaign(phase):
    patients=load_patients()
    if phase=="smoke":
        numerical_check()
    allrows=[]
    for pid,p in patients.items():
        if phase in ("smoke","pilot") and pid!="PAT2":
            continue
        z=f.cascade(p)
        models=[("spline_sensor",ExactSensor(p,z))]
        if phase!="smoke":
            models.extend((kind,independent(p,z,kind)) for kind in ("rbf_free","cubic_free"))
        part=OUT/"inverse" if phase=="main" else OUT/("inverse_"+phase)
        seeds=SEEDS if phase=="main" else SEEDS[:(1 if phase=="smoke" else 3)]
        for kind,m in models:
            if phase=="pilot":
                weights=[(1.,4.),(4.,4.),(10.,4.),(30.,4.)]
            elif phase=="main":
                weights=[read(OUT/"inverse_lock.json")["weights"][kind]]
            else:
                weights=[(10.,4.)]
            for w in weights:
                ww=(float(w[0]),0. if kind=="spline_sensor" else float(w[1]))
                for seed in seeds:
                    method=kind+"_fixed" if phase!="pilot" else kind+f"_w{int(w[0])}"
                    fixed=profile_fit(m,kind,method,seed,part/pid/method/str(seed),ww)
                    allrows.append(fixed)
                    if kind=="spline_sensor" and phase=="main":
                        limit=read(OUT/"inverse_lock.json")["relative_budget"]*fixed["plasma"]
                        name=kind+"_controlled"
                        r=profile_fit(m,kind,name,seed,part/pid/name/str(seed),ww,limit=limit)
                        allrows.append(r)
            announce("inverse_fit",phase=phase,pid=pid,basis=kind,total=len(allrows))
    tab=pd.DataFrame(allrows)
    tab.to_csv(OUT/("inverse_"+phase+".csv"),index=False)
    if phase=="pilot":
        tab["objective_selection"]=tab.validation_RMSE+.25*tab.plasma_rms_30+.1*tab.boundary_sensor_rms
        med=tab.groupby(["kind","method"]).objective_selection.median()
        lock={}
        for kind in tab.kind.unique():
            tag=med.loc[kind].idxmin()
            lock[kind]=[float(tag.rsplit("w",1)[1]),4.]
        meta(OUT/"inverse_lock.json",dict(weights=lock,relative_budget=.8,
              basis_selection="validation RMSE + .25 training 30-minute defect RMS + .1 sensor-boundary RMS",
              plasma_budget="20% squared plasma-residual reduction relative to each tuned fixed fit; model-relative sensitivity experiment, not a clinical threshold"))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=["smoke","pilot","main"])
    with threadpool_limits(limits=1):
        campaign(parser.parse_args().phase)
