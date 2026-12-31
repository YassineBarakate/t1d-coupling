import os
import zipfile,io,numpy as np,pandas as pd
z=zipfile.ZipFile(os.path.join(os.environ['T1D_DONNEES'], 'ManchesterCSCoordinatedDiabetesStudy-V1.0.4 (1).zip'))
root='sharpic-ManchesterCSCoordinatedDiabetesStudy-ea52718/'; fmt='%d/%m/%Y %H:%M'
rd=lambda r: pd.read_csv(io.BytesIO(z.read(root+r)),low_memory=False)
for p in ('PAT1','PAT2','PAT3','PAT4'):
    a=rd(f'Activity Data/UoMActivity{p}.csv'); a['t']=pd.to_datetime(a.activity_ts.str.strip(),format=fmt)
    s=rd(f'Sleep Data/UoMsleep{p}.csv'); s['t']=pd.to_datetime(s.sleep_ts.str.strip(),format=fmt)
    g=pd.date_range(min(a.t.min(),s.t.min()).normalize(),max(a.t.max(),s.t.max()),freq='15min')
    st=np.log1p(a.groupby('t').step_count.sum()).reindex(g)
    hr=s[s.heart_rate>0].set_index('t').heart_rate.astype(float).resample('15min').mean().reindex(g)
    zz=s[s.step_count>0].set_index('t').step_count.astype(float).resample('15min').mean().reindex(g)
    def cc(sh,x=st,y=hr):
        q=y.shift(sh); m=x.notna()&q.notna(); return np.corrcoef(x[m],q[m])[0,1] if m.sum()>400 else -9
    N=96*30; c=np.array([cc(k) for k in range(-N,N+1)]); o=np.argsort(-c)[:4]
    print(p,'meilleurs decalages FC (h)',[((int(i)-N)/4,round(float(c[i]),3)) for i in o],'a zero',round(float(c[N]),3))
    print('   FC moyenne/heure fichier',s[s.heart_rate>0].groupby(s.t.dt.hour).heart_rate.mean().round(0).astype(int).tolist())
    print('   pas moyens/heure activite',a.groupby(a.t.dt.hour).step_count.mean().round(0).astype(int).tolist())
    print('   sommeil part sleep_level!=mode par heure',(s.sleep_level!=s.sleep_level.mode()[0]).groupby(s.t.dt.hour).mean().round(2).tolist(), 'niveaux',s.sleep_level.value_counts().to_dict())
    sl=rd(f'Sleep Data/UoM{p}sleeptime.csv'); h=pd.to_datetime(sl.start_date_ts.astype(str).str.strip(),dayfirst=True,format='mixed').dt.hour
    print('   coucher (heure mediane circulaire approx)',h.value_counts().head(4).to_dict())
    # structure periodique du fichier FC : l'ordre des lignes est-il chronologique ?
    print('   premier/dernier',s.t.iloc[0].strftime('%H:%M'),s.t.iloc[-1].strftime('%H:%M'),'autocorr FC lag 5min',round(s.heart_rate.where(s.heart_rate>0).autocorr(1),2),'lag 24h',round(s.heart_rate.where(s.heart_rate>0).autocorr(288),2))
