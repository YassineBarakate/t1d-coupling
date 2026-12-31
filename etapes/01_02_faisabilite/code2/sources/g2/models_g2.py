
"""Compact temporal encoders, bounded observation and separate physical/hybrid heads."""
import math
from torch import nn
from torch.nn import functional as F
from g2 import *
from data_g2 import parameters

class CausalConv(nn.Module):
    def __init__(self,width,dilation):
        super().__init__()
        self.conv=nn.Conv1d(width,width,3,dilation=dilation)
        self.padding=2*dilation
        self.norm=nn.LayerNorm(width)
    def forward(self,t):
        h=self.conv(F.pad(t.transpose(1,2),(self.padding,0))).transpose(1,2)
        return self.norm(t+F.silu(h))

def attention(w):
    return nn.TransformerEncoderLayer(w,2,dim_feedforward=2*w,dropout=0.,activation="gelu",
                                      batch_first=True,norm_first=False)

class Encoder(nn.Module):
    def __init__(self,family,nt,w=24,event_attention=False,div=6):
        super().__init__()
        self.family=family
        self.nt=nt
        self.event_attention=event_attention
        self.width=w
        self.nc=div
        self.patch=4
        if family=="MLP":self.core=nn.Sequential(nn.Linear(nt*div,w),nn.SiLU(),nn.Linear(w,w))
        elif family in ("LSTM","GRU"):
            self.core=getattr(nn,family)(div,w,batch_first=True)
            self.average=nn.Linear(w*2,w)
        elif family=="TCN":
            self.entrance=nn.Linear(div,w)
            self.core=nn.Sequential(*[CausalConv(w,d) for d in (1,2,4)])
            self.average=nn.Linear(w*2,w)
        else:
            self.patch_start=nn.Linear(self.patch,w)
            self.positions=nn.Parameter(torch.zeros(1,(nt+self.patch-1)//self.patch,w))
            self.core=attention(w)
            if family=="Crossformer":
                self.cross=attention(w)
                self.channel=nn.Parameter(torch.zeros(1,1,div,w))
            self.average=nn.Linear(w*div,w)
        if event_attention:
            self.events=nn.Sequential(nn.Linear(3,8),nn.SiLU(),nn.Linear(8,1))
            self.event_out=nn.Linear(div,w)

    def forward(self,x):
        b,t,c=x.shape
        if self.family=="MLP":
            s=self.core(x.flatten(1))
        elif self.family in ("LSTM","GRU"):
            z=self.core(x)[0]
            s=self.average(torch.cat([z[:,-1],z.mean(1)],1))
        elif self.family=="TCN":
            z=self.core(self.entrance(x))
            s=self.average(torch.cat([z[:,-1],z.mean(1)],1))
        else:
            pad=(-t)%self.patch
            z=F.pad(x.transpose(1,2),(pad,0)).reshape(b*c,-1,self.patch)
            padded=F.pad(x[:,:,1],(pad,0)).reshape(b,-1,self.patch).sum(-1)<=0.
            # Missing patches are masked in the glucose-derived channels. Event channels are continuous from the source.
            padded=padded[:,None].expand(-1,c,-1).clone()
            padded[:,3:]=False
            z=self.patch_start(z)+self.positions
            z=self.core(z,src_key_padding_mask=padded.reshape(b*c,-1))
            if self.family=="Crossformer":
                z=z.reshape(b,c,-1,self.width).transpose(1,2)
                z=z+self.channel
                z=self.cross(z.reshape(-1,c,self.width)).reshape(b,-1,c,self.width).transpose(1,2)
                z=z.reshape(b*c,-1,self.width)
            s=self.average(z[:,-1].reshape(b,-1))
        if self.event_attention:
            logits=self.events(x[:,:,3:]).squeeze(-1)
            recency=torch.linspace(-1.,0.,t,device=x.device)
            a=torch.softmax(logits+recency,1)
            s=s+self.event_out((x*a[...,None]).sum(1))
        return s

class Flow:
    def __init__(self,d,cal):
        theta,k=parameters(d.pid,cal)
        self.k=k
        self.theta=torch.as_tensor(theta,device=DEVICE)
        P,G=f.operators(k)
        z=f.cascade(d.p,k)
        powers=np.asarray([np.linalg.matrix_power(P,i) for i in range(121)])
        forcing=np.vstack([np.zeros((1,6)),np.cumsum(powers[:-1]@G,axis=0)])
        self.z=torch.as_tensor(z[d.t],device=DEVICE,dtype=torch.float32)
        for j,n in ((3,"u"),(5,"q")):
            series=z[d.t]@powers[:,j,:].T+d.p["u"][d.t,None]*forcing[:,j]
            setattr(self,n,torch.as_tensor(series,device=DEVICE,dtype=torch.float32))
    def calc(self,ids,gp,gsc,dx,d1,d2,theta,stop):
        k=self.k
        tt=torch.arange(stop+1,device=DEVICE,dtype=gp.dtype)
        old_q=torch.exp(-tt/k.tauG)
        X=self.u[ids,:stop+1]+dx[:,None]*torch.exp(-k.p2*tt)
        Q=self.q[ids,:stop+1]+old_q*(d2[:,None]+(tt/k.tauG)*d1[:,None])
        a=k.SG+theta[0]*(X[:,1:]+X[:,:-1])*.5
        src=k.SG*theta[2]+theta[1]*(Q[:,1:]+Q[:,:-1])*.5/k.tauG
        B=torch.exp(-torch.cumsum(a,1))
        plasma=B*(gp[:,None]+torch.cumsum((-torch.expm1(-a))*src/(a*B),1))
        rho=np.exp(-1/k.tauC);coef=1-k.tauC*(1-rho)
        rs=torch.exp(-tt[1:]/k.tauC)
        prior=torch.cat([gp[:,None],plasma[:,:-1]],1)
        sensor=rs*(gsc[:,None]+torch.cumsum(((1-rho-coef)*prior+coef*plasma)/rs,1))
        defect=plasma-prior-(-a*.5*(plasma+prior)+src)
        return sensor,plasma,defect

class Forecast(nn.Module):
    def __init__(self,spec,nt,dcontext):
        super().__init__()
        self.spec=spec
        w=spec["width"];mode=spec["mode"]
        self.mode=mode
        self.h=tuple(spec["horizons"])
        self.encoder=Encoder(spec["family"],nt,w,spec.get("event_attention",False))
        self.ctx=nn.Sequential(nn.Linear(dcontext,w),nn.SiLU())
        self.trunk=nn.Sequential(nn.Linear(2*w,w),nn.SiLU())
        num=len(self.h)
        self.head=nn.Linear(w,5 if mode=="P" else num*(3 if mode.startswith("M") else 1))
        if mode=="P":
            nn.init.zeros_(self.head.weight)
            nn.init.zeros_(self.head.bias)
        if mode=="Mconstant":
            self.constant=nn.Parameter(torch.zeros(len(self.h),3))
        if mode=="AR":
            self.rnn=nn.GRUCell(1,w)
            self.out=nn.Linear(w,1)
        if spec.get("joint"):
            self.gains=nn.Parameter(torch.zeros(2))
        else:self.gains=None

    def forward(self,t,c,anchor,base,ids,scales,flow=None,experts=None):
        z=self.trunk(torch.cat([self.encoder(t),self.ctx(c)],1))
        o=self.head(z)
        details={}
        if self.mode=="P":
            raw=torch.tanh(o)
            variant=self.spec.get("state_variant","full")
            at=anchor
            # Multiplicative latent corrections leave zero depots exactly zero.
            gp=base*torch.exp(.45*raw[:,0])
            gsc=(at+.6*raw[:,1]).clamp_min(.1) if variant not in ("anchor","identity") else at
            cur=flow.z[ids]
            dx=cur[:,3]*.4*raw[:,2] if variant in ("full","noQ") else torch.zeros_like(at)
            d1=cur[:,4]*.65*raw[:,3] if variant in ("full","noX") else torch.zeros_like(at)
            d2=cur[:,5]*.65*raw[:,4] if variant in ("full","noX") else torch.zeros_like(at)
            if variant=="identity": gp=base
            th=flow.theta
            if self.gains is not None:
                th=torch.cat([(th[:2]*torch.exp(.7*torch.tanh(self.gains))).clamp_min(1e-4),th[2:]])
                details["gain_penalty"]=self.gains.square().mean()
            s,pl,defect=flow.calc(ids,gp,gsc,dx,d1,d2,th,max(self.h))
            y=s[:,np.asarray(self.h)-1]
            details.update(gp=gp,gsc=gsc,dx=dx,d1=d1,d2=d2,theta=th,plasma_defect=defect,
                           penalty=raw.square().mean(),state=torch.cat([gp[:,None],(cur[:,3]+dx)[:,None],
                               cur[:,:3].flip(-1),cur[:,4:5]+d1[:,None],cur[:,5:6]+d2[:,None],gsc[:,None]],1))
            return y,details
        if self.mode.startswith("M"):
            assert experts is not None
            if self.mode=="Mconstant":
                o=self.constant.expand(len(z),-1,-1)
            else:o=o.reshape(-1,len(self.h),3)
            if self.mode in ("MnoPhys","MnoDirect","MnoPersist"):
                channel=("MnoPhys","MnoDirect","MnoPersist").index(self.mode)
                o=o+torch.tensor([float(-1e6) if i==channel else 0. for i in range(3)],device=o.device)
            prob=torch.softmax(o,2)
            return (experts*prob).sum(2),dict(gate=prob)
        if self.mode=="R":
            delta=5.*torch.tanh(o*scales/5.)
            return (experts[:,:,0]+delta).clamp_min(.1),dict(penalty=delta.square().mean()/25,delta=delta,
                                                          raw=experts[:,:,0]+delta)
        if self.mode=="AR":
            output=[]
            y=anchor
            for _ in range(max(self.h)//5):
                z=self.rnn((y-anchor)[:,None],z)
                y=(y+self.out(z).squeeze(1)*.5).clamp_min(.1)
                output.append(y)
            return torch.stack(output,1)[:,np.asarray(self.h)//5-1],{}
        raw=anchor[:,None]+scales*o
        return raw.clamp_min(.1),dict(raw=raw)

def supervised(model,src,scales,kind,weights):
    pred,truth,mask=src
    diff=pred-truth
    norm=diff/scales
    relative=diff/truth.clamp_min(PLAN["epsilon"])
    absolute=norm.abs()
    half=lambda v,a: torch.where(v.abs()<a,.5*v.square()/a,v.abs()-.5*a)
    if kind=="mse":point=norm.square()
    elif kind=="mae":point=absolute
    elif kind=="huber":point=half(norm,1.)
    elif kind=="relative":point=relative.abs()
    elif kind=="relative_huber":point=half(relative,.15)
    elif kind=="mix":point=.5*half(norm,1.)+.5*half(relative,.15)*4
    else:raise ValueError(kind)
    n=mask.sum(0)
    w=(n>0)*weights
    stat=(point*mask).sum(0)/n.clamp_min(1)
    return (stat*w).sum()/w.sum().clamp_min(1e-9)
