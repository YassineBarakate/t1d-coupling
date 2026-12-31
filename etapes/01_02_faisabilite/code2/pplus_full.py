"""P+ : meme procedure que P5 (B0_LOCAL, B1_I0, B2_I0). python pplus_full.py test (reproduit P5 plis 2 et 3) | full (tout TRAIN, ecrit le verrou)."""
from bras import *
import sys
from numba import njit
from scipy.optimize import least_squares
from concurrent.futures import ProcessPoolExecutor
NAMES=('kappa_I','kappa_M','Gref','SG'); B=np.array([[1e-4,1],[1e-4,.3],[2.,60.],[.002,.04]]); ST=np.array([[.01,.03,8.,.02],[.001,.06,9.,.01],[.08,.08,7.,.035]]); K=core.K
@njit(cache=False)
def cont(rate,src,y,valid,reset,rho,c,g0,s0):
    gp=g0;gs=s0;out=np.empty(len(y));out[0]=gs
    if reset[0] and valid[0]: gp=y[0];gs=y[0]
    for i in range(len(rate)):
        r=rate[i];n=np.exp(-r)*gp-np.expm1(-r)*src[i]/r;gs=rho*gs+(1-rho-c)*gp+c*n;gp=n
        if (i+1)%5==0:
            j=(i+1)//5;out[j]=gs
            if reset[j] and valid[j]: gp=y[j];gs=y[j]
    return out
def estimer(a):
    pid,per=a; p,s=load(pid); t=s['t']; tr=s['split']=='train'; raw=t[tr]
    if per=='FULL': lo=10**9; prev=raw
    else: lo=int(raw[int({'P1':.6,'P2':.8}[per]*len(raw))]); prev=raw[raw+120<lo]
    cut=int(prev[int(.8*len(prev))]); end=cut-121; y=s['y'][:,HI].astype(float); m=s['mask'][:,HI]&np.isfinite(y)&(y>0)
    rr=np.flatnonzero(tr&(t+120<=end)&m.all(1))[::3]; iv=np.flatnonzero(tr&(t>=cut)&(t+120<lo)); x=v5.initial_states(p,t,K); q=v5.quadrature_components(x,p['u'][t],K)
    pred=lambda th,i:v5.prior_and_sensor(x[i],v5.coefficients(tuple(v[i] for v in q),th[:3],th[3]),K.tauC)[1][:,HI]
    z=core.cascade(p,K); M,G=core.operators(K,.5); nn=(len(p['y'])-1)*5; zh=z[:nn]@M.T+p['u'][:nn,None]*G; ins,meal=zh[:,3],zh[:,5]/K.tauG; rho=np.exp(-1/K.tauC); c=1-K.tauC*(1-rho); j=end//5+1; Y=p['y'][:j].astype(float); va=p['valid'][:j]; tt=np.arange(j)*5; ok=(tt>=30)&(tt%360>=10); hi=ok&~va&(Y>=22.2); lw=ok&~va&(Y<=2.2)&np.isfinite(Y); N=(j-1)*5
    def res(th,mode):
        if mode=='I0': return ((pred(th,rr)-y[rr])/np.maximum(y[rr],2.2)).ravel()
        o=cont(th[3]+th[0]*ins[:N],th[3]*th[2]+th[1]*meal[:N],Y,va,np.arange(j)%72==0,rho,c,th[2],th[2]); w=ok&va; return np.r_[o[w]-Y[w],np.minimum(0,o[hi]-22.2),np.maximum(0,o[lw]-2.2)]
    def fit(mode,fx):
        fr=np.array([i for i in range(4) if i not in fx]); L,U=np.log(B[fr]).T; best=None
        def th(v): r=np.empty(4); r[fr]=np.exp(v); [r.__setitem__(i,x_) for i,x_ in fx.items()]; return r
        for s0 in ST:
            r=least_squares(lambda v:res(th(v),mode),np.clip(np.log(s0[fr]),L+1e-12,U-1e-12),bounds=(L,U),loss='huber',f_scale=.15 if mode=='I0' else .85,max_nfev=55,ftol=1e-9,gtol=1e-8,xtol=1e-9)
            if best is None or r.cost/len(r.fun)<best[0]: best=(r.cost/len(r.fun),th(r.x))
        return best[1]
    F={'B0_LOCAL':fit('C',{3:K.SG}),'B1_I0':fit('I0',{3:K.SG}),'B2_I0':fit('I0',{})}
    sc={k:np.array([100*np.mean(abs(pred(v,iv)[m[iv,h],h]/y[iv,h][m[iv,h]]-1)) for h in range(7)]) for k,v in F.items()}; a0=sc['B0_LOCAL']
    g={k:bool((v[:4]-a0[:4]<=.3).all() and (v[4:]-a0[4:]<=.5).all()) for k,v in sc.items()}; w=min((k for k in F if g[k]),key=lambda k:sc[k][4:].mean())
    return pid,per,dict(choix=w,**dict(zip(NAMES,map(float,F[w]))),fin_ajustement=end,n_ajustement=len(rr),n_interne=len(iv),long_interne={k:float(v[4:].mean()) for k,v in sc.items()},garde=g)
if __name__=='__main__':
    full=sys.argv[1]=='full'; J=[(p,q) for p in P for q in (('FULL',) if full else ('P1','P2'))]
    with ProcessPoolExecutor(4) as ex: R_=list(ex.map(estimer,J))
    if full: f=O/'etape2/PPLUS_FULL_LOCK.json'; assert not f.exists(); f.write_text(json.dumps({a:c for a,_,c in R_},indent=1)); print(f.read_text())
    else:
        pire=0
        for a,b,c in R_:
            g=gains(a,b,'P+')['HUBER']; r=np.r_[g['theta'],g['kinetics']['SG']]; e=max(abs(c[k]/v-1) for k,v in zip(NAMES,r)); pire=max(pire,e); print(a,b,c['choix'],g['choix'],'ecart relatif max',e)
        print('PASS' if pire<1e-3 else 'FAIL',pire)
