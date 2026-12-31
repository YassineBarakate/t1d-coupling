"""Positive free plasma spline, analytic sensor and event-integral coefficients."""
from scipy.linalg import expm
from scipy.integrate import solve_ivp
from torch import nn
from g3 import *
from models_g2 import Encoder

def quad(k,delta,order):
    xx,ww=np.polynomial.legendre.leggauss(order)
    times=(xx+1)*delta/2
    F=f.cascade_matrix(k)
    if isinstance(F,tuple): F=F[0]
    return times,ww*delta/2,[f.operators(k,h) for h in times]

def factors(z,u,k,theta,sp=24,order=5,u_path=None,jumps=None):
    """Continuous forcing on each open 5-min interval; jumps at distinct boundaries."""
    time0,weights,ops=quad(k,5,order)
    th=np.asarray(theta)
    P,G=f.operators(k,5)
    if u_path is None:
        powers=np.array([np.linalg.matrix_power(P,j) for j in range(sp)])
        acc=np.r_[np.zeros((1,6)),np.cumsum(powers[:-1]@G,axis=0)]
        Z=np.einsum("nj,tij->nti",z,powers)+u[:,None,None]*acc
        drive=u[:,None]
    else:
        Z=np.empty((len(z),sp,6),dtype=float)
        Z[:,0]=z
        for j in range(1,sp):
            Z[:,j]=Z[:,j-1]@P.T+u_path[:,j-1,None]*G
            if jumps is not None:Z[:,j]+=jumps[:,j-1]
        drive=u_path
    a=np.zeros(Z.shape[:2]);b=a.copy();c=a.copy()
    for t,q,(M,g) in zip(time0,weights,ops):
        x=Z@M[3]+drive*g[3]
        m=Z@M[5]+drive*g[5]
        rate=k.SG+th[0]*x
        a+=q*rate*(1-t/5);b+=q*rate*t/5
        c+=q*(k.SG*th[2]+th[1]*m/k.tauG)
    return np.stack([a,b,c],axis=-1)

def sensor_matrix(k,h):
    rho=np.exp(-5/k.tauC)
    c=1-k.tauC*(1-rho)/5
    a=1-rho-c
    A=np.zeros((h+1,h))
    for j in range(h):
        A[:,j]=(rho*A[:,j-1] if j else 0)
        A[j,j]+=a
        A[j+1,j]+=c
    return A,rho**np.arange(1,h+1)

def support(d,gains=None,kin=None):
    if gains is None:gains,kin=parameters(d.pid,"C2")
    z=f.cascade(d.p,kin)[d.t]
    u=d.p["u"][d.t]
    q=factors(z,u,kin,gains)
    return q,gains,kin

def rolled(gp,q,lengths):
    a,b,c=q.unbind(-1)
    prior,next_=gp[:,:-1],gp[:,1:]
    defect=next_-prior+a*prior+b*next_-c
    net=torch.cat([torch.zeros_like(gp[:,:1]),defect.cumsum(1)],1)
    return [net[:,n:]-net[:,:-n] for n in lengths]

class SplineNet(nn.Module):
    def __init__(self,nf,nc,width,h,hard=True):
        super().__init__()
        self.encoder=Encoder("MLP",nf,width)
        self.decode=nn.Sequential(nn.Linear(nc+width,2*width),nn.SiLU(),nn.Linear(2*width,h))
        self.hard=hard
    def forward(self,x,c,baseline,gs,A,rho):
        z=self.decode(torch.cat([self.encoder(x),c],1))
        # The log-spline coefficients are free after t, with a shared positive causal anchor.
        gp=torch.cat([baseline[:,:1],baseline[:,1:]*torch.exp(1.2*torch.tanh(z))],1)
        if self.hard:y=gp@A+gs[:,None]*rho
        else:y=gs[:,None]*torch.exp(1.2*torch.tanh(z))
        return gp,y

