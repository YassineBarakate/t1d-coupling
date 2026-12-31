"""Resume matched fits with immutable G1 support, order and epoch budgets."""
import hashlib
import json
import shutil
import time
from zipfile import is_zipfile

from models_g2v5 import *
from protocol_g2 import LOCK, DESIGN
from learned_observers_v5 import atomic, seed_all
from predictors_v5 import digest_weights


def identity(spec):
    return hashlib.sha256(json.dumps({k:v for k,v in spec.items() if k!='name'},sort_keys=True).encode()).hexdigest()[:14]


def path(pid,seed,h,spec):
    return C/'fits'/pid/f'H{h}'/str(seed)/identity(spec)


def ref_index():
    return {(v['pid'],int(v['seed']),int(v['fit_h'])):v for v in load(ROOT/'references/G1/reference_runs.json')}


def support_key(d):
    return hashlib.sha256(d.t[d.train].tobytes()+d.t[d.select].tobytes()+d.mask.tobytes()).hexdigest()


def _table_scores(p,t,h,pred,raw,scale,fit_dir,spec,seed,fit_h,stage):
    rows=[];reg=[]
    for split in ('train','select'):
        take=p['split']==split
        for j,k in enumerate(h):
            i=k//5-1
            ok=p['mask'][:,i]&take
            target=p['y'][ok,i].astype(float)
            yh=pred[ok,j].astype(float)
            e=yh-target
            re=100*abs(e)/target
            masks=regime_masks(target,p['anchor'][ok])
            metrics=dict(n=len(target),MARD_pct=float(re.mean()),RMSE=float(np.sqrt(np.mean(e**2))),MAE=float(abs(e).mean()),
                         med_relative_pct=float(np.median(re)),p90_relative_pct=float(np.quantile(re,.9)),bias=float(e.mean()))
            normalized=float(np.sqrt((raw[take]/scale**2).mean())) if raw is not None else None
            RMS=float(np.sqrt(raw[take].mean())) if raw is not None else None
            key=dict(arm=spec['name'],stage=stage,fit_h=fit_h,horizon=int(k),seed=seed,split=split,fit_dir=fit_dir)
            rows.append({**key,**metrics,'normalized_RMS':normalized,'raw_RMS':RMS})
            for label,m in masks.items():
                d0=e[m]; y0=target[m]; rr=100*abs(d0)/y0
                reg.append(dict(**key,regime=label,n=int(m.sum()),MARD_pct=float(rr.mean()) if len(rr) else None,
                                MAE=float(abs(d0).mean()) if len(d0) else None,RMSE=float(np.sqrt(np.mean(d0**2))) if len(d0) else None,
                                bias=float(d0.mean()) if len(d0) else None))
    return rows,reg


def _completed(case,m,pid,seed,h,stage,rd,state,base,best_epoch,spec,training):
    d=case.d
    y,g0,r=infer(case,m,np.arange(len(d.t)))
    assert np.isfinite(y).all() and y.min()>0 and np.isfinite(g0).all() and g0.min()>0
    initial=case.prior[:,0].cpu().numpy()
    delta=float(np.max(abs(g0[:,0]-initial)))
    assert delta==0.
    dst=R/'predictions'/pid/f'H{h}'/str(seed)/f'{identity(spec)}.npz'
    npz(dst,t=d.t,h=case.hs,prediction=y,plasma_knots_SELECT=g0[d.select],raw_squared=r,
        plasma_initial=initial,sensor_initial=case.p.anchor.cpu().numpy())
    relative=rd.relative_to(ROOT).as_posix()
    metrics,regime=_table_scores(d.support,d.t,case.hs,y,r,case.scale.cpu().numpy(),relative,spec,seed,h,stage)
    proof=dict(arm=spec['name'],stage=stage,pid=pid,seed=seed,fit_h=h,cap=training['cap'],steps=training['steps'],
               reference_steps=int(base['steps']),reference_identity=base['identity'],sample_order_sha=base['order_sha'],support_sha=base['support_sha'],
               init_sha=training['init'],weights_sha=digest_weights(state),best_epoch=best_epoch,reset_initial_error=delta,
               active_seconds=training['seconds'],fit_dir=relative,prediction=dst.relative_to(ROOT).as_posix(),pred_sha=sha(dst),
               actual_parameters=sum(p.numel() for p in m.parameters()),physics_weight=spec['physics_weight'],normalization=d.norm,
               best_sha=sha(rd/'best.pt'),resume_sha=sha(rd/'resume.pt'),history_sha=sha(rd/'history.csv'),
               gradient_sha=sha(rd/'gradients.csv'),budget_status=training['budget_status'])
    save(rd/'done.json',dict(proof=proof,metrics=[dict(pid=pid,**q) for q in metrics],regimes=[dict(pid=pid,**q) for q in regime]))
    return proof


