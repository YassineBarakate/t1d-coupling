"""Original C0 and G2 decoders with a fixed-size optional past representation."""
from math import comb
from types import SimpleNamespace
import sys
import numpy as np
import torch
from torch import nn
from historical import old, ns, definitions, f, v5, ROOT
from design import rows,bins,normalized_bins

# The historical G2 constructor imports the native Encoder at instantiation.
sys.modules["models_g2"]=SimpleNamespace(Encoder=old.Encoder)
g2_scope=dict(np=np,torch=torch,nn=nn,comb=comb)
definitions("v5g2","models_g2v5",["Trajectory"],g2_scope)
Trajectory=g2_scope["Trajectory"]

def make_tokens(raw,n):
    """Mean per band of consecutive bins, oldest first. Empty slots are explicitly masked."""
    edges=np.linspace(0,raw.shape[1],n+1).astype(int)
    out=np.zeros((len(raw),n,10),np.float32)
    for j,(a,b) in enumerate(zip(edges[:-1],edges[1:])):
        if a==b: continue
        sub=raw[:,a:b]
        out[:,j]=sub.mean(1)
        # Glucose summaries average only bins with measurements. Slopes require two.
        for col,mask in ((0,3),(1,3),(2,5)):
            out[:,j,col]=sub[:,:,col].sum(1)/np.maximum(1,sub[:,:,mask].sum(1))
    return out

def context(p,t,anchor,length,adapted):
    out=old.synth_context(p,t,anchor,f.cascade(p))
    if adapted:
        # Condition on current mechanistic cascade in every arm; truncate explicit event-history features.
        for col,field,scale in ((3,"D",(20.,30.)),(6,"B",(2.,3.))):
            ss=p[field];last=np.maximum.accumulate(np.where(ss>0,np.arange(len(ss)),-1000000))
            out[:,col]=np.log1p(np.minimum(length,t-last[t]))/np.log(1441)
            cs=np.r_[0.,np.cumsum(ss,dtype=float)]
            for off,w in enumerate((30,120)):
                out[:,col+1+off]=np.log1p((cs[t+1]-cs[(t+1-min(w,length)).clip(0)])/scale[off])
    return out

class Prepared:
    def __init__(self,p,s,period,family,length,anchor,gains,device,normal=None):
        self.s=s;self.pid=p["pid"];self.device=device;self.family=family;self.length=length;self.anchor=anchor
        t=s["t"]
        if normal is None: self.fit,self.val=rows(s,period)
        else: self.fit,self.val=np.empty(0,int),np.empty(0,int)
        kind="C2" if family=="C0" else "HUBER"
        native=gains[kind]
        k=f.Kinetics(**native["kinetics"])
        state=v5.initial_states(p,t,k)
        self.state=state
        q=old.factors(state[:,1:7],p["u"][t],k,np.array(native["theta"]))
        ck=f.Kinetics(**gains["C2"]["kinetics"])
        if kind=="C2": common=q
        else:
            common=old.factors(f.cascade(p,ck)[t],p["u"][t],ck,np.asarray(gains["C2"]["theta"]))
        ds=object.__new__(old.Windows)
        ds.t=t;ds.p=p;ds.y=s["y"].astype(np.float32);ds.mask=s["mask"];ds.anchor=s["anchor"].astype(np.float32)
        ds.ctx=context(p,t,ds.anchor,length,not anchor)
        self.norm=ds.normalize(self.fit) if normal is None else normal
        n=6 if family=="C0" else 12
        if anchor:
            ds.raw_token=old.tokenise(p,t,length)
            ds.cache={}
            previous=ns["DEVICE"];ns["DEVICE"]=device
            try: self.x,self.c=ds.transform(self.norm)
            finally: ns["DEVICE"]=previous
        else:
            raw,_,_=bins(p,t,length)
            self.x=self.tensor(make_tokens(normalized_bins(raw,self.norm),n))
            self.c=self.tensor((ds.ctx-np.asarray(self.norm["ctx_mean"]))/np.asarray(self.norm["ctx_scale"]))
        self.q=self.tensor(q);self.common=self.tensor(common)
        self.base=self.tensor(old.ode_prior(state[:,0],q));self.gs=self.tensor(ds.anchor)
        self.y=self.tensor(s["y"]);self.mask=self.tensor(s["mask"],torch.bool)
        self.A,self.rho=map(self.tensor,old.sensor_matrix(k,24))
        self.scales=self.tensor(np.maximum(.25,self.norm["endpoint_scale"]))
    def tensor(self,a,dtype=torch.float32):
        return torch.as_tensor(a,device=self.device,dtype=dtype)
    def net(self,h):
        cap=h//5 or 24
        dim=self.x.shape[1]
        if self.family=="C0": base=old.SplineNet(dim,self.c.shape[1],16,cap,True)
        else:
            base=Trajectory(SimpleNamespace(d=SimpleNamespace(x=self.x,c=self.c,norm=self.norm),
                          spec=dict(encoder="Crossformer",head="LOG")),cap)
        return Network(base,self.anchor).to(self.device)
    def forward(self,net,ids,h):
        cap=h//5 or 24
        return net(self.x[ids],self.c[ids],self.base[ids,:cap+1],self.gs[ids],self.A[:cap+1,:cap],self.rho[:cap])

class Network(nn.Module):
    def __init__(self,decoder,anchor):
        super().__init__()
        self.decoder=decoder
        self.adapter=None if anchor else nn.Linear(10,5,bias=False)
        if self.adapter is not None:
            nn.init.zeros_(self.adapter.weight)
    def forward(self,x,c,base,gs,A,rho):
        if self.adapter is not None:
            z=x[:,:,[1,2,6,7,8]]+self.adapter(x)
            # Channel 1 retains its historical availability semantics for the attention mask.
            x=torch.cat((z[:,:,:1],x[:,:,4:5],z[:,:,1:]),-1)
        gp,y=self.decoder(x,c,base,gs,A,rho)
        return y,gp

