import os
import zipfile,io,re,numpy as np,pandas as pd
R=os.path.join(os.environ['T1D_DONNEES'], 'archive_v5', 'T1D_V5_ADVANCED_COMPACT_EXTENDED', 'inputs')
z=zipfile.ZipFile(os.path.join(os.environ['T1D_DONNEES'], 'ManchesterCSCoordinatedDiabetesStudy-V1.0.4 (1).zip'))
root='sharpic-ManchesterCSCoordinatedDiabetesStudy-ea52718/'
txt=z.read(root+'README.md').decode('utf8','replace')
for l in txt.splitlines():
    if re.search(r'_ts|step_count|heart_rate|duration|15|offset|epoch|local|UTC|zone|fibre|prot_g|stress',l,re.I): print('README|',l[:400])
def rd(rel): return pd.read_csv(io.BytesIO(z.read(root+rel)),low_memory=False)
fmt='%d/%m/%Y %H:%M'
for p in ('PAT1','PAT2','PAT3','PAT4'):
    f={'g':rd(f'Glucose Data/UoMGlucose{p}.csv'),'u':rd(f'Insulin Data/Basal Data/UoMBasal{p}.csv'),'b':rd(f'Insulin Data/Bolus Data/UoMBolus{p}.csv'),'n':rd(f'Nutrition Data/UoMNutrition{p}.csv')}
    for d in f.values():
        c=[c for c in d if c.endswith('_ts')][0]; d['t']=pd.to_datetime(d[c].astype(str).str.strip(),format=fmt)
    start=max(d.t.min() for d in f.values()).ceil('5min')
    tr=np.load(f'{R}/train/{p}_clinical.npz'); n=len(tr['u']); 
    D=np.zeros(n); i=((f['n'].t-start).dt.total_seconds()/60).astype(int).to_numpy(); v=f['n'].carbs_g.to_numpy(float); k=(i>=0)&(i<n)&np.isfinite(v); np.add.at(D,i[k],v[k])
    print(p,'depart==start_hour',abs(start.hour+start.minute/60-float(tr['start_hour']))<1e-6,'repas TRAIN reproduits',np.allclose(D,tr['D']))
    a=rd(f'Activity Data/UoMActivity{p}.csv'); t=pd.to_datetime(a.activity_ts.str.strip(),format=fmt)
    off=(t-pd.to_datetime(a.start_time_s+a.start_time_offset_s,unit='s')).dt.total_seconds()/60
    utc=(t-pd.to_datetime(a.start_time_s,unit='s')).dt.total_seconds()/60
    print('  activite: ts-(debut+offset)',off.round().value_counts().head(4).to_dict(),' ts-debut',utc.round().value_counts().head(4).to_dict(),'offsets',a.start_time_offset_s.value_counts().to_dict(),'durees',a.duration_s.value_counts().head(3).to_dict(),'minute%15',(t.dt.minute%15).value_counts().to_dict())
    print('  types',a.activity_type.value_counts().to_dict()); print('  somme active_time par ts',a.groupby('activity_ts').active_time_s.sum().describe()[['mean','min','max']].to_dict())
    s=rd(f'Sleep Data/UoMsleep{p}.csv'); ts=pd.to_datetime(s.sleep_ts.str.strip(),format=fmt)
    print('  FC: plage relative (jours)',(ts.min()-start).days,(ts.max()-start).days,'HR>0',round(float((s.heart_rate>0).mean()),3),'pas>0',round(float((s.step_count>0).mean()),3),'pas croissants dans jour',s.step_count.gt(0).groupby(ts.dt.hour).mean().round(2).to_dict(),'min%5',(ts.dt.minute%5).unique())
    # decalage FC / pas d'activite (15 min), avant et apres changement d'heure
    st=a.assign(t=t).groupby('t').step_count.sum(); hr=s.assign(t=ts)[s.heart_rate>0].set_index('t').heart_rate
    for nm,lo,hi in (('avant 29/10','2000','2023-10-29'),('29/10-31/03','2023-10-29','2024-03-31'),('apres 31/03','2024-03-31','2100')):
        x=st[lo:hi]
        if len(x)<500: continue
        cc={}
        for h in (-120,-60,-30,-15,0,15,30,60,120):
            y=pd.concat([hr.reindex(x.index+pd.Timedelta(minutes=h+m)).reset_index(drop=True) for m in (0,5,10)],axis=1).mean(axis=1); m=y.notna()
            cc[h]=round(float(np.corrcoef(np.log1p(x.values[m]),y[m])[0,1]),3) if m.sum()>300 else None
        print('  corr pas/FC decalee',nm,cc)
