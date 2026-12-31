"""B et C : decoupage officiel + metadonnees de traitement (aucune mesure)."""
import acces, pandas as pd, numpy as np
from concurrent.futures import ProcessPoolExecutor
M=['insulin_delivery_modality','insulin_delivery_algorithm','insulin_delivery_device','cgm_device','treatment_group','insulin_type_basal','insulin_type_bolus','is_test','subject_split_across_traintest','is_pregnant','age']
def bloc(a):
    f=acces.fichier_train(); o=[]
    for g in range(*a):
        t=f.read_row_group(g,columns=['source_file','id']+M).to_pandas()
        o.append(t.fillna({c:'?' for c in M if t[c].dtype==object}).groupby(['source_file','id']+M,dropna=False).size().reset_index(name='n'))
    return pd.concat(o)
if __name__=='__main__':
    N=acces.forme('train')['groupes']
    with ProcessPoolExecutor(6) as ex: r=pd.concat(ex.map(bloc,[(k,min(k+12,N)) for k in range(0,N,12)]))
    r=r.groupby(['source_file','id']+M,dropna=False).n.sum().reset_index(); r.to_pickle(acces.OUT+r'\meta_train.pkl')
    p=pd.read_pickle(acces.OUT+r'\passe1_train.pkl'); q=pd.read_pickle(acces.OUT+r'\passe1_test.pkl')
    x=p[['s','i','n','dmin','dmax']].merge(q,on=['s','i'],suffixes=('','_t'))
    print('== B. communs (etude,id):',len(x),' id communs toutes etudes:',len(set(p.i)&set(q.i)),' id dans plusieurs etudes (train):',int((p.groupby('i').s.nunique()>1).sum()))
    x['chev']=(x.dmin<=x.dmax_t)&(x.dmin_t<=x.dmax); x['apres']=x.dmin_t>x.dmax; x['avant']=x.dmax_t<x.dmin
    x['ecart_h']=(x.dmin_t-x.dmax).dt.total_seconds()/3600; x['part']=x.n_t/(x.n+x.n_t)
    b=pd.DataFrame({'train':p.groupby('s').size(),'test':q.groupby('s').size(),'communs':x.groupby('s').size(),'chevauchent':x.groupby('s').chev.sum(),'test_apres':x.groupby('s').apres.sum(),'test_avant':x.groupby('s').avant.sum(),'ecart_h_med':x.groupby('s').ecart_h.median(),'part_test_med':x.groupby('s').part.median()}).fillna(0)
    b['test_seul']=b.test-b.communs; print(b.round(2).to_string())
    print('drapeaux train', r.groupby(['is_test','subject_split_across_traintest']).agg(n=('n','sum'),pat=('id','nunique')).to_string())
    dr=set(map(tuple,r[r.subject_split_across_traintest==True][['source_file','id']].values)); cm=set(map(tuple,x[['s','i']].values)); print('drapeau split == communs', dr==cm, len(dr),len(cm))
    for c in M[:7]:
        print('\n==',c); print(r.groupby(['source_file',c]).id.nunique().reset_index(name='pat').to_string(index=False,max_colwidth=70) if r[c].nunique()<90 else r.groupby('source_file')[c].nunique())
    a=r.groupby(['source_file','id']).age.median().groupby('source_file').describe()[['count','min','50%','max']]; print('\nage'); print(a.round(1).to_string())
