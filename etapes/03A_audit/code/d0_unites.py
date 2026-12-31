"""D0 : unites et encodage, au plus 12 patients par etude tires avec graine fixe. Agregats seulement."""
import acces, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
P=pd.read_pickle(acces.OUT+r'\passe1_train.pkl')
def un(k):
    s,i=k; d=acces.patient(s,i,P); dt=d.date.diff().dt.total_seconds()/60
    r=dict(s=s,pas_med=dt.median(),pas5=(dt==5).mean()*100,dup=int((dt==0).sum()),cgm_med=d.CGM.median(),cgm_min=d.CGM.min(),cgm_max=d.CGM.max(),cgm_entier=(d.CGM.dropna()%1==0).mean()*100)
    for c in ('basal','bolus','insulin','carbs'):
        v=d[c]; nz=v[v>0]; r|={c+'_nul':v.isna().mean()*100,c+'_zero':(v==0).mean()*100,c+'_pos':(v>0).mean()*100,c+'_neg':int((v<0).sum()),c+'_med+':nz.median(),c+'_p99+':nz.quantile(.99) if len(nz) else np.nan}
        j=d.date.dt.floor('D').nunique(); r[c+'_somme_j']=v.sum()/j
    e=(d.insulin-d.basal.fillna(0)-d.bolus.fillna(0)).abs(); ok=d.insulin.notna(); r['ins=b+B']=(e[ok]<1e-6).mean()*100 if ok.any() else np.nan
    b=d.basal.dropna(); r['basal_lignes_entre_chgt']=len(b)/max(1,int((b.diff().abs()>1e-9).sum()))
    r['trou_cgm_ligne_absente']=(dt>5.01).sum()
    return r
if __name__=='__main__':
    for x in ('PEDAP','OhioT1DM','T1D-UOM'):
        try: acces.patient(x,P[P.s==x].i.iloc[0],P); raise SystemExit('FAIL '+x)
        except acces.EtudeFermee: pass
    print('fermeture etudes reservees/exclues : PASS')
    K=P[~P.s.isin(acces.RESERVEES+acces.EXCLUES)].groupby('s',group_keys=False).apply(lambda g:g.sample(min(12,len(g)),random_state=20261222),include_groups=True)[['s','i']].values.tolist()
    with ProcessPoolExecutor(6) as ex: r=pd.DataFrame(list(ex.map(un,K,chunksize=4)))
    print(r.groupby('s').median().T.round(3).to_string())
