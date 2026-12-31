"""D3 : zeros de remplissage, lissage par capteur, classes, doublons."""
import acces, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
P=pd.read_pickle(acces.OUT+r'\passe1_train.pkl')
def un(k):
    s,i=k; d=acces.patient(s,i,P); j=(d.date-d.date.iloc[0].normalize()).dt.days.to_numpy(); r=dict(s=s,i=i)
    I=d.insulin.to_numpy(); b=d.basal.to_numpy(); B=d.bolus.to_numpy(); C=d.carbs.to_numpy(); m=np.bincount(j)
    pl=np.bincount(j,weights=np.isfinite(I))>=.95*288
    r['jp']=pl.sum(); r['j_ins0']=(pl&(np.bincount(j,weights=np.nan_to_num(I))==0)).sum(); r['j_bol0']=(pl&(np.bincount(j,weights=np.nan_to_num(B)>0)==0)).sum(); r['j_glu0']=(pl&(np.bincount(j,weights=np.nan_to_num(C)>0)==0)).sum()
    z=np.diff(np.concatenate([[0],(b==0).astype(np.int8),[0]])); L=np.flatnonzero(z==-1)-np.flatnonzero(z==1); r['b0_lignes']=(b==0).sum(); r['b0_long6h']=L[L>=72].sum()
    x=np.isfinite(b); db=np.abs(np.diff(b))>1e-6; mn=d.date.dt.minute.to_numpy()[1:]; r['chgt_heure_pile']=(mn[db]<5).mean() if db.sum()>50 else np.nan
    r['pos_ensemble']=((B>0)&(C>0)).sum()/max(1,(C>0).sum()); h=d.date.dt.hour; r['c_nuit']=((h<5)&(C>0)).sum()/max(1,(C>0).sum())
    r['c_max']=np.nanmax(C) if np.isfinite(C).any() else np.nan; r['B_max']=np.nanmax(B) if np.isfinite(B).any() else np.nan
    r['c_gt200']=(C>200).sum(); r['B_gt30']=(B>30).sum(); r['b_gt1']=(b>1).sum()
    return r
if __name__=='__main__':
    q=pd.read_pickle(acces.OUT+r'\d1_patients.pkl'); m=pd.read_pickle(acces.OUT+r'\meta_train.pkl')
    with ProcessPoolExecutor(10) as ex: r=pd.DataFrame(list(ex.map(un,q[['s','i']].values.tolist(),chunksize=4)))
    r.to_pickle(acces.OUT+r'\d3_patients.pkl'); g=r.groupby('s')
    a=g[['jp','j_ins0','j_bol0','j_glu0','b0_lignes','b0_long6h','c_gt200','B_gt30','b_gt1']].sum(); 
    for c in('j_ins0','j_bol0','j_glu0'): a[c+'%']=(a[c]/a.jp*100).round(1)
    a['b0_long%']=(a.b0_long6h/a.b0_lignes*100).round(1); print(a.to_string()); print(g[['chgt_heure_pile','pos_ensemble','c_nuit','c_max','B_max']].median().round(3).to_string())
    # valeurs principales de metadonnees par patient (mode pondere par lignes)
    def mode(c): return m.groupby(['source_file','id',c]).n.sum().reset_index().sort_values('n').drop_duplicates(['source_file','id'],keep='last').set_index(['source_file','id'])[c]
    q=q.set_index(['s','i']); q.index.names=['source_file','id']
    for c in('insulin_delivery_modality','insulin_delivery_algorithm','cgm_device','insulin_delivery_device'): q[c]=mode(c)
    q.to_pickle(acces.OUT+r'\d3_table.pkl')
    print(q.groupby(['source_file','cgm_device']).agg(n=('acf1_diff','size'),acf=('acf1_diff','median'),d2d1=('d2_sur_d1','median'),nonent=('non_entier','median'),lin=('lin_part','median'),lin5=('lin_part',lambda x:(x>.05).sum())).round(3).to_string())
    q['cl_ded']=pd.cut(q.chgt_j,[-1,1,20,1e4],labels=['quasi constant <=1','2-20 chgt/j','>20 chgt/j'],right=True).astype(object).fillna('sans basal')
    print(q.groupby(['source_file','insulin_delivery_modality','cl_ded']).agg(n=('chgt_j','size'),rep=('repete24h','median'),debits=('debits','median')).round(2).to_string())
    D=pd.read_pickle(acces.OUT+r'\doublons.pkl'); D=D[D.n>=3]; t=pd.read_pickle(acces.OUT+r'\d1_patients.pkl')
    for _,x in D.iterrows():
        a_,b_=t.iloc[int(x.a)],t.iloc[int(x.b)]; pa=P[(P.s==a_.s)&(P.i==a_.i)].iloc[0]; pb=P[(P.s==b_.s)&(P.i==b_.i)].iloc[0]
        print('paire',x.s1,x.s2,'communes',x.n,'part',round(x.part,3),'dates chevauchent',pa.dmin<=pb.dmax and pb.dmin<=pa.dmax,'meme poids/age',a_.poids==b_.poids,a_.age==b_.age)