def learn(case,stage,h,seed,base,override_cap=None):
    from fit_g3 import error,observation
    d=case.d; spec=case.p.spec; pid=d.pid; rd=path(pid,seed,h,spec)
    done=rd/'done.json'
    if done.exists():
        r=load(done)['proof']
        assert r['reference_identity']==base['identity']
        return r
    rd.mkdir(parents=True,exist_ok=True)
    cap=override_cap or int(base['cap'])
    assert support_key(d)==base['support_sha']
    orders=tuple(pd.read_csv(ROOT/base['history']).order_sha)
    assert len(orders)==int(base['cap'])
    seed_all(seed)
    m=case.model()
    opt=torch.optim.AdamW(m.parameters(),lr=.001,weight_decay=1e-4)
    scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,mode='min',patience=4,factor=.5,min_lr=1e-5)
    initial=digest_weights(m.state_dict())
    hist=[];gradients=[];steps=0;epoch0=0;spent=0.;best_score=float('inf');best_epoch=0
    gen=np.random.default_rng(seed)
    clock=time.perf_counter()
    token=hashlib.sha256(f'{identity(spec)}/{pid}/{h}/{seed}/{base["identity"]}/{sha(LOCK)}'.encode()).hexdigest()
    rp=rd/'resume.pt'
    previous=rd/'resume_previous.pt'
    if rp.exists() and not is_zipfile(rp):
        tag=sha(rp)[:12]
        rp.replace(rd/f'quarantined_{tag}.pt.invalid')
        if previous.is_file() and is_zipfile(previous):
            shutil.copyfile(previous,rp)
        save(rd/'RECOVERY.json',dict(corrupt_sha12=tag,restored_previous=rp.exists(),checkpoint_scope='same identity'))
    if rp.exists():
        ck=torch.load(rp,map_location='cpu',weights_only=True)
        assert ck['token']==token and ck['initial']==initial and ck['normalization']==d.norm and ck['cap']==cap
        m.load_state_dict(ck['model']); opt.load_state_dict(ck['optimizer']); scheduler.load_state_dict(ck['scheduler'])
        hist=ck['history']; gradients=ck['gradients']; steps=ck['steps']; epoch0=len(hist)
        best=ck['best'];best_epoch=ck['best_epoch'];best_score=ck['best_score'];spent=ck['seconds']
        gen.bit_generator.state=ck['np_rng'];torch.set_rng_state(ck['cpu_rng']);torch.cuda.set_rng_state(ck['cuda_rng'])
    assert epoch0<=cap
    params=list(m.parameters())
    qscale=case.scale.square()
    target=d.y[d.select][:,case.idx];mask=d.mask[d.select][:,case.idx]
    go=np.array(case.hs)>=30 if not h else np.ones(1,bool)
    eta=np.where(np.asarray(case.hs)<=30,7.,12.) if not h else np.full(1,10.)
    use_config=spec['optimizer']=='CONFIG'
    for ep in range(epoch0+1,cap+1):
        m.train()
        ids=d.train[gen.permutation(len(d.train))]
        order=hashlib.sha256(ids.tobytes()).hexdigest()
        assert order==orders[ep-1], (pid,seed,ep,'TRAIN order differs from G1')
        batches=[]; diagnostics=[]; lr0=opt.param_groups[0]['lr']
        for j in range(0,len(ids),768):
            i=ids[j:j+768]
            y,_,raw=case.forward(m,i)
            obs=observation(y,d.target[i][:,case.idx],d.valid[i][:,case.idx])
            ph=(raw/qscale).mean()
            physical=spec['physics_weight']*ph
            if spec['linear_l2']:
                obs=obs+spec['linear_l2']*m.decode.weight.square().mean()
            opt.zero_grad(set_to_none=True)
            track=use_config or (j==0 and (ep==1 or ep==cap or ep%12==0))
            if track:
                a=grad_vec(obs,params,True); b=grad_vec(physical,params,not use_config)
                direction=config_update(a,b) if use_config else a+b
                before=detach(params)
            if use_config:
                for param,vector in zip(params,direction.split([p.numel() for p in params])):
                    param.grad=vector.reshape_as(param).clone()
            else:
                (obs+physical).backward()
            grad=torch.nn.utils.clip_grad_norm_(params,5.,error_if_nonfinite=True)
            opt.step()
            steps+=1
            if track:
                values=gradient_report(a,b,direction,before-detach(params))
                diagnostics.append(values)
            batches.append(torch.stack([obs.detach(),ph.detach(),grad.detach()]))
        yh,_,_=infer(case,m,d.select)
        mm,rr=error(yh,target,mask)
        score=float(10*(np.asarray(mm)[go]/eta[go]).mean())
        assert np.isfinite(score)
        scheduler.step(score)
        if score<best_score-.018:
            best_score=score;best_epoch=ep
            best={k:v.detach().cpu().clone() for k,v in m.state_dict().items()}
        data=torch.stack(batches).mean(0).tolist()
        hist.append(dict(epoch=ep,steps=steps,score=score,validation_mard=mm,validation_rmse=rr,obs=data[0],physics=data[1],
                         gradient_norm=data[2],lr_before=lr0,lr_after=opt.param_groups[0]['lr'],order_sha=order))
        if diagnostics:
            a0=torch.stack(diagnostics).cpu().numpy()
            assert np.isfinite(a0).all()
            if use_config:
                assert a0[:,2].min()>-2e-4, float(a0[:,2].min())
            gradients.append(dict(epoch=ep,samples=len(a0),loss_cosine=float(a0[:,0].mean()),raw_conflict_rate=float((a0[:,0]<0).mean()),
                sum_negative_projection_rate=float((a0[:,1]<-1e-7).mean()),chosen_negative_projection_rate=float((a0[:,2]<-1e-7).mean()),
                actual_update_negative_projection_rate=float((a0[:,3]<-1e-7).mean()),minimum_contribution_projection=float(a0[:,2].min()),
                observation_grad_norm=float(a0[:,4].mean()),physics_grad_norm=float(a0[:,5].mean())))
        if ep%12==0 or ep==cap:
            if rp.is_file():
                shadow=previous.with_suffix('.pt.tmp');shutil.copyfile(rp,shadow);shadow.replace(previous)
            atomic(rp,dict(token=token,model=m.state_dict(),optimizer=opt.state_dict(),scheduler=scheduler.state_dict(),
                           history=hist,gradients=gradients,best=best,best_score=best_score,best_epoch=best_epoch,
                           initial=initial,seconds=spent+time.perf_counter()-clock,steps=steps,cap=cap,spec=spec,normalization=d.norm,
                           np_rng=gen.bit_generator.state,cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state()))
    assert len(hist)==cap and steps==int(np.ceil(len(d.train)/768))*cap
    if override_cap is None:
        assert steps==int(base['steps'])
    spent+=time.perf_counter()-clock if epoch0<cap else 0.
    last=hist[-12:]
    flagged=cap-best_epoch<8 or (len(last)==12 and min(x['score'] for x in last[:6])-min(x['score'] for x in last[6:])>.018) or any(x['lr_after']<x['lr_before'] for x in last[-4:])
    status='ACTIVE_AT_MATCHED_BUDGET' if flagged else 'NO_TRIGGER_AT_MATCHED_BUDGET'
    atomic(rd/'best.pt',dict(state=best,token=token,best_epoch=best_epoch,spec=spec,normalization=d.norm,initial=initial))
    table(rd/'history.csv',hist);table(rd/'gradients.csv',gradients)
    m.load_state_dict(best)
    return _completed(case,m,pid,seed,h,stage,rd,best,base,best_epoch,spec,
                      dict(cap=cap,steps=steps,init=initial,seconds=spent,budget_status=status))


