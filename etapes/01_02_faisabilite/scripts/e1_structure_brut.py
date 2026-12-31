import os
import zipfile,io,pandas as pd,re
z=zipfile.ZipFile(os.path.join(os.environ['T1D_DONNEES'], 'ManchesterCSCoordinatedDiabetesStudy-V1.0.4 (1).zip'))
ns=[n for n in z.namelist() if any(p in n for p in ('PAT1','PAT2','PAT3','PAT4'))]
print('\n'.join(ns)); print([n for n in z.namelist() if n.lower().endswith(('.md','.txt','.pdf'))])
for n in ns:
    if n.endswith('.csv') and ('Activity' in n or 'Sleep' in n or 'Nutrition' in n):
        d=pd.read_csv(io.BytesIO(z.read(n)),low_memory=False)
        print('\n',n,len(d)); print({c:(str(d[c].dtype),int(d[c].notna().sum())) for c in d.columns})
        ts=[c for c in d if c.endswith('_ts')][0]
        t=pd.to_datetime(d[ts],dayfirst=True,errors='coerce',format='mixed'); dt=t.sort_values().diff().dt.total_seconds()/60
        print('ts forme',re.sub(r'\d','9',str(d[ts].iloc[0])),'NaT',int(t.isna().sum()),'ecarts min q',dt.quantile([.05,.25,.5,.75,.95]).round(2).tolist(),'monotone',bool(t.is_monotonic_increasing),'doublons',int(t.duplicated().sum()))
        for c in ('duration_s','step_count','heart_rate'):
            if c in d:
                v=pd.to_numeric(d[c],errors='coerce'); print('  ',c,'quantiles agreges',v.quantile([.05,.5,.95]).round(1).tolist())
