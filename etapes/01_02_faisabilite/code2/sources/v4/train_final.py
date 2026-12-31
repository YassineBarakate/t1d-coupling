"""Final from-scratch trainer with last-state continuation and synchronized budgets."""
import shutil
from datetime import datetime,timezone
from finalbase import *

def stamp():return datetime.now(timezone.utc).isoformat()
def fingerprint(pid,seed,h,arm):
    packet=read(PROTOCOL)
    return key(pid,seed,h,arm,packet["plan_sha256"],packet["training_code"],packet["raw_sha"])
def state_hash(state):
    out=hashlib.sha256()
    for k,v in sorted(state.items()):
        a=v.detach().cpu().contiguous()
        out.update(k.encode());out.update(str((tuple(a.shape),str(a.dtype))).encode());out.update(a.numpy().tobytes())
    return out.hexdigest()

def freeze():
    dirs()
    audit=read(R/"source_audit.json");source=ROOT/"kit/V4_FINAL_TRAINING_PLAN.json"
    if PROTOCOL.exists():
        v=read(PROTOCOL)
        assert v["plan_sha256"]==digest(PLAN) and v["training_code"]==code_shas("finalbase","train_final","dispatch_final")
        return
    old=read(source)
    meta(PLAN,dict(kind="final V4 resolved plan",state="NOT_STARTED",protocol=POLICY,
        source_sha256=digest(source),mandate_sha256=audit["mandate_sha"],original_status=old["status"],raw_sha=RAW_SHA,
        registry_sha=REGISTRY_SHA,training=dict(batch=768,LR=.001,decay=1e-4,clipping=5.,relative_huber_epsilon=2.2,
                    relative_huber_delta=.15,min_delta=.018,scheduler=dict(patience=4,factor=.5,min_lr=1e-5),plateau_diagnostic_patience=8),
        arms={"ZERO":dict(lambda_phys=0.,model="G3.SplineNet width16"),"FIXED":dict(lambda_phys=.003,model="G3.SplineNet width16"),
              "DIRECT_MATCH":dict(lambda_phys=0.,model="G3.DirectCase Crossformer24")},
        pilot=PILOT,patients=PIDS,seeds=SEEDS,horizons=H,
        runs=[dict(**a,identity=f"{a['pid']}/{a['h']}/{a['seed']}/{a['method']}") for a in old["runs"]]))
    meta(PROTOCOL,dict(utc=stamp(),raw_sha=RAW_SHA,registry_sha=REGISTRY_SHA,plan_sha256=digest(PLAN),
             training_code=code_shas("finalbase","train_final","dispatch_final"),historical_code=audit["reference_code"],
             training_labels=["TRAIN","SELECT"],calibration_labels="sealed until selection lock",test_labels="sealed until calibration lock",
             source_manifest=audit["data"],numerics="historical G3 float32 training, deterministic algorithms, no mixed precision"))

