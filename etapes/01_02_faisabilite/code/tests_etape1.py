"""Tests de l'etape 1 : causalite par perturbation, sensibilite des oracles, absence de glycemie future."""
import json,numpy as np
from donnees import *; import variables as V
g=np.random.default_rng(1); out=[]
for pid in P:
    p,s=load(pid,'train'); t=s['t']; 
    ev=[i for i in range(len(t)) if (p['D'][t[i]+1:t[i]+121]>0).any()]; ix=np.r_[g.choice(ev,8,False),g.choice(len(t),8,False)]
    for i in ix:
        a=t[i:i+1]; q=dict(p); T=int(a[0])
        for k in ('B','D','u',*MAC,'mac_nan','steps','kcal','run','act_n','hr','hr_n'): x=p[k].copy(); x[T+1:]=g.random(len(x)-T-1)*9+1; q[k]=x
        y=p['y'].copy(); y[T//5+1:]=g.random(len(y)-T//5-1)*15+3; q['y']=y; r=dict(p); r['y']=y
        for h in (5,60,120):
            for arm in V.ARMS:
                A=V.build(p,a,h,arm)[0]; dq=not np.array_equal(A,V.build(q,a,h,arm)[0],equal_nan=True); dy=not np.array_equal(A,V.build(r,a,h,arm)[0],equal_nan=True)
                out.append((pid,arm,h,dq,dy))
R_={arm:dict(n=sum(o[1]==arm for o in out),change_si_futur_perturbe=sum(o[1]==arm and o[3] for o in out),change_si_glycemie_future_perturbee=sum(o[1]==arm and o[4] for o in out)) for arm in V.ARMS}
ok=all(R_[a]['change_si_futur_perturbe']==0 for a in V.ARMS[:4]) and all(R_[a]['change_si_futur_perturbe']==R_[a]['n'] for a in V.ARMS[4:]) and all(v['change_si_glycemie_future_perturbee']==0 for v in R_.values())
# projection sans futur == cascade officielle quand aucune entree nouvelle
p,s=load('PAT1','train'); t=s['t'][::97]; z=V.project(p,t,60,True)['pI']; ref=core.cascade(p)[t+60,2]; num=float(abs(z-ref).max())
ok&=num<1e-9
(O/'etape1/TESTS.json').write_text(json.dumps(dict(verdict='PASS' if ok else 'FAIL',bras=R_,projection_vs_cascade_ecart_max=num),indent=1)); print(ok,R_,num,'n variables',{a:len(V.build(p,t[:2],60,a)[1]) for a in V.ARMS})
from sklearn.ensemble import HistGradientBoostingRegressor as M; import time,os
X,_=V.build(p,s['t'],120,'O2'); m=s['mask'][:,23]; y=s['y'][:,23]; c=time.time(); M(loss='absolute_error',max_iter=300,learning_rate=.05,max_leaf_nodes=15,early_stopping=False).fit(X[m],(y-s['anchor'])[m],sample_weight=1/y[m]); print('fit s',time.time()-c,'coeurs',os.cpu_count())
