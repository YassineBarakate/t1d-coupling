"""Autonomous Windows campaign. Every worker writes only its patient directory."""
import argparse,subprocess
from threadpoolctl import threadpool_limits
from finalbase import *
from train_final import freeze,triplet

def cases(p,h):
    a=make_case(p,h,"ZERO")
    b=object.__new__(DirectCase)
    b.__dict__=dict(a.__dict__)
    return a,b

def pilot():
    from audit_final import historical
    freeze()
    if not (R/"P1_reference_receipt.json").exists():historical()
    p,s,h=PILOT
    a,d=cases(patients()[p],h)
    clock=time.perf_counter()
    q=triplet(a,d,p,s,h,pilot=True)
    assert all(x["reused_same_run_resume"] for x in q["members"])
    rr=q["members"]
    meta(R/"pilot_receipt.json",dict(identity=PILOT,epochs=q["epochs"],steps=rr[0]["steps"],
         observed_resume=[x["restored_epochs"] for x in rr],peak_bytes=max(x["peak_gpu_bytes"] for x in rr),
         seconds=time.perf_counter()-clock,active_seconds=[x["active_seconds"] for x in rr],
         disk_free_bytes=__import__("shutil").disk_usage(ROOT).free,legitimate_campaign_members=3))
    log("P1_pilot_final",triplet=PILOT,epochs=q["epochs"],peak_GPU=max(x["peak_gpu_bytes"] for x in rr))

def work(pid,stage):
    p=patients()[pid]
    hs=H if stage=="P2" else (0,)
    got=[]
    for h in hs:
        a,b=cases(p,h)
        for seed in SEEDS:
            q=triplet(a,b,pid,seed,h)
            got.append(str(trip_path(pid,seed,h).relative_to(ROOT).as_posix()))
            log("triplet_complete",pid=pid,h=h,seed=seed,epochs=q["epochs"],phase=stage,n=len(got))
    meta(R/f"{stage}_{pid}.json",dict(pid=pid,triplets=got,complete=True))

def fanout(stage):
    # Two independent workers are under the GPU limit measured during P1.
    todo=[p for p in ("PAT3","PAT1","PAT4","PAT2") if not (R/f"{stage}_{p}.json").exists()]
    active={}
    failures={}
    while todo or active:
        while todo and len(active)<2:
            p=todo.pop(0)
            out=(LOG/f"{stage}_{p}.log").open("a",encoding="utf8")
            err=(LOG/f"{stage}_{p}.err").open("a",encoding="utf8")
            j=subprocess.Popen([sys.executable,"-B","-u",str(CODE/"dispatch_final.py"),stage,"--pid",p],
                               cwd=ROOT,stdout=out,stderr=err)
            active[p]=j,out,err
            log("worker_started",phase=stage,pid=p,process=j.pid)
        lost=[]
        for pid,(q,out,err) in list(active.items()):
            rc=q.poll()
            if rc is None:continue
            out.close();err.close();active.pop(pid)
            if rc or not (R/f"{stage}_{pid}.json").is_file():
                with (LOG/"attempts.jsonl").open("a",encoding="utf8") as s:
                    s.write(json.dumps(dict(phase=stage,pid=pid,code=rc,utc=pd.Timestamp.now(tz="UTC").isoformat()))+"\n")
                failures[pid]=failures.get(pid,0)+1
                if failures[pid]<=1:todo.append(pid)
                else:lost.append(pid)
        if lost:
            for q,out,err in active.values():q.wait();out.close();err.close()
            raise RuntimeError((stage,lost))
        if active:time.sleep(3)
    count=sum(len(read(R/f"{stage}_{p}.json")["triplets"]) for p in PIDS)
    assert count==(280 if stage=="P2" else 40)
    meta(R/(stage+"_receipt.json"),dict(triplets=count,phase=stage))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["freeze","pilot","P2","P3"])
    p.add_argument("--pid",choices=PIDS)
    a=p.parse_args()
    dirs()
    if a.stage=="freeze":return freeze()
    if a.stage=="pilot":return pilot()
    assert (R/"pilot_receipt.json").exists()
    if a.pid:return work(a.pid,a.stage)
    fanout(a.stage)

if __name__=="__main__":
    with threadpool_limits(limits=1):main()
