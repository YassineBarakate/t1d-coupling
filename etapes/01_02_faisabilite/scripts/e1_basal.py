import os
import numpy as np
I=os.path.join(os.environ['T1D_DONNEES'], 'archive_v5', 'T1D_V5_ADVANCED_COMPACT_EXTENDED', 'inputs')
for p in ('PAT1','PAT2','PAT3','PAT4'):
    z=np.load(I+f'/train/{p}_clinical.npz'); u=z['u'].astype(float); B=z['B']; D=z['D']; n=len(u); d=np.abs(np.diff(u))>1e-9; y=z['y'].astype(float); y[~z['valid']]=np.nan
    j=n/1440; g=np.repeat(y,5)[:n]; g=np.r_[g,np.full(n-len(g),np.nan)]; k=np.isfinite(g)
    b=B>0; near=np.array([D[max(0,i-20):i+21].sum()>0 for i in np.flatnonzero(b)])
    print(p,'jours',round(j),'changements basal/j',round(d.sum()/j,1),'valeurs distinctes',len(np.unique(np.round(u,6))),'corr(basal,CGM)',round(np.corrcoef(u[k],g[k])[0,1],3),'fraction u=0',round((u==0).mean(),3),'bolus/j',round(b.sum()/j,1),'bolus sans glucides +-20min',round(1-near.mean(),2),'repas/j',round((D>0).sum()/j,1),'CGM moyen aux bolus sans repas',round(np.nanmean(g[np.flatnonzero(b)[~near]]),2) if (~near).any() else None,'CGM moyen',round(np.nanmean(y),2))
