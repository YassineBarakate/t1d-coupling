"""Bras de l'etape 2 : A1/C0 d'origine, avec Gp0 corrige (G) ou fiabilite causale (F) en ajout initialise a zero."""
import os
os.environ.update(CUBLAS_WORKSPACE_CONFIG=':4096:8',MKL_THREADING_LAYER='SEQUENTIAL',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import json,hashlib,math,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np,pandas as pd,torch
from torch import nn
assert torch.cuda.is_available(),'CUDA absent : arret'
import networks,design,v5_final as v5,v3_core as core
DEV=v5.select_device('cuda'); O=Path(__file__).resolve().parent.parent
R=Path(os.path.join(os.environ['T1D_DONNEES'], 'archive_v5')); I=R/'T1D_V5_ADVANCED_COMPACT_EXTENDED/inputs'; P5=R/'T1D_P5_IDENTIFIABILITE_DYNAMIQUE'
P=('PAT1','PAT2','PAT3','PAT4'); H=(5,10,15,30,60,90,120); HI=np.array(H)//5-1; WA=np.array([1.,1,1,2,2,2,2]); SEEDS=(149,263,397); EPOCHS=25; BATCH=768; LAM=.003; BORNE=.3
SPEC={'B0':dict(famille='G2',prior='HUBER',G=False,F=False),'B1':dict(famille='G2',prior='P+',G=False,F=False),'B2':dict(famille='C0',prior='P+',G=False,F=False),
      'G':dict(famille='G2',prior='HUBER',G=True,F=False),'F':dict(famille='G2',prior='HUBER',G=False,F=True)}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(pid,select=False):
    k='evaluation' if select else 'train'; p=dict(np.load(I/f'{k}/{pid}_clinical.npz')); s=dict(np.load(I/f'{k}/{pid}_support.npz'))
    if select:
        q=np.isin(s['split'],('train','select')); s={a:s[a][q] for a in ('t','y','mask','anchor','split')}; end=int(s['t'].max())+121
        for a in ('u','B','D'): p[a]=p[a][:end]
        for a in ('y','valid'): p[a]=p[a][:(end-1)//5+1]
    p.update(pid=pid,n=len(p['u'])); return p,s
def gains(pid,per,prior):
    if prior=='HUBER': return json.loads((I/f'gains_{per}.json').read_text())[pid]
    if per=='FULL':
        g=json.loads((O/'etape2/PPLUS_FULL_LOCK.json').read_text())[pid]; th=[g[k] for k in ('kappa_I','kappa_M','Gref','SG')]; arm=g['choix']
    else:
        fold={'P1':2,'P2':3}[per]; s=pd.read_csv(P5/'SELECTION_INTERNAL.csv',dtype={'patient':str}); q=pd.read_csv(P5/'PARAMETER_ESTIMATES.csv',dtype={'patient':str})
        verifier_pplus(pid,per,fold)
        s=s[(s.patient==pid)&(s.fold==fold)&(s.panel=='C')&s.arm.isin(['B0_LOCAL','B1_I0','B2_I0'])&s.guard].sort_values('long_mard'); arm=s.arm.iloc[0]
        a,m=(arm,'CONTINUOUS') if arm=='B0_LOCAL' else arm.split('_'); q=q[(q.patient==pid)&(q.fold==fold)&(q.panel=='C')&(q.arm==a)&(q['mode']==m)].set_index('parameter').value
        th=[float(q[k]) for k in ('kappa_I','kappa_M','Gref','SG')]
    row=dict(theta=th[:3],kinetics=asdict(replace(core.K,SG=th[3])),choix=arm); return dict(HUBER=row,C2=row)
def verifier_pplus(pid,per,fold):
    """Aucune cible d'ajustement ou de choix de P+ dans la validation du pli."""
    c=pd.read_csv(P5/'CHRONOLOGY_PROVENANCE.csv',dtype={'patient':str}); c=c[(c.patient==pid)&(c.fold==fold)&(c.panel=='C')]; assert len(c)==1; c=c.iloc[0]
    s=dict(np.load(I/f'train/{pid}_support.npz')); deb=int(s['t'][design.rows(s,per)[1]].min())
    fit,choix=int(c.fit_end_min),int(c.internal_last)+120
    assert fit<deb and choix<deb,f'FUITE P+ {pid} {per}'
    return dict(patient=pid,pli=per,derniere_cible_ajustement=fit,derniere_cible_choix=choix,premiere_origine_validation=deb,marge_min=deb-max(fit,choix))
def fiabilite(p,t):
    """Depuis le dernier repas note, nombre de repas notes sur 24 h et 7 j. Passe seulement, fermee a t."""
    m=p['D']>0; last=np.maximum.accumulate(np.where(m,np.arange(len(m)),-10**6))[t]; c=np.r_[0,np.cumsum(m)]
    f=[np.log1p(np.minimum(t-last,10080))]
    for w in (1440,10080): f.append((c[t+1]-c[np.maximum(t+1-w,0)])*w/np.minimum(t+1,w))
    return np.column_stack(f)
class Donnees:
    def __init__(self,p,s,per,spec,norm=None,dev=DEV):
        fam,g=spec['famille'],gains(p['pid'],per,spec['prior']); self.gains=g
        self.d=networks.Prepared(p,s,per,fam,60,True,g,dev,None if norm is None else norm['base']); d=self.d; self.s=s; self.dev=dev
        self.fit,self.val=(np.flatnonzero(s['split']=='train'),np.flatnonzero(s['split']=='select')) if norm is not None and per=='FULL' else (d.fit,d.val)
        q=d.q.double().cpu().numpy(); q0=q.copy(); q0[:,:,2]=0; self.hom=d.tensor(networks.old.ode_prior(np.ones(len(q)),q0))
        f=fiabilite(p,s['t']); fn=dict(mu=f[d.fit].mean(0).tolist(),sd=np.maximum(.05,f[d.fit].std(0)).tolist()) if norm is None else norm['fiab']
        self.f=d.tensor((f-np.array(fn['mu']))/np.array(fn['sd'])); self.norm=dict(base=d.norm,fiab=fn)
        self.gx=torch.cat([d.x[:,:,0],d.x[:,:,1],d.c],1)
class Modele(nn.Module):
    def __init__(self,D,spec,seed):
        super().__init__(); v5.seed_all(seed); self.base=D.d.net(0); self.spec=spec
        torch.manual_seed(seed+10**6)   # modules ajoutes : tirage separe, poids de base identiques a B0
        if spec['G']:
            self.g=nn.Sequential(nn.Linear(D.gx.shape[1],16),nn.SiLU(),nn.Linear(16,1)).to(D.dev); nn.init.zeros_(self.g[2].weight); nn.init.zeros_(self.g[2].bias)
        if spec['F']:
            self.f=nn.Linear(3,self.base.decoder.decode[0].out_features,bias=False).to(D.dev); nn.init.zeros_(self.f.weight)
    def forward(self,D,i):
        d=D.d; b=d.base[i]; self.delta=None
        if self.spec['G']: self.delta=BORNE*torch.tanh(self.g(D.gx[i]))[:,0]; b=b+D.hom[i]*(b[:,:1]*torch.expm1(self.delta)[:,None])
        h=self.base.decoder.decode[0].register_forward_hook(lambda m,a,out:out+self.f(D.f[i])) if self.spec['F'] else None
        try: return self.base(d.x[i],d.c[i],b,d.gs[i],d.A,d.rho)
        finally:
            if h: h.remove()
def coef(mask,dev):
    c=np.zeros(24); n=mask[:,HI].sum(0); c[HI]=WA/WA.sum()/n; return torch.as_tensor(c,dtype=torch.float32,device=dev)
def perte(D,net,i,c):
    d=D.d; y,gp=net(D,i); m=d.mask[i]; tg=torch.where(m,d.y[i],torch.ones_like(y)); e=((y-tg)/tg.clamp_min(2.2)).abs()
    obs=(torch.where(m,torch.where(e<.15,e.square()/.30,e-.075),0.)*c).sum(); W=list(v5.DURATIONS); r=v5.integral_defect(gp,d.q[i],W)
    return obs,(r/d.scales[[w-1 for w in W]].square()).mean(1).sum()
@torch.no_grad()
def prevoir(D,net,ix):
    net.eval(); a,b,c=[],[],[]
    for k in range(0,len(ix),BATCH):
        y,g=net(D,ix[k:k+BATCH]); assert bool(torch.isfinite(y).all()&(y>0).all()&(g>0).all()); a.append(y[:,HI].cpu().numpy()); b.append(g[:,0].cpu().numpy()); c.append(net.delta.cpu().numpy() if net.delta is not None else np.zeros(len(y)))
    return np.concatenate(a).astype(float),np.concatenate(b),np.concatenate(c)
def poids_sha(sd): h=hashlib.sha256(); [h.update(v.detach().cpu().contiguous().numpy().tobytes()) for v in sd.values()]; return h.hexdigest()
def entrainer(D,spec,seed,rd,epochs=EPOCHS,stop=None):
    """AdamW, cosinus sur 25 epoques, epoque finale fixe ; reprise a chaque epoque."""
    rd.mkdir(parents=True,exist_ok=True); net=Modele(D,spec,seed); init=poids_sha(net.base.state_dict()); opt=torch.optim.AdamW(net.parameters(),lr=.001,weight_decay=1e-4)
    ii=D.fit; c=coef(D.s['mask'][ii],D.dev); nb=math.ceil(len(ii)/BATCH); hist=[]; e0=0; step=0; f=rd/'reprise.pt'; sec=0.; orders=hashlib.sha256()
    if f.exists():
        assert (rd/'reprise.sha256').read_text()==sha(f),'point de reprise corrompu'
        k=torch.load(f,map_location='cpu',weights_only=False); assert k['init']==init and k['norm']==D.norm; net.load_state_dict(k['net']); opt.load_state_dict(k['opt']); hist=k['hist']; e0=k['epoque']; step=e0*nb; sec=k['sec']
    for ep in range(1,(stop or epochs)+1):
        order=np.random.default_rng(seed+ep*23171).permutation(ii); orders.update(order.tobytes())
        if ep<=e0: continue
        t0=time.perf_counter(); net.train(); tot=torch.zeros(2,device=D.dev); gmax=0.
        for k in range(0,len(order),BATCH):
            i=order[k:k+BATCH]
            for g in opt.param_groups: g['lr']=1e-5+.5*(1e-3-1e-5)*(1+math.cos(math.pi*step/(nb*epochs-1)))
            opt.zero_grad(set_to_none=True); obs,phy=perte(D,net,i,c); (obs*len(ii)/len(i)+LAM*phy/len(i)).backward()
            gmax=max(gmax,float(nn.utils.clip_grad_norm_(net.parameters(),5.,error_if_nonfinite=True))); opt.step(); step+=1; tot+=torch.stack((obs.detach(),phy.detach()/len(ii)))
        sec+=time.perf_counter()-t0; hist.append(dict(epoque=ep,obs=float(tot[0]),phys=float(tot[1]),grad_max=gmax,sec=sec))
        tmp=rd/'reprise.tmp'; torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),hist=hist,epoque=ep,init=init,norm=D.norm,sec=sec),tmp); tmp.replace(f); (rd/'reprise.sha256').write_text(sha(f))
    return net,dict(init_base=init,ordre=orders.hexdigest(),pas=step,sec=sec,final=poids_sha(net.state_dict()),hist=hist,parametres=sum(q.numel() for q in net.parameters()))