def ode_prior(anchor,q):
    # Common feature from step-averaged source. Residuals are always evaluated on the free spline.
    a=q[:,:,:2].sum(2)
    b=np.exp(-a)
    cs=np.maximum(np.cumprod(b,axis=1),1e-20)
    d=(1-b)*q[:,:,2]/a
    return np.c_[anchor,cs*(anchor[:,None]+np.cumsum(d/cs,axis=1))].astype(np.float32)

def controls():
    from dataclasses import replace
    from inverse_v3 import numerical_check
    kin=replace(f.K,SG=.017,tauC=13.)
    tt=np.unique(np.r_[np.arange(0,121,5),13.25,55.45,76.75])
    ev=[(0.,1.,18.),(13.25,.75,30.),(55.45,2.5,0.)]
    basals=[(0.,.83),(76.75,1.27)]
    th=np.array([.027,.047,8.6])
    ref=f.reference_solution(tt,ev,basals,th,kin)
    sol=[f.event_propagator(tt,ev,basals,th,kin,h) for h in (1.,.5,.25,.125)]
    errors=[float(np.max(abs(a[:,[0,7]]-ref[:,[0,7]]))) for a in sol]
    assert errors[-1]<5e-5 and errors[-1]<errors[0]
    g=np.array([7.,8.6,6.3,9.7,8.2])
    A,r=sensor_matrix(kin,4)
    y0=6.2;cur=y0;vv=[]
    for j in range(4):
        out=solve_ivp(lambda t,y:(g[j]+(g[j+1]-g[j])*t/5-y)/kin.tauC,(0,5),[cur],
                      method="DOP853",rtol=1e-12,atol=1e-13)
        cur=out.y[0,-1];vv.append(cur)
    exact=float(abs(np.array(vv)-(g@A+y0*r)).max())
    assert exact<1e-9
    z=np.array([[1.,.4,.1,.08,11.,12.]])
    u=np.array([.014])
    low=factors(z,u,kin,th,4,3);high=factors(z,u,kin,th,4,10)
    assert abs(low-high).max()<1e-7
    def derivative(gains):
        raw=factors(z,u,kin,gains,4,7)
        return torch.as_tensor(raw,dtype=torch.float64)
    a=torch.tensor(g[None],dtype=torch.float64,requires_grad=True)
    q=derivative(th)
    def loss(x,q):return sum(x.square().sum() for x in rolled(x,q,[1,3]))
    value=loss(a,q);grad=torch.autograd.grad(value,a)[0][0,2].item()
    dx=torch.zeros_like(a);dx[0,2]=1e-5
    finite=float(((loss(a+dx,q)-loss(a-dx,q))/2e-5).detach())
    # Gains multiply the same base integrals once. Reconstruct that affine factor for AD.
    unit=np.eye(3)
    t=torch.tensor(np.log(th),requires_grad=True)
    bas=derivative(np.zeros(3))
    coeff=[derivative(x)-bas for x in unit]
    dv=loss(a,bas+sum(v*x for v,x in zip(t.exp(),coeff)))
    ad=torch.autograd.grad(dv,t)[0].numpy()
    fd=[]
    for zz in unit:
        plus=loss(a,derivative(th*np.exp(1e-5*zz)))
        minus=loss(a,derivative(th*np.exp(-1e-5*zz)))
        fd.append(float(((plus-minus)/2e-5).detach()))
    assert abs(grad-finite)<1e-6 and abs(ad-fd).max()<1e-6
    meta(R/"numerical_controls.json",dict(solver_steps=[1.,.5,.25,.125],DOP853_gp_sensor=errors,
      sensor_max=exact,Gauss3_vs10=float(abs(low-high).max()),coefficient_AD=grad,coefficient_FD=finite,
      log_gain_AD=ad.tolist(),log_gain_FD=fd,free_residual_RMS=float(np.sqrt(value.detach().item()/6)),
      bounds="positive plasma knots, event jumps applied only once"))
    log("P1_controls",DOP853=errors[-1],sensor=exact)

if __name__=="__main__":setup();controls()
