"""Variables tabulaires de l'etape 1. Fenetres passees fermees a droite a t ; fenetre future (t,t+h]."""
import numpy as np
from donnees import core,H,HI,MAC
CS=lambda x:np.r_[0.,np.cumsum(x)]
def last_dt(x,t,cap=1440):
    i=np.maximum.accumulate(np.where(x>0,np.arange(len(x)),-10**6)); return np.minimum(t-i[t],cap).astype(float)
def next_dt(x,t,h):
    n=len(x); i=np.minimum.accumulate(np.where(x>0,np.arange(n),10**7)[::-1])[::-1]; q=i[np.minimum(t+1,n-1)]-t; return np.where(q<=h,q,h+30.).astype(float)
def causal(p,t):
    F={}; j=t//5; y=p['y']; g=lambda k:np.where(j-k>=0,y[np.maximum(j-k,0)],np.nan)
    for k in range(0,25): F[f'g{5*k}']=g(k)
    for k in (1,2,3,6,12,24): F[f'dg{5*k}']=g(0)-g(k)
    v=np.isfinite(y); c1,c2,cn=CS(np.where(v,y,0)),CS(np.where(v,y*y,0)),CS(v)
    for w in (36,72,288):
        lo=np.maximum(j-w+1,0); n=cn[j+1]-cn[lo]; m=(c1[j+1]-c1[lo])/np.maximum(n,1); F[f'gm{w}']=np.where(n>0,m,np.nan); F[f'gs{w}']=np.sqrt(np.maximum((c2[j+1]-c2[lo])/np.maximum(n,1)-m*m,0))
    for a in ('B','D','u'):
        c=CS(p[a])
        for w in (30,60,120,180,360,1440): F[f'{a}{w}']=c[t+1]-c[np.maximum(t+1-w,0)]
    F['u0']=p['u'][t]; F['dtB']=last_dt(p['B'],t); F['dtD']=last_dt(p['D'],t)
    z=core.cascade(p)[t]
    for k in range(6): F[f'z{k}']=z[:,k]
    hr=(float(p['start_hour'])+t/60)%24; F['sin']=np.sin(2*np.pi*hr/24); F['cos']=np.cos(2*np.pi*hr/24)
    return F
def project(p,t,h,future):
    """Propagation de la cascade sur (t,t+h] : basal maintenu et aucun evenement, ou entrees enregistrees."""
    phi,gam=core.operators(core.K); z=core.cascade({k:p[k][:t.max()+1] for k in ('u','B','D')})[t].copy(); u=p['u'][t]; X=np.zeros(len(t)); Q=X.copy()
    for m in range(1,h+1):
        z=z@phi.T+u[:,None]*gam
        if future: z[:,0]+=p['B'][t+m]; z[:,4]+=core.NU*p['D'][t+m]; u=p['u'][t+m]
        X+=z[:,3]; Q+=z[:,5]
    return {'pX':X/h,'pQ':Q/60.,'pI':z[:,2],'pQ1':z[:,4]}
def macros(p,t):
    F={}
    for a in (*MAC,'mac_nan'):
        c=CS(p[a])
        for w in (60,120,240,480): F[f'{a}{w}']=c[t+1]-c[np.maximum(t+1-w,0)]
    return F
def activity(p,t,hr):
    F={}
    for a in ('steps','kcal','run','act_n'):
        c=CS(p[a])
        for w in (30,60,120,360,1440): F[f'{a}{w}']=c[t+1]-c[np.maximum(t+1-w,0)]
    if hr:
        c,n=CS(p['hr']),CS(p['hr_n'])
        for w in (15,60,240): lo=np.maximum(t+1-w,0); m=n[t+1]-n[lo]; F[f'hr{w}']=np.where(m>0,(c[t+1]-c[lo])/np.maximum(m,1),np.nan)
    return F
def fut(p,t,h,names):
    F={}
    for a in names:
        c=CS(p[a]); F[f'f_{a}']=c[t+h+1]-c[t+1]
        for q in range(1,4): F[f'f_{a}_{q}']=c[t+1+h*q//3]-c[t+1+h*(q-1)//3]
        if a in ('B','D'): F[f'f_dt{a}']=next_dt(p[a][:],t,h)
    return F
ARMS=('C','C+M','C+A','C+A_sansFC','O1','O2')
def build(p,t,h,arm,cache=None):
    F=dict(causal(p,t)); F.update(project(p,t,h,False))
    if arm in ('C+M','O2'): F.update(macros(p,t))
    if arm in ('C+A','C+A_sansFC','O2'): F.update(activity(p,t,arm=='C+A'))
    if arm in ('O1','O2'):
        F.update(fut(p,t,h,('B','D','u'))); F.update({'f_'+k:v for k,v in project(p,t,h,True).items()})
    if arm=='O2': F.update(fut(p,t,h,(*MAC,'steps','kcal','run')))
    return np.column_stack(list(F.values())).astype(np.float32),list(F)