def train_to(case,arm,seed,h,cap):
    pid=case.w.pid
    run=run_path(pid,seed,h,arm);run.mkdir(exist_ok=True,parents=True)
    resume=run/"resume.pt";bestpath=run/"best.pt";done=run/"rung.json"
    token=fingerprint(pid,seed,h,arm)
    if done.exists():
        old=read(done)
        if old["epoch"]==cap and digest(resume)==old["resume_sha"] and digest(bestpath)==old["best_sha"]:
            assert old["identity"]==token
            return old
    assert not case.w.mask[case.cal].any() and not case.w.mask[case.w.ind["test"]].any()
    sup=key(case.w.t[case.tr].tolist())
    torch.manual_seed(seed)
    gen=np.random.default_rng(seed)
    m=g3_model(case,arm)
    init=state_hash(m.state_dict())
    opt=torch.optim.AdamW(m.parameters(),lr=.001,weight_decay=1e-4)
    decay=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,patience=4,factor=.5,min_lr=1e-5)
    t0=time.perf_counter()
    initial_utc=stamp()
    trace=[];steps=0;record=float("inf");best_epoch=0;last_fingerprint="";best_state=None;best_pred=None
    total_seconds=0.;peak=0;ever_resumed=False
    if resume.exists():
        a=torch.load(resume,map_location="cpu",weights_only=True)
        assert a["identity"]==token and a["support"]==sup and a["init"]==init
        m.load_state_dict(a["model"]);opt.load_state_dict(a["optimizer"]);decay.load_state_dict(a["scheduler"])
        gen.bit_generator.state=a["np_rng"]
        torch.set_rng_state(a["cpu_rng"]);torch.cuda.set_rng_state(a["cuda_rng"],device=DEVICE)
        trace,steps,record,best_epoch,last_fingerprint,best_state,best_pred,total_seconds,peak,initial_utc=[
            a[k] for k in ("history","steps","best_score","best_epoch","order_sha","best_state","best_pred","active_seconds","peak_gpu","start_utc")]
        ever_resumed=True
    first=len(trace)
    assert first<=cap
    torch.cuda.reset_peak_memory_stats()
    train_mask=case.w.valid[:,case.idx];train_target=case.w.target[:,case.idx]
    scale=case.scale.square()
    rflag=.003 if arm=="FIXED" else 0.
    eta=np.where(np.array(case.hs)<=30,7.,12.)
    sids=np.array(case.hs)>=30 if h==0 else np.ones(1,bool)
    sel_y=case.w.y[case.sel][:,case.idx]
    sel_m=case.w.mask[case.sel][:,case.idx]
    g_start=gradient(case,m,case.tr[:96],{},None) if not first else (a.get("initial_gradient") if resume.exists() else None)
    for epoch in range(first+1,cap+1):
        m.train()
        order=gen.permutation(case.tr)
        last_fingerprint=hashlib.sha256(last_fingerprint.encode()+order.astype("<i8",copy=False).tobytes()).hexdigest()
        station=[]
        lr0=opt.param_groups[0]["lr"]
        for top in range(0,len(order),768):
            ids=order[top:top+768]
            pred,_,raw,_,_=case.forward(m,ids)
            lobs=observation(pred,train_target[ids],train_mask[ids],None,None)
            lphys=(raw/scale).mean()
            opt.zero_grad(set_to_none=True)
            loss=lobs+rflag*lphys
            loss.backward()
            g=torch.nn.utils.clip_grad_norm_(m.parameters(),5,error_if_nonfinite=True)
            opt.step();steps+=1
            station.append(torch.stack((lobs.detach(),lphys.detach(),g.detach(),(g>5.).float())))
        v,z,_,_=predict(case,m,case.sel)
        mards,rms=error(v,sel_y,sel_m)
        score=float(10.0*(np.array(mards)[sids]/eta[sids]).mean())
        assert np.isfinite(score) and np.isfinite(v).all() and float(v.min())>0.
        decay.step(score)
        lr1=opt.param_groups[0]["lr"]
        if score<record-.018:
            record=score;best_epoch=epoch;best_state={k:v.detach().cpu().clone() for k,v in m.state_dict().items()}
            best_pred=torch.from_numpy(v.copy())
        values=torch.stack(station).mean(0).tolist()
        trace.append(dict(epoch=epoch,steps=steps,score=score,lr_before=lr0,lr_after=lr1,min_raw=min(score,trace[-1]["min_raw"] if trace else score),
                          TRAIN_obs=values[0],TRAIN_normalized_RMS_squared=values[1] if arm!="DIRECT_MATCH" else None,
                          grad_norm=values[2],clip_fraction=values[3],SELECT_MARD=mards,SELECT_RMSE=rms,
                          SELECT_RMS_physical=np.sqrt(z.mean(0)).tolist() if arm!="DIRECT_MATCH" else None,
                          order_sha=last_fingerprint,finite=True))
        if epoch%12==0 or epoch==cap:
            pg=max(peak,torch.cuda.max_memory_allocated())
            atomic_torch(resume,dict(identity=token,support=sup,init=init,model=m.state_dict(),optimizer=opt.state_dict(),
              scheduler=decay.state_dict(),np_rng=gen.bit_generator.state,cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state(device=DEVICE),
              history=trace,steps=steps,best_score=record,best_epoch=best_epoch,order_sha=last_fingerprint,best_state=best_state,
              best_pred=best_pred,active_seconds=total_seconds+time.perf_counter()-t0,peak_gpu=pg,start_utc=initial_utc,
              initial_gradient=g_start))
    assert len(trace)==cap and steps==len(range(0,len(case.tr),768))*cap
    m.load_state_dict(best_state)
    g_final=gradient(case,m,case.tr[:96],{},None) if cap in PLATEAUS else None
    atomic_torch(bestpath,dict(identity=token,state=best_state,norm=case.norm,best_epoch=best_epoch,
        initial_state_sha=init,h=h,arm=arm,seed=seed))
    saved_npz(run/"SELECT.npz",t=case.w.t[case.sel],prediction=best_pred.numpy(),horizons=np.asarray(case.hs))
    rows(run/"history.csv",trace)
    marks=aflag(trace,best_epoch) if cap>=36 else {}
    top=trace[best_epoch-1]
    info=dict(pid=pid,seed=seed,h=h,arm=arm,status="RUNG_COMPLETE",identity=token,
        started_utc=initial_utc,ended_utc=stamp(),epoch=cap,steps=steps,steps_best=top["steps"],best_epoch=best_epoch,
        raw_best_epoch=int(np.argmin([z["score"] for z in trace])+1),raw_best=float(trace[-1]["min_raw"]),
        best_score=record,last_score=trace[-1]["score"],LR_after=trace[-1]["lr_after"],last_lr_drop_epoch=max([z["epoch"] for z in trace if z["lr_after"]<z["lr_before"]],default=0),
        flags=marks,observed_plateau_diagnostic=cap-best_epoch>=8,SELECT_MARD=top["SELECT_MARD"],SELECT_RMSE=top["SELECT_RMSE"],
        SELECT_RMS_physical=top["SELECT_RMS_physical"],gradients=dict(initial=g_start,best=g_final),
        init=init,weights=state_hash(best_state),support=sup,order_sha=last_fingerprint,normalization_sha=key(case.norm),
        params=sum(v.numel() for v in m.parameters()),best_sha=digest(bestpath),resume_sha=digest(resume),
        select_sha=digest(run/"SELECT.npz"),history_sha=digest(run/"history.csv"),
        peak_gpu_bytes=max(peak,torch.cuda.max_memory_allocated()),active_seconds=total_seconds+time.perf_counter()-t0,
        restored_epochs=first,reused_same_run_resume=ever_resumed,
        from_scratch=True,walldir=run.relative_to(ROOT).as_posix())
    meta(done,info)
    return info

