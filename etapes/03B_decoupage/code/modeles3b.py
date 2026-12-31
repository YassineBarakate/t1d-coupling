"""Bras D, S, P0, P. Encodeur Crossformer de A1 (sources g2/models_g2.py) et decodeur LOG de A1 (v5g2/models_g2v5.py)."""
from commun import *
import math,time,torch; from torch import nn; from torch.nn import functional as F
assert torch.cuda.is_available(),'CUDA absent : arret'
import v3_core as core,v5_final as v5
from c_population import charge,rapport
DEV=v5.select_device('cuda'); BATCH=2048; EPOCHS=25; LAM={'D':0.,'S':0.,'P0':0.,'P':.003}; BRAS=('D','S','P0','P'); DUR=(1,3,6,12,24); K=core.K
def attention(w): return nn.TransformerEncoderLayer(w,2,dim_feedforward=2*w,dropout=0.,activation='gelu',batch_first=True,norm_first=False)
class Encodeur(nn.Module):
    """Crossformer 60 min de A1 : 12 pas, 6 canaux, patchs de 4, largeur 24. CGM toujours complet ici."""
    def __init__(s,nt=12,w=24,div=6):
        super().__init__(); s.w=w; s.patch_start=nn.Linear(4,w); s.positions=nn.Parameter(torch.zeros(1,nt//4,w)); s.core=attention(w); s.cross=attention(w); s.channel=nn.Parameter(torch.zeros(1,1,div,w)); s.average=nn.Linear(w*div,w)
    def forward(s,x):
        b,t,c=x.shape; z=s.core(s.patch_start(x.transpose(1,2).reshape(b*c,-1,4))+s.positions)
        z=z.reshape(b,c,-1,s.w).transpose(1,2)+s.channel; z=s.cross(z.reshape(-1,c,s.w)).reshape(b,-1,c,s.w)
        return s.average(z[:,-1].reshape(b,-1))
class Reseau(nn.Module):
    def __init__(s,bras,nc,A,rho):
        super().__init__(); s.bras=bras; s.enc=Encodeur(); h,n=(63,7) if bras=='D' else (48,24); s.dec=nn.Sequential(nn.Linear(nc+24,h),nn.SiLU(),nn.Linear(h,n)); s.register_buffer('A',A); s.register_buffer('rho',rho)
    def forward(s,x,c,prior,g0):
        a=torch.exp(1.2*torch.tanh(s.dec(torch.cat([s.enc(x),c],1))))
        if s.bras=='D': return g0[:,None]*a,None
        gp=torch.cat([prior[:,:1],prior[:,1:]*a],1); return (gp@s.A+g0[:,None]*s.rho)[:,HK-1],gp
def capteur(): A,r=v5.sensor_matrix(K.tauC); return torch.as_tensor(A,dtype=torch.float32,device=DEV),torch.as_tensor(r,dtype=torch.float32,device=DEV)
def pop(): return verifier('PARAMETRES_POPULATION_LOCK')
def physique(z,u,gp0,tdd,p):
    """q (n,24,3) et prior (n,25) : kappa_I x TDDref/TDD borne, basal futur constant, aucun evenement futur."""
    kin=v5.replace(K,SG=p['SG']); x=np.column_stack((gp0,z,gp0)).astype(float); L,R,Me=v5.quadrature_components(x,np.asarray(u,float),K); r=rapport(np.asarray(tdd,float),p['TDD_reference'])[:,None]
    q=v5.coefficients((L*r,R*r,Me),(p['kappa_I'],p['kappa_M'],p['Gref']),kin.SG); return q,v5.prior_and_sensor(x,q,K.tauC)[0]
def contexte(c,tdd,p): return np.column_stack((c,np.log(np.clip(np.where(np.isfinite(tdd),tdd,p['TDD_reference']),1.,None)/p['TDD_reference']),~np.isfinite(tdd))).astype(np.float32)
def poids(pat): n=np.bincount(pat); w=1/n[pat]; return (w/w.mean()).astype(np.float32)
def normes():
    f=S/'NORMES.json'
    if f.exists(): return lire(f)
    p=pop(); pat=np.array(charge('TRAIN','pat')); w=poids(pat).astype(float); w/=w.sum(); g=np.array(charge('TRAIN','x')[:,:,0]); m=float((w@g).mean()); s=float(np.sqrt((w@(g-m)**2).mean())); c=contexte(np.array(charge('TRAIN','c')),np.array(charge('TRAIN','tdd')),p); mu=w@c; sd=np.sqrt(w@(c-mu)**2).clip(.05); y=np.array(charge('TRAIN','y')); g0=np.array(charge('TRAIN','g0'))[:,None]; e=np.sqrt(w@(y-g0)**2)
    f.write_text(json.dumps(dict(centre=m,echelle=s,ctx_mu=mu.tolist(),ctx_sd=sd.tolist(),echelle_horizon=e.tolist()))); return lire(f)
class Jeu:
    """Donnees d'une partition sur GPU. q (residu physique) seulement pour TRAIN."""
    def __init__(s,part,avec_q=False,sel=None):
        p=pop(); N=normes(); t=lambda a:torch.as_tensor(np.ascontiguousarray(a),dtype=torch.float32,device=DEV); ch=lambda q:np.array(charge(part,q) if sel is None else charge(part,q)[sel])
        x=ch('x'); x[:,:,0]=(x[:,:,0]-N['centre'])/N['echelle']; s.x=t(x); del x; tdd=ch('tdd'); s.c=t((contexte(ch('c'),tdd,p)-np.array(N['ctx_mu'],np.float32))/np.array(N['ctx_sd'],np.float32)); s.y=t(ch('y')); s.g0=t(ch('g0')); z,u,gp0=ch('z'),ch('u'),ch('gp0'); s.gp0=t(gp0); s.pat=ch('pat'); s.n=len(s.pat); s.w=t(poids(s.pat)); s.q=torch.empty((s.n,24,3),device=DEV) if avec_q else None; s.prior=torch.empty((s.n,25),device=DEV)
        for a in range(0,s.n,100000):
            j=slice(a,a+100000); q,b=physique(z[j],u[j],gp0[j],tdd[j],p); s.prior[j]=t(b)
            if avec_q: s.q[j]=t(q)
        assert bool((s.prior>0).all()&torch.isfinite(s.prior).all()); s.ech=t(np.maximum(.25,np.array(N['echelle_horizon'])[[0,2,3,4,6]]))
    def base(s,bras,i): return s.gp0[i][:,None].expand(-1,25) if bras=='S' else s.prior[i]
WT=torch.as_tensor(WA/WA.sum(),dtype=torch.float32,device=DEV)
def perte(J,net,i,lam):
    y,gp=net(J.x[i],J.c[i],J.base(net.bras,i),J.g0[i]); t=J.y[i]; w=J.w[i]; e=((y-t)/t.clamp_min(2.2)).abs(); obs=(w*(torch.where(e<.15,e.square()/.30,e-.075)@WT)).mean()
    if lam==0: return obs,torch.zeros((),device=DEV)
    return obs,(w*(v5.integral_defect(gp,J.q[i],list(DUR))/J.ech.square()).mean(1)).mean()
@torch.no_grad()
def prevoir(J,net,pas=16384):
    net.eval(); r=[]
    for a in range(0,J.n,pas): i=slice(a,a+pas); r.append(net(J.x[i],J.c[i],J.base(net.bras,i),J.g0[i])[0])
    y=torch.cat(r); assert bool(torch.isfinite(y).all()&(y>0).all()); return y
def mard_patient(J,y):
    """(patients,7) : MARD par patient puis horizon."""
    e=((y-J.y).abs()/J.y).double(); p=torch.as_tensor(J.pat,dtype=torch.long,device=DEV); k=int(p.max())+1; return (100*torch.zeros((k,7),dtype=torch.double,device=DEV).index_add_(0,p,e)/torch.bincount(p,minlength=k).clamp_min(1)[:,None]).cpu().numpy()
def poids_sha(sd): h=hashlib.sha256(); [h.update(v.detach().cpu().contiguous().numpy().tobytes()) for v in sd.values()]; return h.hexdigest()
def creer(bras,seed,nc): v5.seed_all(seed); return Reseau(bras,nc,*capteur()).to(DEV)
def entrainer(J,E,bras,seed,lr,rd,stop=None,epochs=EPOCHS):
    """AdamW, cosinus, meilleure epoque sur DEV (MARD moyenne 60/90/120, poids egal par patient). Reprise a chaque epoque."""
    rd.mkdir(parents=True,exist_ok=True); net=creer(bras,seed,J.c.shape[1]); init=poids_sha(net.state_dict()); ide=dict(bras=bras,seed=seed,lr=lr,init=init,batch=BATCH,epochs=epochs,n=J.n); opt=torch.optim.AdamW(net.parameters(),lr=lr,weight_decay=1e-4); nb=math.ceil(J.n/BATCH); hist=[]; e0=0; best=None; f=rd/'reprise.pt'; sec=0.; bs=float('inf'); be=0
    if f.exists():
        assert (rd/'reprise.sha256').read_text()==sha(f),'point de reprise corrompu'; k=torch.load(f,map_location='cpu',weights_only=False); assert k['ide']==ide; net.load_state_dict(k['net']); opt.load_state_dict(k['opt']); hist,e0,sec,best,bs,be=k['hist'],k['ep'],k['sec'],k['best'],k['bs'],k['be']
    pas=e0*nb
    for ep in range(e0+1,(stop or epochs)+1):
        t0=time.perf_counter(); net.train(); o=torch.as_tensor(np.random.default_rng(seed+ep*23171).permutation(J.n),device=DEV); tot=torch.zeros(2,device=DEV)
        for a in range(0,J.n,BATCH):
            i=o[a:a+BATCH]
            for g in opt.param_groups: g['lr']=1e-5+.5*(lr-1e-5)*(1+math.cos(math.pi*pas/(nb*epochs-1)))
            opt.zero_grad(set_to_none=True); ob,ph=perte(J,net,i,LAM[bras]); (ob+LAM[bras]*ph).backward(); nn.utils.clip_grad_norm_(net.parameters(),5.,error_if_nonfinite=True); opt.step(); pas+=1; tot+=torch.stack((ob.detach(),ph.detach()))*len(i)/J.n
        m=mard_patient(E,prevoir(E,net)).mean(0); sc=float(m[4:].mean()); torch.cuda.synchronize(); sec+=time.perf_counter()-t0; hist.append(dict(epoque=ep,obs=float(tot[0]),phys=float(tot[1]),DEV=m.round(4).tolist(),DEV_long=sc,sec=sec))
        if sc<bs: bs,be,best=sc,ep,{k:v.detach().cpu().clone() for k,v in net.state_dict().items()}
        tmp=rd/'reprise.tmp'; torch.save(dict(ide=ide,net=net.state_dict(),opt=opt.state_dict(),hist=hist,ep=ep,sec=sec,best=best,bs=bs,be=be),tmp); tmp.replace(f); (rd/'reprise.sha256').write_text(sha(f))
    if len(hist)==epochs and not (rd/'fini.json').exists():
        torch.save(best,rd/'meilleur.pt'); (rd/'fini.json').write_text(json.dumps(dict(**ide,parametres=sum(v.numel() for v in net.parameters()),meilleure_epoque=be,DEV_long=bs,secondes=sec,sha_meilleur=sha(rd/'meilleur.pt'),final=poids_sha(net.state_dict()),hist=hist)))
    return net,hist
