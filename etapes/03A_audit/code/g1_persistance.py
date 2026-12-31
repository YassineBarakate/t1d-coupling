"""G : persistance sur VALIDATION uniquement."""
import acces, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
P=pd.read_pickle(acces.OUT+r'\passe1_train.pkl'); H=(5,10,15,30,60,90,120)
def un(k):
    s,i,cap=k; d=acces.patient(s,i,P,['CGM']); t=((d.date-d.date.iloc[0]).dt.total_seconds().to_numpy()/300).round().astype(int); g=np.full(t[-1]+1,np.nan); g[t]=d.CGM.to_numpy()/18.0156
    g[(g<=2.2)|(g>=22.2)]=np.nan; n=len(g)
    a=np.arange(12,n-24); ok=np.all(np.isfinite(np.stack([g[a-j] for j in range(13)])),0)&np.all(np.isfinite(np.stack([g[a+h//5] for h in H])),0); a=a[ok]; o=[]
    for h in H:
        y=g[a+h//5]; e=g[a]-y; o.append(dict(etude=s,capteur=cap,p=i,horizon=h,n=len(a),MARD=100*np.mean(np.abs(e)/y),MAE=np.mean(np.abs(e)),RMSE=np.sqrt(np.mean(e**2)),biais=e.mean()))
    return o
if __name__=='__main__':
    q=pd.read_pickle(acces.OUT+r'\f_table.pkl'); v=q[q.part=='VALIDATION']; assert not v.commun.any() and not set(v.s)&set(acces.RESERVEES+acces.EXCLUES)
    with ProcessPoolExecutor(8) as ex: r=pd.DataFrame([x for l in ex.map(un,v[['s','i','cgm_device']].values.tolist()) for x in l])
    r.to_pickle(acces.OUT+r'\g_persistance.pkl'); M=['MARD','MAE','RMSE','biais']
    t=pd.concat([r.assign(etude='TOTAL'),r]).groupby(['etude','horizon'])[M].mean(); t['patients']=pd.concat([r.assign(etude='TOTAL'),r]).groupby(['etude','horizon']).p.size(); t['origines']=pd.concat([r.assign(etude='TOTAL'),r]).groupby(['etude','horizon']).n.sum(); print(t.round(3).to_string())
    t.round(4).reset_index().to_csv(acces.OUT+r'\persistance_validation.csv',index=False)
    x=r[r.etude=='Loop']; print(x.groupby(['capteur','horizon']).MARD.agg(['mean','size']).unstack().round(2).to_string())
