
"""Checkpointed G2 training. The TRAIN/VAL trainer has no TEST labels."""
import copy,os
from torch import nn
from g2 import *
from data_g2 import Windows,parameters,STEPS
from models_g2 import Forecast,Flow,supervised

def config(name,phase,family="TCN",length=120,mode="D",horizons=H,**kw):
    d=dict(name=name,phase=phase,family=family,length=length,mode=mode,horizons=list(horizons),width=24,
           rate=.001,batch=512,epochs=PLAN["budgets"]["screen"],patience=PLAN["budgets"]["patience"],
           scheduler="constant",loss="huber",scope="all",cal="C2",mode_data="common",cohort="A",
           reg=.02,min_delta=.02,confirm=False)
    d.update(kw)
    return d

def atomic_torch(path,payload):
    tmp=path.with_suffix(".tmp")
    torch.save(payload,tmp)
    tmp.replace(path)

class Learner:
    def __init__(self,d,spec,norm,experts=None):
        self.d=d
        self.s=spec
        self.norm=norm
        self.x,self.c=d.transform(norm)
        self.hs=np.array(spec["horizons"])
        self.pos=np.searchsorted(STEPS,self.hs)
        self.scales=torch.as_tensor(np.array(norm["endpoint_scale"])[self.pos],device=DEVICE,dtype=torch.float32)
        self.net=Forecast(spec,self.x.shape[1],self.c.shape[1]).to(DEVICE)
        self.flow=None
        if spec["mode"]=="P":
            if spec["cal"] not in d.ps:
                d.ps[spec["cal"]]=Flow(d,spec["cal"])
            self.flow=d.ps[spec["cal"]]
        self.base=torch.as_tensor(d.baseline,device=DEVICE,dtype=torch.float32)
        self.experts=torch.as_tensor(experts[:,:,self.pos].transpose(0,2,1),device=DEVICE) if experts is not None else None

    def forward(self,ids):
        return self.net(self.x[ids],self.c[ids],self.d.ic[ids],self.base[ids],ids,self.scales,self.flow,
                        self.experts[ids] if self.experts is not None else None)

    def components(self,ids,weights):
        pred,details=self.forward(ids)
        target=self.d.target[ids][:,self.pos]
        mask=self.d.valid[ids][:,self.pos]
        primary=supervised(self.net,(pred,target,mask),self.scales,self.s["loss"],weights)
        rg=details.get("penalty",primary.new_zeros(()))*self.s["reg"]+details.get("gain_penalty",primary.new_zeros(()))*.1
        return primary,rg,details

    @torch.no_grad()
    def inference(self,ids,extras=False):
        self.net.eval()
        preds=[];statistics={}
        for ids in np.array_split(ids,max(1,int(np.ceil(len(ids)/1024)))):
            p,d=self.forward(ids)
            preds.append(p.cpu().numpy())
            if extras:
                for k in ("gp","gsc","dx","d1","d2","delta","gate","raw","state"):
                    if k in d:statistics.setdefault(k,[]).append(d[k].cpu().numpy())
                if "plasma_defect" in d:statistics.setdefault("plasma_defect",[]).append(d["plasma_defect"].abs().amax(1).cpu().numpy())
        return np.concatenate(preds),{k:np.concatenate(a) for k,a in statistics.items()}

def gradient_probe(aux,ids):
    was_training=aux.net.training
    aux.net.train()
    aux.net.zero_grad(set_to_none=True)
    loss,pen,detail=aux.components(ids,torch.ones(len(aux.hs),device=DEVICE))
    params=[p for p in aux.net.parameters() if p.requires_grad]
    grads=torch.autograd.grad(loss,params,allow_unused=True,retain_graph=True)
    if pen.requires_grad:
        pgrad=torch.autograd.grad(pen,params,allow_unused=True,retain_graph=True)
    else:pgrad=[None]*len(params)
    def norm(g):return sum(x.square().sum().item() for x in g if x is not None)**.5
    a,b=norm(grads),norm(pgrad)
    dot=sum((x*y).sum().item() for x,y in zip(grads,pgrad) if x is not None and y is not None)
    scale=aux.scales.detach().cpu().tolist()
    finite_delta=None
    if aux.s["mode"]=="D" and len(params)>1:
        p=params[-1]
        with torch.no_grad():
            orig=float(p[0]);step=.001
            p[0]=orig+step;l1=float(aux.components(ids,torch.ones(len(aux.hs),device=DEVICE))[0])
            p[0]=orig-step;l0=float(aux.components(ids,torch.ones(len(aux.hs),device=DEVICE))[0])
            p[0]=orig
        finite_delta=abs((l1-l0)/(2*step)-float(grads[-1][0]))
    partial={}
    if "gp" in detail:
        state=[detail["gp"],detail["gsc"],detail["dx"],detail["d1"],detail["d2"],detail["theta"]]
        allowed=[(i,x) for i,x in enumerate(state) if x.requires_grad]
        derived=torch.autograd.grad(loss,[x for _,x in allowed],allow_unused=True)
        partial={str(i):x.norm().item() if x is not None else None for (i,_),x in zip(allowed,derived)}
    aux.net.train(was_training)
    return dict(pred_grad=a,penalty_grad=b,term_cosine=dot/(a*b) if a*b>0 else None,
                finite_diff_delta=finite_delta,state_or_gain_grad=partial,scales=scale)

