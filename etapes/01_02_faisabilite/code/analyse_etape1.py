"""Analyse de l'etape 1 (lecture des predictions deja figees). python analyse_etape1.py plis|select"""
from donnees import *; import sys
E=O/'etape1'; w=sys.argv[1]; m=pd.read_csv(E/f'METRIQUES_{w.upper()}.csv',dtype={'patient':str}); d=pd.read_csv(E/f'PREDICTIONS_{w.upper()}.csv.gz',dtype={'patient':str}); ARMS=['C','C+M','C+A','C+A_sansFC','O1','O2']
pd.set_option('display.width',220); L=(60,90,120); S={pid:load(pid,'train' if w=='plis' else 'select')[0] for pid in P}
d['jour']=0; ev=np.zeros(len(d),bool); rep=ev.copy(); hr=np.zeros(len(d))
for pid,g in d.groupby('patient'):
    p=S[pid]; t,h=g.t.to_numpy(),g.horizon.to_numpy(); mn=t+round(float(p['start_hour'])*60); d.loc[g.index,'jour']=mn//1440; hr[g.index]=(mn%1440)/60
    c=np.r_[0,np.cumsum((p['B']>0)|(p['D']>0))]; r=np.r_[0,np.cumsum(p['D']>0)]; e=np.minimum(t+h+1,len(c)-1); ev[g.index]=c[e]>c[t+1]; rep[g.index]=r[e]>r[np.maximum(t-59,0)]
d['persistance']=d.ancre
A=ARMS+['persistance']
for a in A: d['e_'+a]=100*(d[a]-d.cible).abs()/d.cible
def macro(x,cols): return x.groupby(['partition','horizon','patient'])[cols].mean().groupby(['partition','horizon']).mean()
T=macro(d,['e_'+a for a in A]); T.columns=A; T.round(4).to_csv(E/f'TABLE_MARD_{w.upper()}.csv'); print(T.round(2))
ap=m[(m.role=='ajustement')&(m.fraction==1)].groupby(['periode','horizon','bras']).MARD.mean().unstack(); print('AJUSTEMENT\n',ap[ARMS].round(2))
cl=m[m.horizon.isin(L)].groupby(['role','periode','bras','fraction']).MARD.mean().unstack(); cl.round(4).to_csv(E/f'COURBE_APPRENTISSAGE_{w.upper()}.csv'); print('COURBE\n',cl.round(2))
C=[]
for part,x in d.groupby('partition'):
    rows_=[]
    for a,b in [('C+M','C'),('C+A','C'),('C+A_sansFC','C'),('O1','C'),('O2','C'),('O2','O1')]:
        for nom,hs in [('60-90-120',L)]+[(str(h),(h,)) for h in (30,60,90,120)]:
            err,day,gp={},{},0
            for pid,g in x.groupby('patient'):
                pa=g.pivot(index='t',columns='horizon',values='e_'+a).reindex(columns=H); pb=g.pivot(index='t',columns='horizon',values='e_'+b).reindex(columns=H); err[pid]=(pa.to_numpy(),pb.to_numpy()); day[pid]=(pa.index.to_numpy()+round(float(S[pid]['start_hour'])*60))//1440
                gp+=int(pa[list(hs)].mean().mean()<pb[list(hs)].mean().mean())
            M,_=boot(err,day); rows_.append(dict(partition=part,bras=a,reference=b,horizons=nom,patients_gagnants=gp,**resume(M,hs)))
    q=pd.DataFrame(rows_); k=q.horizons=='60-90-120'; q.loc[k,'p_holm']=holm(q.p[k]); C.append(q)
C=pd.concat(C); C.to_csv(E/f'CONTRASTES_{w.upper()}.csv',index=False); print(C[C.horizons.isin(['60-90-120','120'])].round(3).drop(columns=['MARD_bras','MARD_ref']).to_string())
delta=d.cible-d.ancre; F={'evenement':np.where(ev,'oui','non'),'hausse>3':np.where(delta>3,np.where(rep,'repas note','repas non note'),'pas de hausse'),'heure':np.array(['0-6','6-12','12-18','18-24'])[(hr//6).astype(int)],'regime':np.where(d.cible<3.9,'<3.9',np.where(d.cible>10,'>10','3.9-10'))}
o=[]
for n,v in F.items():
    g=d.assign(strate=v).groupby(['partition','horizon','strate','patient'])[['e_'+a for a in A]].mean().groupby(['partition','horizon','strate']).mean(); g.columns=A; g['n']=d.assign(strate=v).groupby(['partition','horizon','strate']).size(); g['critere']=n; o.append(g.reset_index())
o=pd.concat(o); o.round(4).to_csv(E/f'STRATES_{w.upper()}.csv',index=False); print(o[o.horizon.isin([60,120])].round(2).to_string())