def ridge(prep,stage):
    spec=prep.spec;d=prep.d; seed=0
    rd=path(d.pid,seed,0,spec)
    if (rd/'done.json').exists():
        return load(rd/'done.json')['proof']
    rd.mkdir(parents=True,exist_ok=True)
    clock=time.perf_counter()
    x=np.column_stack([d.x.cpu().numpy().reshape(len(d.t),-1),d.c.cpu().numpy(),np.ones(len(d.t))]).astype(float)
    t=d.t; i=d.train
    bound=np.quantile(t[i],[.45,.62,.79,1.])
    weights=[]; val_rows=[]; pred=[]
    grid=load(DESIGN)['ridge']['alpha_grid']
    for h in H:
        k=h//5-1; y=d.support['y'][:,k]; valid=d.mask[:,k]; delta=y-d.support['anchor']
        def fit(g,alpha):
            a=x[g]; w=1/np.maximum(2.2,y[g])**2
            r=np.eye(a.shape[1])*alpha;r[-1,-1]=0
            return np.linalg.solve((a*w[:,None]).T@a+r,a.T@(w*delta[g]))
        scores=[]
        for alpha in grid:
            each=[]
            for a,b in zip(bound[:-1],bound[1:]):
                tr=i[(t[i]+120<a)&valid[i]];va=i[(t[i]>=a)&(t[i]+120<=b)&valid[i]]
                z=np.maximum(.1,d.support['anchor'][va]+x[va]@fit(tr,alpha))
                value=float(np.mean(100*abs(z-y[va])/y[va]))
                each.append(value)
                val_rows.append(dict(horizon=h,alpha=alpha,block_start=float(a),block_end=float(b),
                                     train_n=len(tr),inner_val_n=len(va),mard=value))
            scores.append((float(np.mean(each)),alpha))
        _,best=min(scores)
        w=fit(i[valid[i]],best);weights.append(w)
        pred.append(np.maximum(.1,d.support['anchor']+x@w))
    tab=np.column_stack(pred)
    npz(rd/'model.npz',coefficients=np.column_stack(weights))
    table(rd/'regularization_TRAIN.csv',val_rows)
    dst=R/'predictions'/d.pid/'H0'/'0'/f'{identity(spec)}.npz'
    npz(dst,t=t,h=H,prediction=tab)
    relative=rd.relative_to(ROOT).as_posix()
    metrics,regime=_table_scores(d.support,t,H,tab,None,None,relative,spec,seed,0,stage)
    proof=dict(arm=spec['name'],stage=stage,pid=d.pid,seed=0,fit_h=0,cap=0,steps=0,reference_steps=None,
               support_sha=support_key(d),active_seconds=time.perf_counter()-clock,fit_dir=relative,best_sha=sha(rd/'model.npz'),
               prediction=dst.relative_to(ROOT).as_posix(),pred_sha=sha(dst),actual_parameters=np.size(weights),
               physics_weight=0.,budget_status='DIRECT_CLOSED_FORM_TRAIN',normalization=d.norm)
    save(rd/'done.json',dict(proof=proof,metrics=[dict(pid=d.pid,**q) for q in metrics],regimes=[dict(pid=d.pid,**q) for q in regime]))
    return proof