def triplet(case,direct,pid,seed,h,pilot=False):
    p=trip_path(pid,seed,h)
    if p.exists():
        a=read(p)
        assert a["complete"] and a["pid"]==pid
        return a
    prog=p.with_name("rungs.json")
    prior=read(prog) if prog.exists() else []
    cases={"ZERO":case,"FIXED":case,"DIRECT_MATCH":direct}
    outstanding=() if prior and prior[-1]["reason"]!="EXTENDED" else PLATEAUS[len(prior):]
    for cap in outstanding:
        clock=time.perf_counter()
        batch=[]
        for arm,a in cases.items():
            if pilot and cap==36 and not (run_path(pid,seed,h,arm)/"resume.pt").exists():
                part=train_to(a,arm,seed,h,12)
                r=train_to(a,arm,seed,h,cap)
                assert r["restored_epochs"]==12 and r["steps"]==part["steps"]*3
            else:r=train_to(a,arm,seed,h,cap)
            batch.append(r)
        assert len({q["steps"] for q in batch})==len({q["support"] for q in batch})==len({q["order_sha"] for q in batch})==1
        assert len({q["normalization_sha"] for q in batch})==1
        assert batch[0]["init"]==batch[1]["init"] and batch[0]["params"]==batch[1]["params"]
        more=any(any(q["flags"].values()) for q in batch)
        reason="EXTENDED" if cap<200 and more else ("MAX_BUDGET" if cap==200 else "PLATEAU_AT_MATCHED_BUDGET")
        prior.append(dict(epoch=cap,reason=reason,sec=time.perf_counter()-clock,members=batch))
        meta(prog,prior)
        log("rung",pid=pid,seed=seed,h=h,epoch=cap,decision=reason,score=[round(q["best_score"],4) for q in batch])
        if reason!="EXTENDED":break
    last=prior[-1];caps=last["epoch"]
    assert last["reason"]!="EXTENDED"
    final=[]
    for a in last["members"]:
        ends="MAX_BUDGET_ACTIVE" if any(a["flags"].values()) else "MAX_BUDGET_PLATEAU"
        fin=dict(**{**a,"status":"COMPLETED","stop":ends if caps==200 else "PLATEAU_AT_MATCHED_BUDGET"})
        meta(ROOT/a["walldir"]/"done.json",fin)
        final.append(fin)
    receipt=dict(complete=True,pid=pid,seed=seed,h=h,epochs=caps,members=final,rungs=len(prior))
    meta(p,receipt)
    return receipt
