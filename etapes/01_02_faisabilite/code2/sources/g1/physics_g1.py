
"""Event-exact upstream from V3, with all kinetic parameters explicit."""
from dataclasses import asdict,replace
from numba import njit
from g1 import *
from forecast import observed
from forecast_v3 import model

@njit(cache=False)
def cascade_channels(z, u, bolus, carbs, P, G, nu):
    n,h=u.shape
    x=np.empty((n,h+1))
    q=x.copy()
    for i in range(n):
        a,b,c,d,e,j=z[i]
        x[i,0],q[i,0]=d,j
        for k in range(h):
            rate=u[i,k]
            a,b,c,d,e,j=(P[0,0]*a+G[0]*rate+bolus[i,k],
                         P[1,0]*a+P[1,1]*b+G[1]*rate,
                         P[2,0]*a+P[2,1]*b+P[2,2]*c+G[2]*rate,
                         P[3,0]*a+P[3,1]*b+P[3,2]*c+P[3,3]*d+G[3]*rate,
                         P[4,4]*e+nu*carbs[i,k],P[5,4]*e+P[5,5]*j)
            x[i,k+1],q[i,k+1]=d,j
    return x,q

@njit(cache=False)
def glucose(gp, gs, xx, qq, th, sg, taug, tauc, source):
    n,m=xx.shape
    out=np.empty((n,m-1))
    rho=np.exp(-1/tauc)
    c=1-tauc*(1-rho)
    b=1-rho-c
    for i in range(n):
        g,s=gp[i],gs[i]
        for j in range(m-1):
            a=sg+th[0]*.5*(xx[i,j]+xx[i,j+1])
            forced=sg*th[2]+th[1]*(qq[i,j]+qq[i,j+1])*(.5/taug)+source[i,j]
            k=-np.expm1(-a)
            new=(1-k)*g+forced*k/a
            s=rho*s+b*g+c*new
            out[i,j]=s
            g=new
    return out

def predict_state(z,gp,gs,u,b,c,theta,k=f.K,source=None):
    P,G=f.operators(k)
    xx,qq=cascade_channels(np.ascontiguousarray(z),np.ascontiguousarray(u),np.ascontiguousarray(b),
                           np.ascontiguousarray(c),P,G,f.NU)
    if source is None:source=np.broadcast_to(np.zeros(1),u.shape)
    return glucose(gp,gs,xx,qq,np.asarray(theta),k.SG,k.tauG,k.tauC,source)[:,H-1]

def inputs(p,t,flags=(0,0,0)):
    row=t[:,None]+np.arange(1,121)
    future_bolus=p["B"][row] if flags[1] else np.zeros(row.shape)
    future_carbs=p["D"][row] if flags[0] else np.zeros(row.shape)
    # Rates act over [t+j,t+j+1). A dose at t+j+1 jumps at its right endpoint.
    u=p["u"][row-1] if flags[2] else np.broadcast_to(p["u"][t,None],row.shape)
    return u,future_bolus,future_carbs

def rule_state(d,k,z):
    gs=d.x[:,23].copy()
    slope=d.x[:,20:24]@np.array([-.06,-.02,.02,.06])
    return z[d.t],np.maximum(.1,gs+k.tauC*slope),gs

def observer_state(d,seed):
    ck=V3/"results/forecast"/d.pid/"V3_MH"/str(seed)/"checkpoint.pt"
    state=torch.load(ck,map_location="cpu",weights_only=False)
    net=model(d,"observer",7)
    net.load_state_dict(state["state_dict"])
    parts=[]
    with torch.no_grad():
        for i in range(0,len(d.t),1024):
            ids=np.arange(i,min(i+1024,len(d.t)))
            rec=observed(net,d,ids,"adaptive_observer")
            parts.append(np.column_stack([v.cpu().numpy() for v in rec]))
    gp,gs,xx,q1,q2=np.concatenate(parts).T
    z=d.Z[d.t].copy()
    z[:,3],z[:,4],z[:,5]=xx,q1,q2
    return z,gp,gs,np.asarray(state["config"]["theta"]),ck

def solver_check():
    from dataclasses import asdict
    th=[.037,.043,8.0]
    base=[(0.,1.),(11.,.7),(92.,1.45)]
    events=[(0.,1.,20.),(5.,2.,35.),(6.,0.,27.),(30.,4.,15.),(75.5,.3,31.)]
    t=np.unique(np.r_[np.arange(0,481,5),5,6,30,75.5])
    ks={"nominal":f.K,"perturbed":replace(f.K,SG=.023,p2=.024,ke=.16,tauI=63,tauG=47,tauC=12)}
    results={}
    for label,k in ks.items():
        ref=f.reference_solution(t,events,base,th,k)
        errors={}
        for h in (1.,.5,.25):
            pred=f.event_propagator(t,events,base,th,k,h)
            errors[str(h)]=np.max(abs(ref-pred),axis=0).tolist()
            assert pred.min()>=0
        assert max(errors["0.25"][0],errors["0.25"][-1])<.0005
        assert max(errors["0.25"][0],errors["0.25"][-1])<max(errors["1.0"][0],errors["1.0"][-1])
        intervals=np.array([0.,5.-1e-6,5.,5.+1e-6,30.,480.])
        x=f.reference_solution(intervals,events,base,th,k)
        jump=x[2]-x[1]
        delta=np.linalg.norm(jump-np.array([0,0,0,2,0,.85*f.NU*35,0,0]),np.inf)
        assert delta<.0002
        zero=f.event_propagator(np.array([0,60,720,1440]),[],[(0,0)],th,k,.25)
        assert zero.min()>=0 and np.max(abs(zero[:,[0,7]]-8))<1e-10
        results[label]=dict(kinetics=asdict(k),DOP853_max_abs=errors,event_jump_max=delta,zero_input=True)
    meta(R/"solver_validation.json",dict(tolerance_025=.0005,checks=results))
    return results
