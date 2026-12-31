"""Parametres de population : objectif I0 de P5 (least_squares, Huber .15 sur l'erreur relative, 7 horizons, 3 departs, memes bornes, SG libre).
100 origines regulierement reparties par patient de TRAIN hors DEV."""
from commun import *
import time,v3_core as core,v5_final as v5; from scipy.optimize import least_squares
NOMS=('kappa_I','kappa_M','Gref','SG'); B=np.array([[1e-4,1],[1e-4,.3],[2.,60.],[.002,.04]]); ST=np.array([[.01,.03,8.,.02],[.001,.06,9.,.01],[.08,.08,7.,.035]]); K=core.K
charge=lambda part,q,mode=None:np.load(D/part/f'{q}.npy',mmap_mode='r')
def rapport(tdd,ref): return np.clip(ref/np.maximum(np.where(np.isfinite(tdd),tdd,ref),1e-6),.25,4.)
if __name__=='__main__':
    t0=time.time(); pat=np.array(charge('TRAIN','pat')); td=np.array(charge('TRAIN','tdd')); ref=float(np.nanmedian(pd.Series(td).groupby(pat).median()))
    deb=np.flatnonzero(np.r_[True,np.diff(pat)>0]); fin=np.r_[deb[1:],len(pat)]; ix=np.concatenate([np.linspace(a,b-1,100).round().astype(int) for a,b in zip(deb,fin)])
    z,u,gp0,g0,y=(np.array(charge('TRAIN',q)[ix],float) for q in ('z','u','gp0','g0','y')); r=rapport(td[ix],ref)
    x=np.column_stack((gp0,z,g0)); L,R,Me=v5.quadrature_components(x,u,K); L=L*r[:,None]; R=R*r[:,None]; HI=HK-1
    def pred(th): return v5.prior_and_sensor(x,v5.coefficients((L,R,Me),th[:3],th[3]),K.tauC)[1][:,HI]
    res=lambda v:((pred(np.exp(v))-y)/np.maximum(y,2.2)).ravel(); lo,up=np.log(B).T; F=[]
    for s0 in ST:
        q=least_squares(res,np.clip(np.log(s0),lo+1e-12,up-1e-12),bounds=(lo,up),loss='huber',f_scale=.15,max_nfev=55,ftol=1e-9,gtol=1e-8,xtol=1e-9); F.append((q.cost/len(q.fun),np.exp(q.x),q.nfev)); print(F[-1],round(time.time()-t0),flush=True)
    th=min(F,key=lambda a:a[0])[1]; m=lambda p:(100*pd.DataFrame(abs(p-y)/y).groupby(np.repeat(np.arange(len(deb)),100)).mean().mean()).round(2).tolist()
    out=dict(statut='VERROUILLE',date=maintenant(),objectif='I0 de P5 : Huber .15 sur erreur relative, 7 horizons',n_origines=len(ix),patients=len(deb),TDD_reference=ref,**{a:float(b) for a,b in zip(NOMS,th)},bornes=dict(zip(NOMS,B.tolist())),a_la_borne=[a for a,b,(l,h) in zip(NOMS,th,B) if b<l*1.01 or b>h*.99],cinetiques='nominales sauf SG',essais=[dict(cout=float(a),theta=b.tolist(),nfev=int(c)) for a,b,c in F],rapport_TDD_part_bornee=float(np.mean((r<=.25)|(r>=4))),MARD_ajustement_prior=m(pred(th)),MARD_ajustement_persistance=m(np.repeat(g0[:,None],7,1)))
    print(json.dumps(out,indent=1)); print(verrou('PARAMETRES_POPULATION_LOCK',out),round(time.time()-t0))
