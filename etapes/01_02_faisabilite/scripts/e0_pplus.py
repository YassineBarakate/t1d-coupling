import os
import pandas as pd
P=os.path.join(os.environ['T1D_DONNEES'], 'archive_v5', 'T1D_P5_IDENTIFIABILITE_DYNAMIQUE')+'\\'
s=pd.read_csv(P+'SELECTION_INTERNAL.csv',dtype={'patient':str}); q=pd.read_csv(P+'PARAMETER_ESTIMATES.csv',dtype={'patient':str})
for f in (2,3):
    for p in ('PAT1','PAT2','PAT3','PAT4'):
        x=s[(s.patient==p)&(s.fold==f)&(s.panel=='C')&s.arm.isin(['B0_LOCAL','B1_I0','B2_I0'])&s.guard].sort_values('long_mard').iloc[0]
        a,m=x.arm.split('_'); z=q[(q.patient==p)&(q.fold==f)&(q.panel=='C')&(q.arm==a)&(q['mode']==m)]
        print(f"| {'P1' if f==2 else 'P2'} (pli P5 {f}) | {p} | {x.arm} | "+' | '.join(f"{v:.6g}{' (borne)' if l or u else ''}" for v,l,u in zip(z.value,z.near_lower,z.near_upper))+' |')
