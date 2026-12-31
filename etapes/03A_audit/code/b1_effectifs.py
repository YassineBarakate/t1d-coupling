"""Passe 1 : effectifs, dates, taux de presence par (etude, patient). Aucune valeur de mesure."""
import acces, sys, time, pandas as pd, numpy as np, pyarrow as pa, pyarrow.compute as pc, pyarrow.parquet as pq
from concurrent.futures import ProcessPoolExecutor
COLS=[n for n,_ in acces.schema('train')]
AUTRES=[c for c in COLS if c not in('id','source_file','date')]
def bloc(a):
    quel,lo,hi=a; out=[]
    f=acces.fichier_train() if quel=='train' else None
    for g in range(lo,hi):
        t=f.read_row_group(g)
        d=pd.DataFrame({'s':t['source_file'].to_pandas(),'i':t['id'].to_pandas(),'d':t['date'].to_pandas()})
        for c in AUTRES: d[c]=np.asarray(pc.is_valid(t[c]))
        d['hors5']=(d.d.dt.minute%5!=0)|(d.d.dt.second!=0)
        d['ordre']=(d.d.diff()<pd.Timedelta(0))&(d.i==d.i.shift())&(d.s==d.s.shift())
        gb=d.groupby(['s','i'],observed=True)
        r=gb[AUTRES+['hors5','ordre']].sum(); r['n']=gb.size(); r['dmin']=gb.d.min(); r['dmax']=gb.d.max(); r['g']=g
        out.append(r.reset_index())
    return pd.concat(out)
if __name__=='__main__':
    t0=time.time(); N=acces.forme('train')['groupes']; W=6
    lots=[('train',k,min(k+12,N)) for k in range(0,N,12)]
    with ProcessPoolExecutor(W) as ex: r=pd.concat(ex.map(bloc,lots))
    agg={c:'sum' for c in AUTRES+['hors5','ordre','n']}|{'dmin':'min','dmax':'max','g':['min','max','nunique']}
    p=r.groupby(['s','i']).agg(agg); p.columns=[a if b in('sum','min','max') and a!='g' else f'{a}_{b}' for a,b in p.columns]
    p=p.reset_index(); p.to_pickle(acces.OUT+r'\passe1_train.pkl')
    t=acces.lire_test(['id','source_file','date'])
    d=pd.DataFrame({'s':t['source_file'].dictionary_encode().to_pandas(),'i':t['id'].dictionary_encode().to_pandas(),'d':t['date'].to_pandas()})
    gb=d.groupby(['s','i'],observed=True).d; q=gb.agg(['size','min','max']).reset_index(); q.columns=['s','i','n','dmin','dmax']
    q['s']=q.s.astype(str);q['i']=q.i.astype(str)
    q.to_pickle(acces.OUT+r'\passe1_test.pkl')
    print('s',round(time.time()-t0), 'train patients',len(p),'test patients',len(q))
    print('blocs contigus par patient', (p.g_nunique==p.g_max-p.g_min+1).mean(), 'hors grille 5min', int(p.hors5.sum()), 'desordre', int(p.ordre.sum()))
    e=p.groupby('s').agg(pat=('i','nunique'),lignes=('n','sum'),deb=('dmin','min'),fin=('dmax','max'))
    e['pat_jours']=(p.n/288).groupby(p.s).sum().round()
    e2=q.groupby('s').agg(pat_t=('i','nunique'),lignes_t=('n','sum'),deb_t=('dmin','min'),fin_t=('dmax','max'))
    print(e.join(e2,how='outer').to_string())
    pres=p.groupby('s')[AUTRES].sum().div(p.groupby('s').n.sum(),axis=0).mul(100).round(1)
    print(pres.T.to_string())
