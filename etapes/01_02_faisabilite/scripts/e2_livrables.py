import os
import sys; sys.path.insert(0,os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'code2'))
from etape2 import *
a=[]
for w in ('PLIS','SELECT'):
    d=pd.read_csv(O/f'etape1/METRIQUES_{w}.csv',dtype={'patient':str}); d=d.rename(columns={'periode':'partition'}); d['partition']=np.where((d.partition=='FULL')&(d.role=='evaluation'),'SELECT',np.where(d.partition=='FULL','TRAIN',d.partition)); d['graine']='149'; a.append(d.assign(etape=1))
    d=pd.read_csv(E/f'METRIQUES_{w}.csv',dtype={'patient':str,'graine':str}); d['partition']=np.where((d.partition=='FULL')&(d.role=='evaluation'),'SELECT',np.where(d.partition=='FULL','TRAIN',d.partition)); a.append(d.assign(etape=2,fraction=1.))
r=pd.concat(a)[['etape','bras','patient','partition','role','horizon','graine','fraction','MARD','MAE','RMSE','biais','ratio_persistance','n']]; assert r.drop(columns='fraction').notna().all().all() and not r.duplicated(['etape','bras','patient','partition','role','horizon','graine','fraction']).any(); r.to_csv(O/'RESULTATS.csv',index=False,float_format='%.6f'); print('RESULTATS',len(r))
(O/'PREDICTIONS').mkdir(exist_ok=True); out=[]
for noms,pers in ((['B0','B1','B2','G','F','E'],('P1','P2')),(['B0','E'],('FULL',))):
    for per in pers:
        for nom in noms:
            for pid,(pr,y,m,t,an) in previsions(nom,per).items():
                for i,q in enumerate(pr):
                    for j,h in enumerate(H): k=m[:,j]; out.append(pd.DataFrame(dict(bras=nom,patient=pid,partition='SELECT' if per=='FULL' else per,horizon=h,graine=SEEDS[i] if len(pr)>1 else 'moyenne',t=t[k],cible=y[k,j],ancre=an[k],prediction=q[k,j])))
q=pd.concat(out); q.to_csv(O/'PREDICTIONS/ETAPE_2.csv.gz',index=False,float_format='%.5f'); print('PRED2',len(q))
import shutil
for w in ('PLIS','SELECT'): shutil.copyfile(O/f'etape1/PREDICTIONS_{w}.csv.gz',O/f'PREDICTIONS/ETAPE_1_{w}.csv.gz')
s=r[(r.etape==2)&(r.role=='evaluation')&r.horizon.isin([60,90,120])]; print(s.groupby(['partition','bras'])[['MARD','MAE','RMSE','biais','ratio_persistance']].mean().round(3)); print(r[(r.etape==2)&(r.role=='evaluation')&(r.bras=='B0')&(r.partition=='SELECT')].groupby(['patient','horizon']).MARD.mean().unstack().round(2))
