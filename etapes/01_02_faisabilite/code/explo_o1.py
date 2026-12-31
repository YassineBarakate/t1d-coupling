"""EXPLORATOIRE, non prevu au protocole, plis internes seulement : quelle entree future porte le gain de O1 ?"""
import os; os.environ['OMP_NUM_THREADS']='2'; os.environ['LOKY_MAX_CPU_COUNT']='10'
from donnees import *; import variables as V
from joblib import Parallel,delayed
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
CF=json.loads((O/'etape1/PROTOCOLE_ETAPE_1_LOCK.json').read_text(encoding='utf-8'))['grille'][json.loads((O/'etape1/CONFIG_ETAPE1.json').read_text())['config']]
S={'C':'','repas':'D','bolus':'B','basal':'u','repas+bolus':'BD','O1':'BDu'}
def proj(p,t,h,S):
    phi,gam=core.operators(core.K); z=core.cascade({k:p[k][:t.max()+1] for k in ('u','B','D')})[t].copy(); u=p['u'][t]; X=np.zeros(len(t)); Q=X.copy()
    for m in range(1,h+1):
        z=z@phi.T+u[:,None]*gam
        if 'B' in S: z[:,0]+=p['B'][t+m]
        if 'D' in S: z[:,4]+=core.NU*p['D'][t+m]
        if 'u' in S: u=p['u'][t+m]
        X+=z[:,3]; Q+=z[:,5]
    return {'f_pX':X/h,'f_pQ':Q/60.,'f_pI':z[:,2],'f_pQ1':z[:,4]}
def job(pid,per,h):
    p,s=load(pid,'train'); fit,val=rows(s,per); t=s['t']; k=h//5-1; ok=s['mask'][:,k]; y=s['y'][:,k].astype(float); a=s['anchor'].astype(float); q=fit[ok[fit]]; v=val[ok[val]]; base=dict(V.causal(p,t)); base.update(V.project(p,t,h,False)); out=[]
    for n,z in S.items():
        F=dict(base)
        if z: F.update(V.fut(p,t,h,tuple(z))); F.update(proj(p,t,h,z))
        X=np.column_stack(list(F.values())).astype(np.float32); m=HGB(loss='absolute_error',early_stopping=False,random_state=149,**CF).fit(X[q],(y-a)[q],sample_weight=1/y[q]); out.append(dict(patient=pid,pli=per,horizon=h,futur=n,MARD=100*np.mean(abs(a[v]+m.predict(X[v])-y[v])/y[v])))
    return out
d=pd.DataFrame([x for r in Parallel(n_jobs=10)(delayed(job)(a,b,h) for h in (60,90,120) for a in P for b in ('P1','P2')) for x in r]); d.to_csv(O/'etape1/EXPLORATOIRE_DECOMPOSITION_O1.csv',index=False)
g=d.groupby(['patient','pli','futur']).MARD.mean().unstack()[list(S)]; print(g.round(2)); r=100*(1-g.div(g.C,axis=0)); print('gain relatif %\n',r.round(1)); print('macro\n',g.groupby('pli').mean().round(2)); mm=g.groupby('pli').mean(); print((100*(1-mm.div(mm.C,axis=0))).round(1))
e=pd.read_csv(O/'etape1/METRIQUES_SELECT.csv',dtype={'patient':str}); e=e[(e.role=='evaluation')&(e.fraction==1)&e.horizon.isin([60,90,120])].groupby(['patient','bras']).MARD.mean().unstack(); e['gain_O1_%']=100*(1-e.O1/e.C); print('SELECT par patient\n',e.round(2))
