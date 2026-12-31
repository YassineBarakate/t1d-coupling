"""Matched predictive training. A fit has access to TRAIN and SELECT labels only."""
import copy,math
from torch.nn import functional as F
from g3 import *
from train_g2 import atomic_torch
from physics_g3 import support,ode_prior,sensor_matrix,rolled,SplineNet,factors

def config(name,phase="screen",kind="fixed",weight=.03,h=0,history=30,cal="C2",**kw):
    return dict(name=name,phase=phase,kind=kind,weight=float(weight),h=int(h),history=history,cal=cal,**kw)
def tensor(z):
    return torch.as_tensor(z,device=DEVICE,dtype=torch.float32)

class Case:
    def __init__(self,p,s,test=False,fold=None):
        self.w=d=Windows(p,"A",s["history"],include_test=test)
        self.tr=d.ind["train"];self.sel,self.cal=valparts(d)
        if fold is not None:
            tr,va=quantfold(d.t[self.tr])[fold]
            self.tr,self.sel=self.tr[tr],self.tr[va]
        assert d.t[self.tr].max()+120<d.t[self.sel].min()
        if not test:
            assert not d.mask[d.ind["test"]].any()
            assert not np.intersect1d(self.tr,self.cal).size
            d.mask[self.cal]=False
            d.y[self.cal]=0
            d.target=tensor(d.y)
            d.valid=torch.as_tensor(d.mask,device=DEVICE)
        self.norm=d.normalize(self.tr)
        self.x,self.c=d.transform(self.norm)
        self.a=tensor(d.anchor)
        self.h=s["h"]//5 or 24
        self.hs=[s["h"]] if s["h"] else list(H)
        self.idx=np.array(self.hs)//5-1
        self.sc=[z//5 for z in DURS if z//5<=self.h]
        self.scale=tensor([max(.25,self.norm["endpoint_scale"][k-1]) for k in self.sc])
        theta,kin=parameters(d.pid,s["cal"])
        q,_,_=support(d,theta,kin)
        self.kin=kin
        self.theta=theta
        self.q=tensor(q[:,:self.h])
        self.base=tensor(ode_prior(d.baseline,q[:,:self.h]))
        a,rho=sensor_matrix(kin,self.h)
        self.M,self.rho=tensor(a),tensor(rho)
        # A low or rapidly moving origin and a high origin form separate causal strata.
        self.groups=np.where((d.anchor<5)|(abs(d.ctx[:,2])>.60),1,np.where(d.anchor>10,2,0))
        self.quality=tensor((.60+.40*d.raw_token[:,:,1].mean(1))*(1-.25*d.raw_token[:,-1,2]))
        self.group_ids=[torch.as_tensor(self.tr[self.groups[self.tr]==j],device=DEVICE) for j in range(3)]
        self.group_t=torch.as_tensor(self.groups,device=DEVICE)
        self.day=np.floor(d.t/1440).astype(int)

    def model(self,s):
        return SplineNet(self.x.shape[1],self.c.shape[1],BASE["width"],self.h,not s.get("no_hard")).to(DEVICE)

    def forward(self,model,ids,scenario=None,stress=False):
        x,c=self.x[ids],self.c[ids]
        if stress:
            x=x.clone()
            x[:,1::3,:3]=0
            x[:,2::3,3:]=0
            c=c.clone();c[:,3:9]=0
        q,base=self.q[ids],self.base[ids]
        if scenario is not None:
            q,base=scenario[0][ids],scenario[1][ids]
        gp,pred=model(x,c,base,self.a[ids],self.M,self.rho)
        res=rolled(gp,q,self.sc)
        raw=torch.stack([v.square().mean(1) for v in res],1)
        return pred[:,self.idx],gp,raw,res,pred

def clip_sum(v):
    lo=(v-4).amin(0)
    hi=(v-.25).amax(0)
    for _ in range(28):
        mid=(lo+hi)*.5
        above=(v-mid).clamp(.25,4).mean(0)>1
        lo=torch.where(above,mid,lo)
        hi=torch.where(above,hi,mid)
    out=(v-(lo+hi)*.5).clamp(.25,4)
    assert float((out.mean(0)-1.).abs().max())<2e-5
    assert out.min()>=.25 and out.max()<=4.
    return out

class Control:
    def __init__(self,a,s):
        self.kind=s["kind"];self.lam=s["weight"]
        self.w=torch.ones(len(a.w.t),len(a.sc),device=DEVICE)
        self.mu=torch.zeros((3,len(a.sc)),device=DEVICE)
        self.eps=tensor(s.get("epsilon",np.ones((3,len(a.sc)))))
        self.prev=None;self.active=self.lam
        self.a=a
        self.stationarity=0.
    def penalty(self,res,ids):
        if self.kind=="AL":
            groups=self.a.group_t[ids]
            rows=[]
            for j in range(3):
                keep=groups==j
                z=keep.float()[:,None]
                n=z.sum()
                c=(res*z).sum(0)/n.clamp(min=1)-self.eps[j]
                m=self.mu[j]
                a=(torch.relu(m+.10*c).square()-m.square())/.20
                rows.append(a*(n/len(ids)))
            return torch.stack(rows).sum(0).mean()
        return (res*self.w[ids]).mean()*self.active
    @torch.no_grad()
    def update(self,res,ep):
        sums=[];slacks=[];dist=[]
        for j,i in enumerate(self.a.group_ids):
            z=res[i]
            q=z.mean(0)
            sums.extend(q.cpu().tolist())
            w=self.w[i]
            if self.kind in ("local","quality"):
                eps=q.clamp(min=1e-6)
                raw=1.+torch.log1p(z/eps)
                if self.kind=="quality":raw=1.+(raw-1)*self.a.quality[i,None]
                self.w[i]=clip_sum(.75*w+.25*raw)
            if self.kind=="minimax":
                grad=z-.35*(w-1.)
                new=clip_sum(w+.35*grad)
                dist.append(float((new-w).square().mean().sqrt()))
                self.w[i]=new
            if self.kind=="AL":
                gap=q-self.eps[j]
                self.mu[j]=torch.relu(self.mu[j]+.10*gap)
                slacks.extend(gap.cpu().tolist())
        w=self.w[self.a.tr]
        ess=float(w.sum().square()/w.square().sum()/w.numel())
        s=torch.flatten(w)
        return dict(weight_min=float(s.min()),weight_max=float(s.max()),weight_avg=float(s.mean()),ESS_fraction=ess,
                    saturated=float(((s<=.25001)|(s>=3.99999)).float().mean()),
                    penalty_weight=self.active,dual_mean=float(self.mu.mean()),dual_max=float(self.mu.max()),
                    dual_projected_step=max(dist,default=0.),slack_max=max(slacks,default=0.),
                    complementarity=float(abs(self.mu.reshape(-1)*tensor(slacks)).max()) if slacks else 0.,
                    normalized_TRAIN_MSE_groups=sums)

def observation(p,y,m,risk=False,anchor=None):
    e=(p-y)/y.clamp_min(2.2)
    v=torch.where(abs(e)<.15,e.square()/.30,abs(e)-.075)
    if risk:v=v*(1+.5*(y<3.9)+.25*((y-anchor[:,None]).abs()>3))
    return ((v*m).sum(0)/m.sum(0).clamp(min=1)).mean()

def error(p,y,m):
    v=np.where(m,abs(p-y)/np.maximum(.1,y),0.)
    return (100*v.sum(0)/m.sum(0)).tolist(),np.sqrt(np.where(m,(p-y)**2,0.).sum(0)/m.sum(0)).tolist()

@torch.no_grad()
def predict(a,model,rows,deep=False,stress=False,scenario=None):
    model.eval();out=[];res=[];gp=[];paths=[]
    for ids in np.array_split(rows,max(1,(len(rows)+1535)//1536)):
        p,b,r,rr,all_y=a.forward(model,ids,scenario=scenario,stress=stress)
        out.append(p.cpu().numpy());res.append(r.cpu().numpy())
        if deep:
            gp.append(b.cpu().numpy());paths.append(all_y.cpu().numpy())
    return np.concatenate(out),np.concatenate(res),np.concatenate(gp) if gp else None,np.concatenate(paths) if paths else None

def gradient(a,model,ids,s,control):
    p,g,r,_,_=a.forward(model,ids)
    y=a.w.target[ids][:,a.idx];m=a.w.valid[ids][:,a.idx]
    v=observation(p,y,m,s.get("risk"),a.a[ids])
    phys=(r/a.scale.square()).mean()
    ps=list(model.parameters())
    g1=torch.autograd.grad(v,ps,retain_graph=True,allow_unused=True)
    g2=torch.autograd.grad(phys,ps,allow_unused=True)
    def stat(xx,yy):
        n=lambda z:sum(float(x.square().sum()) for x in z if x is not None)**.5
        u,v=n(xx),n(yy)
        dot=sum(float((x*y).sum()) for x,y in zip(xx,yy) if x is not None and y is not None)
        return [u,v,dot/max(u*v,1e-30)]
    return dict(total=stat(g1,g2),encoder=stat(g1[:len(list(model.encoder.parameters()))],g2[:len(list(model.encoder.parameters()))]),
       decoder=stat(g1[len(list(model.encoder.parameters())):],g2[len(list(model.encoder.parameters())):]))

def folder_of(p,s,seed):
    return C/"predict"/s["phase"]/p["pid"]/s["name"]/str(seed)

def fit(p,s,seed,a=None,epochs=None):
    if a is None:a=Case(p,s,fold=s.get("fold"))
    path=folder_of(p,s,seed)
    path.mkdir(exist_ok=True,parents=True)
    ident=key(s,seed,p["pid"],PLAN,code_shas("fit_g3","physics_g3","g3"),digest(G2/"code/data_g2.py"))
    target_epochs=epochs or BASE["screen_epochs"]
    dt=path/"done.json";rp=path/"resume.pt";bp=path/"best.pt"
    if dt.exists():
        pp=read(dt)
        assert pp["identity"]==ident and pp["checkpoint_sha256"]==digest(bp)
        if pp["epochs"]>=target_epochs:return pp
    started=pd.Timestamp.now(tz="UTC").isoformat()
    torch.manual_seed(seed)
    gen=np.random.default_rng(seed)
    model=a.model(s)
    initial=hashlib.sha256(b"".join(v.detach().cpu().numpy().tobytes() for v in model.state_dict().values())).hexdigest()
    opt=torch.optim.AdamW(model.parameters(),lr=BASE["lr"],weight_decay=1e-4)
    sch=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,patience=4,factor=.5,min_lr=1e-5)
    con=Control(a,s)
    steps=0;rows=[];best=float("inf");best_state=None;epbest=0;best_w=None;elapsed=0.;first=0;plateau=0
    if s.get("frozen"):
        q=np.load(ROOT/s["frozen"])
        v=q["weights"]
        assert np.array_equal(q["t"],a.w.t[a.tr])
        con.w[a.tr]=tensor(v)
    if rp.exists():
        ck=torch.load(rp,map_location="cpu",weights_only=False)
        assert ck["identity"]==ident
        model.load_state_dict(ck["net"]);opt.load_state_dict(ck["optimizer"]);sch.load_state_dict(ck["scheduler"])
        gen.bit_generator.state=ck["rng"];torch.set_rng_state(ck["torch_rng"])
        rows,steps,best,best_state,epbest,best_w,elapsed,plateau=[ck[k] for k in ("history","steps","best","best_state","epbest","best_w","seconds","plateau")]
        con.w=ck["weights"].to(DEVICE);con.mu=ck["dual"].to(DEVICE);con.active=ck["lambda"]
        first=len(rows)
    start=time.perf_counter()
    torch.cuda.reset_peak_memory_stats()
    train_res=torch.zeros_like(con.w)
    gp_start=gradient(a,model,a.tr[:96],s,con)
    for epoch in range(first+1,target_epochs+1):
        model.train()
        ids=gen.permutation(a.tr)
        kk=[];gg=[]
        if s["kind"]=="progressive":
            con.active=s["weight"]*(.1+.9*min(1,(epoch-1)/max(1,target_epochs*.7)))
        if s["kind"]=="balance":
            n1,n2,_=gradient(a,model,ids[:160],s,con)["total"]
            con.active=float(.7*con.active+.3*np.clip(.45*n1/max(n2,1e-9),.003,3.))
        lr=opt.param_groups[0]["lr"]
        for j in range(0,len(ids),BASE["batch"]):
            i=ids[j:j+BASE["batch"]]
            p0,_,raw,_,_=a.forward(model,i)
            res=raw/a.scale.square()
            v=observation(p0,a.w.target[i][:,a.idx],a.w.valid[i][:,a.idx],s.get("risk"),a.a[i])
            r=con.penalty(res,i)
            opt.zero_grad(set_to_none=True)
            (v+r).backward()
            g=torch.nn.utils.clip_grad_norm_(model.parameters(),5,error_if_nonfinite=True)
            opt.step();steps+=1
            train_res[i]=res.detach()
            kk.append(torch.stack([v.detach(),r.detach(),g.detach()]))
        wstat=con.update(train_res,epoch)
        p0,valphys,_,_=predict(a,model,a.sel)
        m=a.w.mask[a.sel][:,a.idx];y=a.w.y[a.sel][:,a.idx]
        mard,rmse=error(p0,y,m)
        vr=np.array(mard)/np.where(np.array(a.hs)<=30,7.,12.)
        score=float(10*vr[(np.array(a.hs)>=30) if len(a.hs)>1 else np.ones(1,bool)].mean())
        sch.step(score)
        mean=torch.stack(kk).mean(0).tolist()
        if score<best-BASE["min_delta"]:
            best=score;epbest=epoch;best_state={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
            best_w=con.w.detach().cpu().clone()
            plateau=0
        else:plateau+=1
        rows.append(dict(epoch=epoch,steps=steps,score=score,lr=lr,obs=mean[0],penalty=mean[1],grad=mean[2],
                         VAL_mard=mard,VAL_RMSE=rmse,VAL_res_RMS=np.sqrt(valphys.mean(0)).tolist(),**wstat))
        if epoch%4==0 or epoch==target_epochs:
            atomic_torch(rp,dict(identity=ident,net=model.state_dict(),optimizer=opt.state_dict(),scheduler=sch.state_dict(),
                seed=seed,rng=gen.bit_generator.state,torch_rng=torch.get_rng_state(),history=rows,steps=steps,best=best,
                best_state=best_state,epbest=epbest,best_w=best_w,plateau=plateau,weights=con.w.detach().cpu(),dual=con.mu.detach().cpu(),
                seconds=elapsed+time.perf_counter()-start,**{"lambda":con.active}))
    model.load_state_dict(best_state)
    val,rv,_,_=predict(a,model,a.sel)
    obs,rt,_,_=predict(a,model,a.tr)
    groups=[(rt[a.groups[a.tr]==i]/a.scale.cpu().numpy()**2).mean(0).tolist() for i in range(3)]
    end=gradient(a,model,a.tr[:96],s,con)
    torch.manual_seed(seed)
    atomic_torch(bp,dict(state=best_state,spec=s,norm=a.norm,best_epoch=epbest,identity=ident,initial_sha256=initial))
    # Only unique TRAIN observations support adaptive weights. VAL points are never weighted.
    saved_npz(path/"local_TRAIN.npz",t=a.w.t[a.tr],group=a.groups[a.tr],weights=best_w.numpy()[a.tr],
              final_weights=con.w.detach().cpu().numpy()[a.tr],RMS_mmol_L=np.sqrt(rt),durations=np.array(a.sc)*5,quality=a.quality.detach().cpu().numpy()[a.tr])
    saved_npz(path/"validation.npz",t=a.w.t[a.sel],prediction=val,horizons=a.hs,rms=np.sqrt(rv))
    csv(path/"history.csv",rows)
    status=dict(**s,identity=ident,pid=a.w.pid,seed=seed,started=started,epochs=len(rows),best_epoch=epbest,
                steps=steps,train_origins=len(a.tr),SELECT_origins=len(a.sel),initial_sha256=initial,support_sha256=key(a.w.t[a.tr].tolist()),
                checkpoint_sha256=digest(bp),path=path.relative_to(ROOT).as_posix(),val_score=best,VAL=rows[epbest-1]["VAL_mard"],
                VAL_RMSE=rows[epbest-1]["VAL_RMSE"],VAL_res_RMS=rows[epbest-1]["VAL_res_RMS"],TRAIN_group_MSE=groups,
                active=bool(len(rows)>6 and epbest>=len(rows)-3 and rows[-7]["score"]-rows[-1]["score"]>.10),
                seconds=elapsed+time.perf_counter()-start,gpu_peak_bytes=torch.cuda.max_memory_allocated(),resumed_from=first,
                params=sum(v.numel() for v in model.parameters()),best_weight_min=float(best_w[a.tr].min()),
                best_weight_max=float(best_w[a.tr].max()),gradient={"start":gp_start,"end":end},
                status="COMPLETED",stop="matched_budget",norm=a.norm,device=str(DEVICE))
    meta(dt,status)
    return status

def reload(a,r):
    path=ROOT/r["path"]/"best.pt"
    q=torch.load(path,map_location="cpu",weights_only=True)
    assert q["identity"]==r["identity"]
    a.norm=q["norm"];a.x,a.c=a.w.transform(a.norm)
    net=a.model(q["spec"]);net.load_state_dict(q["state"])
    return net
