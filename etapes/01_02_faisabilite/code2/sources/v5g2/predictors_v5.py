"""Matched V4 integral PINN experiments with changed input dimensions only."""
import hashlib
import shutil
import time
from zipfile import is_zipfile

from learned_observers_v5 import atomic, seed_all, tensor, torch, DEV
from physiology_v5 import *

BATCH=768
BUDGET=CAPS
MARGIN=.018
WIDTH=16
WEIGHT=.003


def config(name,history,features=(),cal='C2',observer='V4'):
    return dict(name=name,history=int(history),features=list(features),calibration=cal,observer=observer)


def file_key(spec):
    return hashlib.sha256(repr(sorted(spec.items())).encode()).hexdigest()[:16]


def extra(p,s,features,observer):
    t=s['t']; idx=t//5; n=len(t); cols=[]; names=[]
    def add(block,labels):
        cols.append(np.asarray(block).reshape(n,-1)); names.extend(labels)
    if 'states' in features or 'covariance' in features:
        root=R/'observer_predictions'/p['pid']
        seeds=SEEDS if observer in ('ISRKN_ADAPT','NEURAL_EKF') else ('deterministic',)
        packets=[nz(root/f'{observer}_{v}.npz') for v in seeds]
        for a in packets:
            assert np.array_equal(a['t'],t)
        if 'states' in features:
            a=np.mean([x['state'] for x in packets],0)
            add(a,[f'observer_state_{k}' for k in range(a.shape[1])])
        if 'covariance' in features:
            a=np.log1p(np.mean([x['var'] for x in packets],0))
            add(a,[f'log_observer_variance_{k}' for k in range(a.shape[1])])
    if 'events' in features:
        for k in ('B','D'):
            raw=p[k]; pre=np.r_[0.,np.cumsum(raw)]
            last=np.maximum.accumulate(np.where(raw>0,np.arange(len(raw)),-1440))
            values=np.column_stack([np.minimum(1440,t-last[t]),raw[t],pre[t+1]-pre[t-239],pre[t+1]-pre[t-59]])
            add(values,[f'{k}_age',f'{k}_current',f'{k}_last240',f'{k}_last60'])
        x=old().f.cascade(p)[t]
        add(np.c_[p['u'][t]*60,x[:,1],x[:,3],x[:,4]+x[:,5]],['current_basal_Uh','insulin_S2_U','reduced_insulin_action','active_carb_equivalent'])
    if 'clock' in features:
        phi=2*np.pi*(p['start_hour']*60+t)/1440
        add(np.c_[np.sin(2*phi),np.cos(2*phi),np.sin(3*phi),np.cos(3*phi)],['tod2_sin','tod2_cos','tod3_sin','tod3_cos'])
    if 'variation' in features:
        all_columns=[]; labels=[]
        for lag in (15,30,60,120,240):
            ix=idx[:,None]+np.arange(-lag//5+1,1)
            ok=p['valid'][ix]; val=np.where(ok,p['y'][ix],0.)
            cnt=ok.sum(1).clip(1)
            mu=val.sum(1)/cnt
            sd=np.sqrt(np.maximum(0.,(val**2).sum(1)/cnt-mu**2))
            x=np.arange(ix.shape[1],dtype=float)*5
            x0=(ok*x).sum(1)/cnt
            co=ok*(x-x0[:,None]); denominator=(co**2).sum(1).clip(1)
            slope=(co*val).sum(1)/denominator
            all_columns.extend([sd,slope,ok.mean(1)])
            labels.extend([f'CGM_std_{lag}',f'CGM_slope_{lag}',f'CGM_coverage_{lag}'])
        add(np.column_stack(all_columns),labels)
    return (np.column_stack(cols) if cols else np.empty((n,0))),names


class Data:
    """Keep a complete row set and reuse V4 normalization and tokens."""
    def __init__(self,p,s,spec,override=None):
        old()
        from data_g2 import Windows, tokenise, synth_context, parameters
        self.pid=p['pid']; self.support=s; self.t=s['t']; self.p=p; self.spec=spec
        self.y=s['y'].astype(np.float32); self.mask=s['mask']; self.anchor=s['anchor'].astype(np.float32)
        self.train=np.flatnonzero(s['split']=='train');self.select=np.flatnonzero(s['split']=='select')
        self.cache={}
        self.raw_token=tokenise(p,self.t,spec['history'])
        self.ctx=synth_context(p,self.t,self.anchor,old().f.cascade(p),'common')
        if override is None:
            extra_ctx, self.extra_names=extra(p,s,spec['features'],spec['observer'])
        else:
            extra_ctx,self.extra_names=override
        self.extra=(extra_ctx,self.extra_names)
        self.ctx=np.column_stack([self.ctx,extra_ctx]).astype(np.float32)
        self.norm=Windows.normalize(self,self.train)
        assert self.norm['max_train_min']==max(self.t[self.train])
        self.x,self.c=Windows.transform(self,self.norm)
        self.target=tensor(self.y);self.valid=torch.as_tensor(self.mask,device=DEV)
        self.a=tensor(self.anchor)
        self.theta,self.kin=parameters(self.pid,'C2')
        if spec['calibration']!='C2':
            self.theta=np.array(load(R/'calibration_choice.json')['gains'][self.pid][spec['calibration']]['theta'])
        self.cover=(self.raw_token[:,:,1]==1).all(1)


def phys(d):
    from physics_g3 import factors,ode_prior,sensor_matrix
    # Exactly the V4 frozen plasma anchor and the positive affine sensor parameterization.
    state=baseline_states(d.p,d.t,d.kin)
    q=factors(state[:,1:7],d.p['u'][d.t],d.kin,d.theta,24)
    return q,ode_prior(state[:,0],q)


class Forecast:
    def __init__(self,d,h,physical):
        from physics_g3 import sensor_matrix
        self.d=d;self.h=h//5 or 24;self.horizon=[h] if h else list(H)
        self.idx=np.array(self.horizon)//5-1
        self.q=tensor(physical[0][:,:self.h]);self.base=tensor(physical[1][:,:self.h+1])
        A,rho=sensor_matrix(d.kin,self.h);self.A=tensor(A);self.rho=tensor(rho)
        self.sc=[k//5 for k in (5,15,30,60,120) if k//5<=self.h]
        self.scale=tensor([max(.25,d.norm['endpoint_scale'][i-1]) for i in self.sc])
    def model(self):
        from physics_g3 import SplineNet
        return SplineNet(self.d.x.shape[1],self.d.c.shape[1],WIDTH,self.h).to(DEV)
    def go(self,net,i):
        from physics_g3 import rolled
        d=self.d
        gp,y=net(d.x[i],d.c[i],self.base[i],d.a[i],self.A,self.rho)
        raw=torch.stack([r.square().mean(1) for r in rolled(gp,self.q[i],self.sc)],1)
        return y[:,self.idx],gp,raw


@torch.no_grad()
def infer(case,net,rows):
    net.eval()
    a=[]
    for i in np.array_split(rows,max(1,(len(rows)+1535)//1536)):
        a.append([v.detach().cpu().numpy() for v in case.go(net,i)])
    return tuple(np.concatenate([z[j] for z in a],0) for j in range(3))


def digest_weights(state):
    h=hashlib.sha256()
    for k,v in sorted(state.items()):
        a=v.detach().cpu().contiguous()
        h.update(k.encode());h.update(str((tuple(a.shape),str(a.dtype))).encode());h.update(a.numpy().tobytes())
    return h.hexdigest()


def path(stage,pid,seed,h,spec):
    return C/'predictive'/stage/pid/('MH' if not h else f'H{h}')/str(seed)/spec['name']


def forecast_metrics(case,pred,res,stage,pid,seed,h,spec,elapsed):
    d=case.d; out=[]
    for split,i in [('train',d.train),('select',d.select)]:
        rr=res[i]; scales=case.scale.cpu().numpy()
        normalized=float(np.sqrt((rr/scales**2).mean()))
        for j,k in enumerate(case.horizon):
            col=k//5-1
            out.append(dict(stage=stage,arm=spec['name'],history=spec['history'],pid=pid,seed=seed,fit_h=h,horizon=k,
                            split=split,observed_history_coverage=float(d.cover[i].mean()),normalized_RMS=normalized,
                            physics_RMS_mmol_L=float(np.sqrt(rr.mean())),seconds=elapsed,**summaries(d.support['y'][i,col],
                            pred[i,j],d.mask[i,col],d.anchor[i])))
    return out


def fit_to(case,stage,pid,seed,h,spec,cap):
    from fit_g3 import observation,error
    d=case.d; rd=path(stage,pid,seed,h,spec); rd.mkdir(exist_ok=True,parents=True)
    seed_all(seed); net=case.model()
    opt=torch.optim.AdamW(net.parameters(),lr=.001,weight_decay=1e-4)
    sche=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,mode='min',factor=.5,patience=4,min_lr=1e-5)
    init=digest_weights(net.state_dict());hist=[];steps=0;score_best=float('inf'); best_epoch=0; active=0.;restored=0
    gen=np.random.default_rng(seed)
    ident=hashlib.sha256(f'{stage}/{pid}/{seed}/{h}/{file_key(spec)}/{sha(LOCK)}'.encode()).hexdigest()
    start=time.perf_counter()
    resume=rd/'resume.pt'
    previous=rd/'resume_previous.pt'
    if resume.exists() and not is_zipfile(resume):
        quarantined=rd/f'bad_resume_{sha(resume)[:12]}.pt.invalid'
        resume.replace(quarantined)
        if previous.is_file() and is_zipfile(previous):
            shutil.copyfile(previous,resume)
        save(rd/'recovery.json',dict(invalid_file=quarantined.name,previous_restored=resume.exists()))
    if resume.exists():
        cp=torch.load(resume,map_location='cpu',weights_only=True)
        assert cp['identity']==ident and cp['init']==init and cp['normalization']==d.norm
        net.load_state_dict(cp['model']);opt.load_state_dict(cp['optimizer']);sche.load_state_dict(cp['scheduler'])
        restored=len(cp['history']);hist=cp['history'];steps=cp['steps'];active=cp['active_seconds']
        score_best=cp['score_best'];best_epoch=cp['best_epoch'];best=cp['best'];gen.bit_generator.state=cp['rng']
        torch.set_rng_state(cp['rng_cpu']);torch.cuda.set_rng_state(cp['rng_gpu'])
    assert restored<=cap
    target=d.y[d.select][:,case.idx];mask=d.mask[d.select][:,case.idx]
    scale=case.scale.square()
    go=np.array([k>=30 for k in case.horizon]) if h==0 else np.ones(1,bool)
    eta=np.where(np.array(case.horizon)<=30,7.,12.) if h==0 else np.full(1,10.)
    for epoch in range(restored+1,cap+1):
        net.train();records=[]
        rng=d.train[gen.permutation(len(d.train))]
        order=hashlib.sha256(rng.tobytes()).hexdigest();lr0=opt.param_groups[0]['lr']
        for j in range(0,len(rng),BATCH):
            ids=rng[j:j+BATCH];pred,_,raw=case.go(net,ids)
            l=observation(pred,d.target[ids][:,case.idx],d.valid[ids][:,case.idx]);phy=(raw/scale).mean()
            opt.zero_grad(set_to_none=True)
            (l+WEIGHT*phy).backward()
            grad=torch.nn.utils.clip_grad_norm_(net.parameters(),5.,error_if_nonfinite=True)
            opt.step();steps+=1
            records.append(torch.stack((l.detach(),phy.detach(),grad.detach())))
        pred,_,res=infer(case,net,d.select)
        m,r=error(pred,target,mask);score=float(10*(np.array(m)[go]/eta[go]).mean());sche.step(score)
        if score<score_best-MARGIN:
            score_best=score;best_epoch=epoch
            best={n:v.detach().cpu().clone() for n,v in net.state_dict().items()}
        a,b,grad=torch.stack(records).mean(0).tolist()
        hist.append(dict(epoch=epoch,steps=steps,TRAIN_obs=a,TRAIN_physics=b,grad_norm=grad,SELECT_MARD=m,SELECT_RMSE=r,
                         score=score,lr_before=lr0,lr_after=opt.param_groups[0]['lr'],order_sha=order))
        if epoch%12==0 or epoch==cap:
            if resume.exists():
                backup=previous.with_suffix('.pt.tmp')
                shutil.copyfile(resume,backup)
                backup.replace(previous)
            atomic(resume,dict(identity=ident,model=net.state_dict(),best=best,optimizer=opt.state_dict(),scheduler=sche.state_dict(),
                   history=hist,score_best=score_best,best_epoch=best_epoch,steps=steps,init=init,normalization=d.norm,
                   active_seconds=active+time.perf_counter()-start,rng=gen.bit_generator.state,rng_cpu=torch.get_rng_state(),
                   rng_gpu=torch.cuda.get_rng_state(),spec=spec))
    assert len(hist)==cap and steps==int(np.ceil(len(d.train)/BATCH))*cap
    wall=time.perf_counter()-start
    elapsed=active+(wall if restored<cap else 0.)
    recent=hist[-12:];flags=dict(recent_best=cap-best_epoch<8,
         improving=(len(recent)==12 and min(a['score'] for a in recent[:6])-min(a['score'] for a in recent[6:])>MARGIN),
         recent_lr_drop=any(v['lr_after']<v['lr_before'] for v in recent[-4:]))
    atomic(rd/'best.pt',dict(identity=ident,init=init,best_epoch=best_epoch,model=best,
                  normalization=d.norm,spec=spec,feature_names=d.extra_names))
    table(rd/'history.csv',hist)
    return dict(stage=stage,pid=pid,seed=seed,fit_h=h,arm=spec['name'],history=spec['history'],cap=cap,steps=steps,
                best_epoch=best_epoch,best_score=score_best,raw_best_epoch=int(np.argmin([z['score'] for z in hist])+1),
                flags=flags,last_score=hist[-1]['score'],order_sha=hist[-1]['order_sha'],init_sha=init,
                weights_sha=digest_weights(best),active_seconds=elapsed,restored_epochs=restored,
                parameters=sum(v.numel() for v in net.parameters()),input_tokens=d.x.shape[1],input_context=d.c.shape[1],
                support_sha=hashlib.sha256(d.t[d.train].tobytes()+d.t[d.select].tobytes()+d.mask.tobytes()).hexdigest(),
                identity=ident,checkpoint_dir=rd.relative_to(ROOT).as_posix(),normalization_sha=hashlib.sha256(repr(d.norm).encode()).hexdigest())


def finish(case,record,spec):
    rd=ROOT/record['checkpoint_dir'];d=case.d
    net=case.model(); best=torch.load(rd/'best.pt',map_location='cpu',weights_only=True)
    assert best['identity']==record['identity'];net.load_state_dict(best['model'])
    pred,gp,res=infer(case,net,np.arange(len(d.t)))
    assert np.isfinite(pred).all() and np.isfinite(gp).all() and gp.min()>0
    out=R/'predictions'/record['stage']/d.pid/('MH' if not record['fit_h'] else f'H{record["fit_h"]}')/str(record['seed'])/f'{record["arm"]}.npz'
    npz(out,t=d.t,h=case.horizon,prediction=pred,plasma_knots_SELECT=gp[d.select],raw_squared=res)
    metrics=forecast_metrics(case,pred,res,record['stage'],d.pid,record['seed'],record['fit_h'],spec,record['active_seconds'])
    row={**record,'prediction':out.relative_to(ROOT).as_posix(),'prediction_sha':sha(out),'best_sha':sha(rd/'best.pt'),
         'resume_sha':sha(rd/'resume.pt'),'history_sha':sha(rd/'history.csv'),'status':'COMPLETED'}
    save(rd/'done.json',dict(run=row,metrics=metrics))
    return row


def block(p,s,stage,h,seeds,specs,data_cache,phys_cache):
    complete=[]
    for seed in seeds:
        where=C/'blocks'/stage/p['pid']/('MH' if not h else f'H{h}')/f'{seed}.json'
        if where.is_file():
            complete.append(load(where));continue
        cases=[]
        for spec in specs:
            token=file_key(spec)
            if token not in data_cache:
                data_cache[token]=Data(p,s,spec)
            d=data_cache[token]
            k=spec['calibration']
            if k not in phys_cache:
                phys_cache[k]=phys(d)
            cases.append(Forecast(d,h,phys_cache[k]))
        stepfile=where.with_suffix('.rungs.json')
        rungs=load(stepfile) if stepfile.exists() else []
        assert all(z['decision']=='EXTENDED' for z in rungs[:-1])
        remaining=() if rungs and rungs[-1]['decision']!='EXTENDED' else BUDGET[len(rungs):]
        for cap in remaining:
            rec=[fit_to(x,stage,p['pid'],seed,h,q,cap) for x,q in zip(cases,specs)]
            assert len({(z['steps'],z['order_sha'],z['support_sha']) for z in rec})==1
            grow=any(any(z['flags'].values()) for z in rec)
            decision='MAX_BUDGET' if cap==200 else ('EXTENDED' if grow else 'MATCHED_PLATEAU')
            rungs.append(dict(epoch=cap,decision=decision,records=rec));save(stepfile,rungs)
            log('P3_rung',mode=stage,pid=p['pid'],seed=seed,horizon=h,cap=cap,decision=decision,
                scores=[round(z['best_score'],4) for z in rec])
            if decision!='EXTENDED':
                break
        rr=rungs[-1]
        rows=[]
        for case,z,spec in zip(cases,rr['records'],specs):
            z={**z,'stop':'MAX_BUDGET_ACTIVE' if rr['epoch']==200 and any(z['flags'].values()) else rr['decision']}
            rows.append(finish(case,z,spec))
        done=dict(stage=stage,pid=p['pid'],horizon=h,seed=seed,epoch=rr['epoch'],fits=rows)
        save(where,done);complete.append(done)
        log('P3_matched_block',stage=stage,pid=p['pid'],seed=seed,horizon=h,epoch=rr['epoch'],fits=len(rows))
    return complete


def stage_work(pid,stage,specs):
    p=patient(pid);s=support(pid)
    data={}; cache={}; all_done=[]
    for h in (H if stage=='SPECIALISTS' else (0,)):
        all_done+=block(p,s,stage,h,SEEDS,specs,data,cache)
    save(R/'stage_receipts'/f'{stage}_{pid}.json',dict(n=sum(len(q['fits']) for q in all_done),complete=True))


def archive_section(stage,specs):
    """Two independent patient workers have separate CUDA models and files."""
    import subprocess
    step=R/f'{stage}_SPECS.json'
    if step.exists():
        assert load(step)==specs
    else:
        save(step,specs)
    todo=[p for p in ('PAT3','PAT1','PAT4','PAT2') if not (R/'stage_receipts'/f'{stage}_{p}.json').is_file()]
    active={};fail={}
    while todo or active:
        while todo and len(active)<2:
            p=todo.pop(0)
            out=(L/f'P3_{stage}_{p}.log').open('a',encoding='utf8')
            err=(L/f'P3_{stage}_{p}.err').open('a',encoding='utf8')
            worker=subprocess.Popen([sys.executable,'-B','-u',str(Path(__file__)),stage,p],stdout=out,stderr=err,cwd=ROOT)
            active[p]=worker,out,err
            log('P3_worker',stage=stage,pid=p,process=worker.pid)
        for pid,(job,out,err) in list(active.items()):
            rc=job.poll()
            if rc is None:
                continue
            out.close();err.close();active.pop(pid)
            if rc or not (R/'stage_receipts'/f'{stage}_{pid}.json').is_file():
                fail[pid]=1+fail.get(pid,0)
                if fail[pid]<=1:
                    todo.append(pid)
                else:
                    for task,_,_ in active.values():
                        task.terminate()
                    raise RuntimeError(f'{stage}/{pid} code {rc}, voir {err.name}')
        if active:
            time.sleep(2.)
    rows=[];metrics=[]
    for p in PIDS:
        for h in (H if stage=='SPECIALISTS' else (0,)):
            for seed in SEEDS:
                r=load(C/'blocks'/stage/p/('MH' if not h else f'H{h}')/f'{seed}.json')
                assert len(r['fits'])==len(specs)
                rows.extend(r['fits'])
                for v in r['fits']:
                    done=load(ROOT/v['checkpoint_dir']/'done.json')
                    assert done['run']==v
                    metrics.extend(done['metrics'])
    return rows,metrics


def rank(metrics,ref):
    sx=pd.DataFrame(metrics)
    sx=sx[sx.split=='select']
    by=sx.groupby(['arm','pid','horizon'])[['MARD_pct','normalized_RMS']].mean().groupby(level=[0,2]).mean()
    m=by.MARD_pct.unstack();ph=by.normalized_RMS.unstack()
    perf=[]
    for arm in m.index:
        d=m.loc[arm]-m.loc[ref]
        gain=float(100*(1-m.loc[arm].mean()/m.loc[ref].mean()))
        residual=float(ph.loc[arm].mean()/ph.loc[ref].mean())
        allowed=bool(gain>=2 and (d.loc[list(H[:4])]<=.15).all() and (d.loc[list(H[4:])]<=.30).all() and residual<=1.05)
        perf.append(dict(arm=arm,SELECT_MARD=float(m.loc[arm].mean()),relative_gain_pct=gain,normalized_RMS_ratio=residual,
                         admissible=allowed,**{f'MARD_{h}':m.loc[arm,h] for h in H},**{f'delta_pp_{h}':d.loc[h] for h in H}))
    return sorted(perf,key=lambda row:(row['SELECT_MARD'],row['arm']))


def pick(perf,ref):
    return next((a['arm'] for a in perf if a['admissible']),ref)


def invariance(spec):
    from observers_v5 import perturb
    out=[]
    stage='INPUTS';h=0
    for pid in PIDS:
        p=patient(pid);s=support(pid);i=np.flatnonzero(s['split']=='select');j=int(i[len(i)//2]);t=int(s['t'][j]); seed=149
        d=Data(p,s,spec); case=Forecast(d,h,phys(d))
        rd=path(stage,pid,seed,h,spec)
        net=case.model();net.load_state_dict(torch.load(rd/'best.pt',map_location='cpu',weights_only=True)['model'])
        a,_,_=infer(case,net,np.array([j]))
        pp=perturb(p,t)
        dp=Data(pp,s,spec); assert dp.norm==d.norm
        other=Forecast(dp,h,phys(dp))
        qq,_,_=infer(other,net,np.array([j+1,j]))
        dist=float(abs(qq[1]-a[0]).max())
        z=float(abs(dp.x[j]-d.x[j]).max());c=float(abs(dp.c[j]-d.c[j]).max())
        assert dist<3e-5 and z<3e-6 and c<3e-6,(pid,dist,z,c)
        out.append(dict(pid=pid,config=spec['name'],origin=t,max_prediction_delta=dist,max_input_delta=max(z,c),
                        train_normalization_invariant=True,observer_invariance_source='results/observer_causality.csv'))
    return out


def run():
    from datetime import datetime,timezone
    hist=[config(f'HIST{k:03}',k) for k in HISTORIES]
    before,prior=archive_section('HISTORY',hist)
    r0=rank(prior,'HIST030'); current=pick(r0,'HIST030')
    raw_history=r0[0]['arm']; length=int(raw_history[-3:])
    table(ROOT/'V5_G1_HISTORY_COMPARISON.csv',prior)
    table(R/'history_selection.csv',r0)
    observers=load(R/'observer_choice.json')
    ob=next(r['observer'] for r in observers['rank'] if r['observer'] in ('NEURAL_EKF','EKF','UKF'))
    static=load(R/'calibration_choice.json')['static_for_P3']
    # Include the raw best history in the input panel even if it missed the stand-alone guard.
    specs=[config('REF30',30)]
    if length!=30:
        specs.append(config('BEST_HISTORY',length))
    specs.extend(config(name,length,features,observer=ob) for name,features in
                 [('STATES',('states',)),('STATES_COV',('states','covariance')),('EVENTS',('events',)),
                  ('CLOCK',('clock',)),('VARIATION',('variation',)),('ALL',('states','covariance','events','clock','variation'))])
    specs.append(config('LATENT_ISRKN',length,('states','covariance'),observer='ISRKN_ADAPT'))
    if static!='C2':
        specs.append(config('CALIBRATED',length,cal=static))
        specs.append(config('ALL_CALIBRATED',length,('states','covariance','events','clock','variation'),cal=static,observer=ob))
    assert len(hist)+len(specs)<=18
    middle,ablation=archive_section('INPUTS',specs)
    rb=rank(ablation,'REF30')
    shortlist=[r['arm'] for r in rb if r['admissible']][:2]
    end=[next(a for a in specs if a['name']==x) for x in ['REF30',*shortlist]]
    table(ROOT/'V5_G1_INPUT_ABLATION.csv',ablation)
    table(R/'inputs_selection.csv',rb)
    last,special=archive_section('SPECIALISTS',end)
    rc=rank(special,'REF30');name=pick(rc,'REF30');final=next(a for a in specs if a['name']==name)
    table(R/'specialist_selection.csv',rc)
    table(ROOT/'V5_G1_RUN_LEDGER.csv',before+middle+last)
    full=prior+ablation+special
    table(ROOT/'V5_G1_ALL_HORIZONS.csv',full)
    d=pd.DataFrame(full)
    patient_level=d.groupby(['stage','arm','pid','horizon','split'],as_index=False).agg(
        seeds=('seed','nunique'),MARD_pct=('MARD_pct','mean'),RMSE=('RMSE','mean'),MAE=('MAE','mean'),
        MARD_SD=('MARD_pct','std'),normalized_RMS=('normalized_RMS','mean'),low_MARD_pct=('low_MARD_pct','mean'),
        excursion_MARD_pct=('excursion_MARD_pct','mean'))
    table(ROOT/'V5_G1_PATIENT_RESULTS.csv',patient_level)
    checks=invariance(final)
    table(R/'predictor_causality.csv',checks)
    save(SELECT,dict(utc=datetime.now(timezone.utc).isoformat(),protocol_sha256=sha(LOCK),
                     phase_inputs={k:sha(R/f'{k}_SPECS.json') for k in ('HISTORY','INPUTS','SPECIALISTS')},
                     selected=final,best_standalone_history=int(raw_history[-3:]),retained_history_candidate=int(current[-3:]),
                     calibration_experiment=load(R/'calibration_choice.json')['preferred'],observer_experiment=load(R/'observer_choice.json')['preferred'],
                     input_finalists=shortlist,history_ranking=r0,input_ranking=rb,specialist_ranking=rc,
                     benchmark_sha256=sha(ROOT/'V5_G1_ALL_HORIZONS.csv'),prohibition='CAL and TEST labels absent'))
    return dict(history_fits=len(before),input_fits=len(middle),specialist_fits=len(last),selected=name,results_rows=len(full))


if __name__=='__main__':
    arg,pid=sys.argv[1:]
    old()
    stage_work(pid,arg,load(R/f'{arg}_SPECS.json'))
