"""Origines et entrees causales. python b_origines.py TRAIN|DEV|VALIDATION
Pas k (5 min). CGM : lignes <= t. Basal, bolus, glucides : lignes <= t-5 min.
La ligne d'insuline k couvre [k,k+5 min) ; ses impulsions sont placees a son horodatage."""
from commun import *
import sys,time; from concurrent.futures import ProcessPoolExecutor; from numba import njit
import acces,v3_core as core
P=pd.read_pickle(A3/'sorties/passe1_train.pkl'); PHI,GAM=core.operators(core.K,5.); SS=np.array([1.,1.,1.,.10,50.,50.]); CAP=2000
@njit(cache=False)
def cascade5(b,B,C,Phi,Gam,nu):
    n=len(b); Z=np.zeros((n+1,6)); w=np.zeros(6)
    for k in range(n):
        w[:]=Z[k]; w[0]+=B[k]; w[4]+=nu*C[k]; Z[k+1]=Phi@w+Gam*(b[k]/5.)
    return Z
def grille(d):
    t=((d.date-d.date.iloc[0]).dt.total_seconds().to_numpy()/300).round().astype(int); n=t[-1]+1; r={}
    for c in ('CGM','basal','bolus','insulin','carbs'): r[c]=np.full(n,np.nan); r[c][t]=d[c].to_numpy(float)
    m=d.date.iloc[0]; r['slot0']=m.hour*12+m.minute//5; return r
def fen(c,k,w): return c[k]-c[np.maximum(k-w,0)]      # somme des lignes k-w..k-1
def variables(r,k):
    """Toutes les entrees aux origines k ; n'utilise que CGM[<=k] et insuline/glucides[<=k-1]."""
    g=r['CGM']; y=np.where((g>40)&(g<400),g/MG,np.nan); n=len(g); b,B,C=r['basal'],r['bolus'],r['carbs']
    i=np.maximum.accumulate(np.where(np.isfinite(b),np.arange(n),-1)); bk=np.where(i>=0,b[np.maximum(i,0)],0.); B0,C0=np.nan_to_num(B),np.nan_to_num(C)
    Z=cascade5(bk,B0,C0,PHI,GAM,core.NU)[k]; q=k[:,None]-np.arange(11,-1,-1); x=np.zeros((len(k),12,6),np.float32)
    x[:,:,0]=y[q]; x[:,:,1]=1.; x[:,:,3]=np.log1p(B0[q-1]/2.); x[:,:,4]=np.log1p(C0[q-1]/20.); x[:,:,5]=bk[q-1]*12.
    cs=lambda v:np.r_[0.,np.cumsum(v,dtype=float)]; phi=2*np.pi*((r['slot0']+k)%288)/288; c=[np.sin(phi),np.cos(phi),(y[k]-y[k-3])/2]
    for v,s1,s2 in ((C0,20.,30.),(B0,2.,3.)):
        l=np.maximum.accumulate(np.where(v>0,np.arange(n),-10**6))[k-1]; cv=cs(v)
        c+=[np.clip(np.log1p((k-l)*5.)/np.log(1441),0,1),np.log1p(fen(cv,k,6)/s1),np.log1p(fen(cv,k,24)/s2)]
    c+=list((Z/SS).T)
    for v in (b,B,C): cv=cs(np.isnan(v)); c+=[fen(cv,k,w)/np.minimum(k,w) for w in (12,288)]
    I=r['insulin']; ok=np.isfinite(I); nb=fen(cs(ok),k,2016); tdd=np.where(nb>=288,fen(cs(np.nan_to_num(I)),k,2016)/np.maximum(nb,1)*288,np.nan)
    pente=y[k[:,None]+np.array([-3,-2,-1,0])]@np.array([-.06,-.02,.02,.06]); gp0=np.clip(y[k]+core.K.tauC*pente,.1,30.)
    return dict(x=x,c=np.column_stack(c).astype(np.float32),z=Z.astype(np.float32),u=(bk[k-1]/5).astype(np.float32),gp0=gp0.astype(np.float32),g0=y[k].astype(np.float32),tdd=tdd.astype(np.float32)),y
def origines(r,part,commun):
    g=r['CGM']; y=np.where((g>40)&(g<400),g/MG,np.nan); ok=np.isfinite(y); n=len(g); fin=n-288 if commun else n; k=np.arange(12,max(12,fin-24))
    k=k[(r['slot0']+k)%6==0]; m=np.ones(len(k),bool)
    for j in range(13): m&=ok[k-j]
    for h in HK: m&=ok[k+h]
    jv=0
    if part=='TRAIN':
        j=(r['slot0']+np.arange(n))//288; J=j[-1]+1; f=np.isfinite(g); pos=np.flatnonzero(f); base=max(1,int(np.median(np.diff(pos)))); N=lambda q:np.bincount(j[q],minlength=J)
        v=(N(f)*base/288>=.7)&(N(np.isfinite(r['basal']))/288>=.8)&(N(r['bolus']>0)>0)&(N(r['carbs']>0)>0); jv=int(v.sum()); m&=v[j[k]]
    k=k[m]
    if part=='TRAIN' and len(k)>CAP: k=k[np.linspace(0,len(k)-1,CAP).round().astype(int)]
    return k,jv
def un(a):
    s,i,part,commun=a; r=grille(acces.patient(s,i,P)); k,jv=origines(r,part,commun)
    if len(k)==0: return None,jv
    e,y=variables(r,k); e['y']=y[k[:,None]+HK].astype(np.float32); assert all(np.isfinite(e[q]).all() for q in ('x','c','z','u','gp0','g0','y')); return e,jv
if __name__=='__main__':
    part=sys.argv[1]; L=verifier('DECOUPAGE_3B_LOCK'); T=[(s,i,part,i in L['communs'].get(s,[])) for s in sorted(L[part]) for i in L[part][s]]; t0=time.time(); tab=pd.read_pickle(A3/'sorties/f_table.pkl').set_index(['s','i'])
    with ProcessPoolExecutor(8) as ex: R=list(ex.map(un,T,chunksize=2))
    if part=='TRAIN': assert all(jv==tab.loc[(s,i),'j_bBC'] for (s,i,_,_),(_,jv) in zip(T,R)),'jours valides differents de 3A'
    n=np.array([0 if e is None else len(e['g0']) for e,_ in R]); ex_=[e for e,_ in R if e is not None]; d=D/part; d.mkdir(exist_ok=True)
    for q in ex_[0]: np.save(d/f'{q}.npy',np.concatenate([e[q] for e in ex_]))
    np.save(d/'pat.npy',np.repeat(np.arange(len(T)),n).astype(np.int32)); m=pd.DataFrame([dict(etude=s,id=i,commun=c,n=int(z)) for (s,i,_,c),z in zip(T,n)])
    for q in ('age','cgm_device','insulin_delivery_modality'): m[q]=[tab.loc[(s,i),q] for s,i in zip(m.etude,m.id)]
    m.to_pickle(d/'patients.pkl'); print(part,'patients',len(T),'sans origine',int((n==0).sum()),'origines',int(n.sum()),'min/med/max',n.min(),np.median(n),n.max(),'s',round(time.time()-t0)); print(m.groupby('etude').n.agg(['size','sum']))