def train(d,spec,seed,experts=None,expert_refs=None,init=None):
    tr=d.ind["train"];va=d.ind["val"]
    if spec["scope"]=="prefix":
        cut=d.t[tr[int(.70*len(tr))]]
        pool=tr[d.t[tr]+120<cut]
        internal=d.t[pool[int(.88*len(pool))]]
        tr=pool[d.t[pool]+120<internal]
        va=pool[d.t[pool]>=internal]
    elif spec["scope"]=="stack":
        cut=d.t[tr[int(.70*len(tr))]]
        tr=tr[d.t[tr]>=cut]
    else:cut=None
    assert len(tr)>64 and len(va)>10 and not d.mask[d.ind["test"]].any()
    assert d.t[tr].max()+120<=d.t[va].min()
    normal=d.normalize(tr)
    ver=dependencies(["g2","data_g2","models_g2","train_g2"])
    version=key(spec,seed,d.pid,f.EXPECTED_SHA,REG_SHA,ver,expert_refs,
                digest(init) if init is not None else None)
    root=R/"runs"/spec["phase"]/d.pid/spec["name"]/str(seed)
    root.mkdir(exist_ok=True,parents=True)
    done=root/"done.json"
    if done.exists():
        result=read(done)
        assert result["identity"]==version and digest(root/"best.pt")==result["checkpoint_sha256"]
        return result
    torch.manual_seed(seed)
    rng=np.random.default_rng(seed)
    workflow=Learner(d,spec,normal,experts)
    net=workflow.net
    if init is not None:
        ck=torch.load(init,map_location="cpu",weights_only=True)
        net.encoder.load_state_dict(ck["encoder"])
    opt=torch.optim.AdamW(net.parameters(),lr=spec["rate"],weight_decay=1e-4)
    schedule=spec["scheduler"]
    if schedule=="plateau":
        sch=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,mode="min",patience=4,factor=.5,min_lr=1e-5)
    elif schedule=="cosine":
        sch=torch.optim.lr_scheduler.CosineAnnealingLR(opt,max(spec["epochs"],1),eta_min=1e-5)
    else:sch=None
    best=1e9;best_state=None;best_epoch=0;epochs=spec["epochs"];first=0;bad=0;hist=[];steps=0;resumed=0
    clock=time.perf_counter()
    old_seconds=0.
    resume=root/"resume.pt"
    if resume.exists():
        last=torch.load(resume,map_location=DEVICE,weights_only=False)
        assert last["identity"]==version
        net.load_state_dict(last["net"]);opt.load_state_dict(last["optimizer"])
        if sch is not None:sch.load_state_dict(last["scheduler"])
        rng.bit_generator.state=last["rng"]
        hist=last["history"];first=len(hist);resumed=first
        best,best_epoch,best_state,bad,steps,old_seconds,epochs=[last[k] for k in ("best","best_epoch","best_state","bad","steps","seconds","epochs")]
    start_probe=None
    if first==0:
        start_probe=gradient_probe(workflow,tr[:min(64,len(tr))])
    if DEVICE.type=="cuda":torch.cuda.reset_peak_memory_stats()
    counts=0
    reason="budget"
    update_target=spec.get("max_updates")
    epoch=first
    while epoch<epochs:
        epoch+=1
        net.train()
        perm=rng.permutation(tr)
        raw_w=np.ones(len(workflow.hs),np.float32)
        if spec.get("curriculum") and epoch<=max(3,epochs//3):
            raw_w[workflow.hs>=60]=.25
        weights=torch.as_tensor(raw_w,device=DEVICE)
        lr=opt.param_groups[0]["lr"]
        grad_stats=[];fit_stats=[]
        for i in range(0,len(perm),spec["batch"]):
            if update_target and steps>=update_target:break
            split=perm[i:i+spec["batch"]]
            primary,pen,_=workflow.components(split,weights)
            opt.zero_grad(set_to_none=True)
            (primary+pen).backward()
            g=nn.utils.clip_grad_norm_(net.parameters(),5,error_if_nonfinite=True)
            opt.step()
            steps+=1;counts+=len(split)
            grad_stats.append(g.detach());fit_stats.append(torch.stack([primary.detach(),pen.detach()]))
        if not grad_stats:break
        forecast,_=workflow.inference(va)
        real=d.y[va][:,workflow.pos]
        ok=d.mask[va][:,workflow.pos]
        e=np.where(ok,abs(forecast-real)/np.maximum(.1,real),0)
        values=100*(e.sum(0)/ok.sum(0))
        rms=np.sqrt(np.where(ok,(forecast-real)**2,0).sum(0)/ok.sum(0))
        scores=values/np.where(workflow.hs<=30,7.,12.)
        score=float(10*scores.mean())
        assert np.isfinite(score)
        if score<best-spec["min_delta"]:
            best=score;best_epoch=epoch;bad=0
            best_state={k:v.detach().cpu().clone() for k,v in net.state_dict().items()}
        else:bad+=1
        if schedule=="plateau":sch.step(score)
        if schedule=="cosine":sch.step()
        means=torch.stack(fit_stats).mean(0).tolist()
        hist.append(dict(epoch=epoch,steps=steps,score=score,lr=lr,train_loss=means[0],regularizer=means[1],
                         grad_norm=torch.stack(grad_stats).mean().item(),clipped_fraction=(torch.stack(grad_stats)>5).float().mean().item(),
                         **{f"MARD_{h}":float(a) for h,a in zip(workflow.hs,values)},
                         **{f"RMSE_{h}":float(a) for h,a in zip(workflow.hs,rms)}))
        if spec["confirm"] and epoch==epochs==PLAN["budgets"]["confirm"] and best_epoch>=epoch-3 and hist[-7]["score"]-score>.10:
            epochs=PLAN["budgets"]["cap"]
        final=bad>=spec["patience"] or (update_target and steps>=update_target) or epoch==epochs
        if epoch%4==0 or final:
            atomic_torch(resume,dict(identity=version,net=net.state_dict(),optimizer=opt.state_dict(),rng=rng.bit_generator.state,
               scheduler=sch.state_dict() if sch is not None else None,history=hist,best=best,best_state=best_state,best_epoch=best_epoch,
               bad=bad,steps=steps,seconds=old_seconds+time.perf_counter()-clock,epochs=epochs))
        if final:
            if bad>=spec["patience"]:reason="early_stop"
            if update_target and steps>=update_target:reason="updates_budget"
            break
    if first and not hist:raise RuntimeError("missing existing history")
    assert best_state is not None
    net.load_state_dict(best_state)
    final_probe=gradient_probe(workflow,tr[:min(64,len(tr))])
    valpred,extra=workflow.inference(va,True)
    # Fit receipts use TRAIN and VAL only.
    saved_npz(root/"validation.npz",origins=d.t[va],prediction=valpred,horizons=workflow.hs)
    if spec["scope"]=="prefix":
        indexes=np.flatnonzero(d.split!="test")
        raw,_=workflow.inference(indexes)
        saved_npz(root/"experts_train_val.npz",rows=indexes,pred=raw)
    atomic_torch(root/"best.pt",dict(spec=spec,normalization=normal,state=best_state,identity=version,best_epoch=best_epoch))
    pd.DataFrame(hist).to_csv(root/"history.csv",index=False)
    stats={k:np.quantile(v,[.05,.5,.95],axis=0).tolist() for k,v in extra.items()}
    probe=final_probe
    meta(root/"gradients.json",dict(start=start_probe,end=probe))
    actual=next(row for row in hist if row["epoch"]==best_epoch)
    record=dict(**{**spec,"configured_epochs":spec["epochs"],"epochs":len(hist)},run_id=root.relative_to(ROOT).as_posix(),identity=version,seed=seed,pid=d.pid,
      steps=steps,train_origin_count=len(tr),validation_origin_count=len(va),train_tmax=int(d.t[tr].max()),val_tmin=int(d.t[va].min()),
      parameter_count=sum(p.numel() for p in net.parameters()),seconds=old_seconds+time.perf_counter()-clock,
      device=str(DEVICE),gpu_peak_bytes=torch.cuda.max_memory_allocated() if DEVICE.type=="cuda" else 0,best_score=best,
      best_epoch=best_epoch,stop_reason=reason,resumed_from=resumed,status="COMPLETED",normalization=normal,gradient=probe,
      VAL={k:v for k,v in actual.items() if k.startswith(("MARD_","RMSE_"))},
      initial_weights=None if init is None else init.relative_to(ROOT).as_posix(),expert_refs=expert_refs,
      checkpoint_sha256=digest(root/"best.pt"),diagnostics_quantiles=stats)
    meta(done,record)
    return record

def reload(d,path,expert=None):
    state=torch.load(path/"best.pt",map_location="cpu",weights_only=True)
    model=Learner(d,state["spec"],state["normalization"],expert)
    model.net.load_state_dict(state["state"])
    return model
