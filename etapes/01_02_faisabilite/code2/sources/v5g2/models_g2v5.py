"""Strictly causal G2 encoders, EKF initial conditions and integral trajectories."""
from math import comb
from predictors_v5 import Data, baseline_states
from kalman_v5 import filter_pair
from common_v5 import *
import torch
from torch import nn

DEV=torch.device('cuda')


def tensor(x):
    return torch.as_tensor(x,device=DEV,dtype=torch.float32)


def ekf(p,s,theta,kin,fresh=False):
    if not fresh:
        result=nz(R/'observer_predictions'/p['pid']/'EKF_deterministic.npz')
        assert np.array_equal(result['t'],s['t'])
        return result['state'],result['var']
    params=load(R/'observer_choice.json')['settings'][p['pid']]['EKF']
    r=filter_pair(p,np.asarray(theta,dtype=float),kin,params)
    idx=s['t']//5
    return r['state'][idx],r['var'][idx]


class Prepared:
    def __init__(self,p,s,settings,perturbed=False):
        self.spec=settings
        cfg=dict(name=settings['name'],history=settings['history'],calibration=settings['calibration'],
                 features=['variation'] if settings['variation'] else [],observer='V4')
        d=Data(p,s,cfg)
        state=baseline_states(p,d.t,d.kin)
        if settings['initial']!='V4':
            state,var=ekf(p,s,d.theta,d.kin,perturbed or settings['calibration']!='C2')
            if settings['covariance']:
                context,names=d.extra
                extras=np.column_stack([context,np.log1p(var)])
                d=Data(p,s,cfg,override=(extras,names+[f'EKF_diagonal_logvar_{i}' for i in range(8)]))
        self.d=d
        self.state=state
        self.anchor=d.a if settings['initial']!='EKF_FREE' else tensor(state[:,7])
        from physics_g3 import factors,ode_prior
        table=factors(state[:,1:7],p['u'][d.t],d.kin,d.theta,24)
        self.prior=ode_prior(state[:,0],table)
        self.q=table.astype(np.float32)
        self.physics_scales=np.asarray(d.norm['endpoint_scale'])[np.array([1,3,6,12,24])-1].clip(.25)
        assert np.isfinite(self.state).all() and self.prior.min()>0 and self.anchor.min()>0


class Trajectory(nn.Module):
    def __init__(self,prep,h):
        super().__init__()
        from models_g2 import Encoder
        d=prep.d; spec=prep.spec
        self.head=spec['head']
        n_out=5 if self.head=='BASIS' else h
        nf,nc=d.x.shape[1],d.c.shape[1]
        if spec['encoder']=='LINEAR':
            self.encoder=None
            self.decode=nn.Linear(nf*6+nc,n_out)
        else:
            width=24 if spec['encoder']=='Crossformer' else 16
            self.encoder=Encoder(spec['encoder'],nf,width)
            self.decode=nn.Sequential(nn.Linear(nc+width,2*width),nn.SiLU(),nn.Linear(2*width,n_out))
        t=np.arange(1,h+1,dtype=np.float32)/h
        basis=np.vstack([t*comb(4,k)*t**k*(1-t)**(4-k) for k in range(5)])
        self.register_buffer('basis',torch.as_tensor(basis),persistent=False)
        normal=np.clip(2*np.asarray(d.norm['endpoint_scale'][:h]),.35,6.)
        self.register_buffer('amplitude',torch.as_tensor(normal,dtype=torch.float32),persistent=False)

    def forward(self,x,c,prior,gs,A,rho):
        a=x.flatten(1) if self.encoder is None else self.encoder(x)
        coefficient=self.decode(torch.cat([a,c],1))
        q=prior[:,1:]
        if self.head=='BASIS':
            coefficient=coefficient@self.basis
        if self.head in ('LOG','BASIS'):
            future=q*torch.exp(1.2*torch.tanh(coefficient))
        else:
            z=torch.tanh(coefficient)
            scale=self.amplitude if self.head=='NORMALIZED' else q.new_tensor(3.)
            amplitude=torch.where(z>=0.,scale,torch.minimum(scale,(q-.1).clamp_min(0.)))
            future=q+amplitude*z
        gp=torch.cat([prior[:,:1],future],1)
        return gp,gp@A+gs[:,None]*rho


class Case:
    def __init__(self,prep,h):
        from physics_g3 import sensor_matrix
        self.p=prep
        self.d=prep.d
        self.h=h//5 or 24
        self.hs=[h] if h else list(H)
        self.idx=np.array(self.hs)//5-1
        self.sc=[k//5 for k in (5,15,30,60,120) if k//5<=self.h]
        self.scale=tensor([max(.25,self.d.norm['endpoint_scale'][k-1]) for k in self.sc])
        a,rho=sensor_matrix(prep.d.kin,self.h)
        self.A,self.rho=tensor(a),tensor(rho)
        self.q=tensor(prep.q[:,:self.h])
        self.prior=tensor(prep.prior[:,:self.h+1])

    def model(self):
        return Trajectory(self.p,self.h).to(DEV)

    def forward(self,m,i):
        from physics_g3 import rolled
        d=self.d
        gp,pred=m(d.x[i],d.c[i],self.prior[i],self.p.anchor[i],self.A,self.rho)
        residual=torch.stack([r.square().mean(1) for r in rolled(gp,self.q[i],self.sc)],1)
        return pred[:,self.idx],gp,residual


def detach(params):
    return torch.cat([p.detach().reshape(-1) for p in params])


def grad_vec(value,parameters,retain_graph):
    return detach(torch.autograd.grad(value,parameters,retain_graph=retain_graph))


def config_update(a,b):
    """Two-gradient specialization of the equal-weight projection-length operator."""
    na,nb=a.norm(),b.norm()
    normal=a/na.clamp_min(1e-24)+b/nb.clamp_min(1e-24)
    n=normal.norm()
    u=normal/n.clamp_min(1e-15)
    proj=torch.dot(u,a)+torch.dot(u,b)
    return torch.where((na<1e-22)|(nb<1e-22),a+b,torch.where(n<1e-7,torch.zeros_like(a),u*proj.clamp_min(0.)))


def gradient_report(a,b,chosen,actual):
    def prod(p,q):
        return torch.dot(p,q)/(p.norm()*q.norm()).clamp_min(1e-20)
    before=torch.minimum(prod(a,a+b),prod(b,a+b))
    after=torch.minimum(prod(a,chosen),prod(b,chosen))
    effective=torch.minimum(prod(a,actual),prod(b,actual))
    return torch.stack((prod(a,b),before,after,effective,a.norm(),b.norm()))


def regime_masks(y,anchor):
    yi=np.rint(y.astype(float)*100).astype(np.int64)
    ai=np.rint(anchor.astype(float)*100).astype(np.int64)
    d=np.abs(yi-ai)
    return {'low':yi<390,'usual':(yi>=390)&(yi<=1000),'high':yi>1000,
            'excursion_le1':d<=100,'excursion_1_3':(d>100)&(d<=300),'excursion_gt3':d>300}


@torch.no_grad()
def infer(case,m,indices):
    m.eval()
    result=[[],[],[]]
    for rows in np.array_split(indices,max(1,(len(indices)+1535)//1536)):
        for dst,value in zip(result,case.forward(m,rows)):
            dst.append(value.detach().cpu().numpy())
    return tuple(np.concatenate(x,axis=0) for x in result)
