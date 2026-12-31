"""Bras T : HistGradientBoosting par horizon, perte absolue ponderee par 1/glycemie et poids egal par patient. CPU."""
import os; os.environ.setdefault('OMP_NUM_THREADS','10')
from commun import *; import sys,time,joblib; from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from c_population import charge
CFG=dict(loss='absolute_error',learning_rate=.05,max_iter=500,max_leaf_nodes=31,min_samples_leaf=200,l2_regularization=1.,early_stopping=False,random_state=149); PAS=50
def tableau(part):
    p=verifier('PARAMETRES_POPULATION_LOCK')['TDD_reference']; x=np.array(charge(part,'x')[:,:,[0,3,4,5]]).reshape(-1,48); td=np.array(charge(part,'tdd')); return np.column_stack((x,np.array(charge(part,'c')),np.log(np.clip(np.where(np.isfinite(td),td,p),1.,None)/p),~np.isfinite(td))).astype(np.float32)
def poids(pat): n=np.bincount(pat); w=1/n[pat]; return w/w.mean()
def predire(part):
    X=tableau(part); g=np.array(charge(part,'g0')); J=lire(M/'T/fini.json')['iterations']; r=[]
    for h,k in zip(H,J): m=joblib.load(M/f'T/h{h}.joblib'); r.append(np.maximum(g+m.predict(X),.1))
    return np.column_stack(r)
if __name__=='__main__':
    verifier('PROTOCOLE_3B_LOCK'); (M/'T').mkdir(exist_ok=True); X=tableau('TRAIN'); g=np.array(charge('TRAIN','g0')); Y=np.array(charge('TRAIN','y')); w=poids(np.array(charge('TRAIN','pat'))); Xe=tableau('DEV'); ge=np.array(charge('DEV','g0')); Ye=np.array(charge('DEV','y')); we=poids(np.array(charge('DEV','pat'))); it=[]; det=[]
    for j,h in enumerate(H):
        f=M/f'T/h{h}.json'
        if not f.exists():
            t0=time.time(); m=HGB(**CFG).fit(X,Y[:,j]-g,sample_weight=w/Y[:,j]); c={}
            for k,p in enumerate(m.staged_predict(Xe),1):
                if k%PAS==0: c[k]=float(100*np.mean(we*abs(np.maximum(ge+p,.1)-Ye[:,j])/Ye[:,j]))
            b=min(c,key=c.get); m._predictors=m._predictors[:b]; e=float(100*np.mean(we*abs(np.maximum(ge+m.predict(Xe),.1)-Ye[:,j])/Ye[:,j])); assert abs(e-c[b])<1e-9; joblib.dump(m,M/f'T/h{h}.joblib'); f.write_text(json.dumps(dict(horizon=h,iterations=b,DEV=c,secondes=time.time()-t0,sha=sha(M/f'T/h{h}.joblib'))))
        d=lire(f); it.append(d['iterations']); det.append(d); print(h,d['iterations'],round(d['DEV'][str(d['iterations'])],3),round(d['secondes']),flush=True)
    (M/'T/fini.json').write_text(json.dumps(dict(config=CFG,iterations=it,detail=det)))
