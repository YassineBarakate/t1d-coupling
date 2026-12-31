import os
import pandas as pd, numpy as np
R=os.path.join(os.environ['T1D_DONNEES'], 'archive_v5')
P=R+'\\T1D_P5_IDENTIFIABILITE_DYNAMIQUE\\'
q=pd.read_csv(P+'PARAMETER_ESTIMATES.csv',dtype={'patient':str}); print(q.groupby(['panel','fold','arm','mode']).size().to_string())
s=pd.read_csv(P+'SELECTION_INTERNAL.csv',dtype={'patient':str}); print(list(s.columns))
s=s[s.arm.isin(['B0_LOCAL','B1_I0','B2_I0'])&s.panel.isin(['C','D'])]
print(s[['patient','panel','fold','arm','guard','long_mard']].to_string())
c=pd.read_csv(P+'CHRONOLOGY_ABSOLUTE.csv',dtype={'patient':str}); print(c[c.panel!='C_24H'][['patient','panel','fold','fit_end_min','internal_first','internal_last','diagnostic_first','diagnostic_last']].to_string())
for pid in ['PAT1','PAT2','PAT3','PAT4']:
    for k in ['train','evaluation']:
        for f in ['support','clinical']:
            z=np.load(rf'{R}\T1D_V5_ADVANCED_COMPACT_EXTENDED\inputs\{k}\{pid}_{f}.npz',allow_pickle=False)
            print(pid,k,f,{n:z[n].shape for n in z.files})
    z=np.load(rf'{R}\T1D_V5_ADVANCED_COMPACT_EXTENDED\inputs\train\{pid}_support.npz'); t=z['t']
    print(pid,'c60,c80',t[len(t)*60//100],t[len(t)*80//100],'dernier',t[-1])
