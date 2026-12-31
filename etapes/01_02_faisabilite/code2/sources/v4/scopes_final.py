"""Label compartments for post-fit SELECT and CAL programs."""
from finalbase import *

def read_scope(pid,scope):
    dest=R/"label_scopes"/scope/(pid+".npz")
    if scope=="cal":
        assert SELECTION.is_file(),"CAL labels require a sealed SELECT decision"
    assert scope in ("select","cal")
    with np.load(dest,allow_pickle=False) as zz:return {k:zz[k] for k in zz.files}

def prepare():
    """P0 integrity projection only, without any prediction or decision."""
    dirs()
    assert (R/"source_audit.json").exists()
    receipts=[]
    for pid in PIDS:
        with np.load(G3/"results/targets"/(pid+".npz"),allow_pickle=False) as z:
            t,labels=z["t"],z["split"]
            idx=np.where(labels=="val")[0]
            cut=t[idx[int(.60*len(idx))]]
            y=z["y"];m=z["mask"]
            for scope,take in (("select",(labels=="val")&(t+120<cut)),("cal",(labels=="val")&(t>=cut))):
                f0=R/"label_scopes"/scope/(pid+".npz")
                saved_npz(f0,t=t[take],y=y[take],mask=m[take],index=np.flatnonzero(take),
                    origin_hash=key(t[take].tolist()))
                receipts.append(dict(pid=pid,scope=scope,path=f0.relative_to(ROOT).as_posix(),
                    sha256=digest(f0),origins=int(take.sum()),last=int(t[take][-1])))
    rows(R/"label_scope_audit.csv",receipts)

if __name__=="__main__":prepare()
