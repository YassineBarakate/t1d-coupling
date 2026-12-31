import acces, numpy as np, pandas as pd
r=pd.read_pickle(acces.OUT+r'\d1_patients.pkl'); g=r.groupby('s')
def show(t,c,f='median',m=1,n=3): print('\n--',t); print((g[c].agg(f)*m).round(n).to_string())
show('CGM (medianes ; %)',['cgm_couv','sat_bas','sat_haut','non_entier','lin_part','plat30'],m=100,n=2)
show('CGM autres',['pas_natif','trous15_j','trous_h_total','acf1_diff','d2_sur_d1'])
show('presence % med',[a+b for a in('basal','bolus','insulin','carbs') for b in('_nul','_zero','_pos')]+['bolus_nul_si_ins','carbs_nul_si_ins'],m=100,n=1)
show('jours (sommes)',['j_calend','j_cgm50','j_cgm70','j_cgm80','j_ins','j_b','j_bB','j_bBC','hausses','hausses_sans_c','h_jc','h_jc_sans','paires120','origines','origines_4'],'sum',n=0)
show('patients avec >0',['j_b','j_bB','j_bBC'],lambda x:(x>0).sum(),n=0)
s=g[['hausses','hausses_sans_c','h_jc','h_jc_sans']].sum(); print('\n-- % hausses sans glucides : toutes / jours avec glucides'); print(pd.DataFrame({'tout':s.hausses_sans_c/s.hausses*100,'jc':s.h_jc_sans/s.h_jc*100}).round(1).to_string())
show('insuline med',['poids','age','tdd','part_b','bol_j','bol_med','bol_petit'],n=2)
r['tdd_kg']=r.tdd/r.poids
for c in ('tdd','tdd_kg','part_b','poids'): print('\n',c); print(g[c].describe(percentiles=[.05,.5,.95]).round(2).to_string())
im=pd.DataFrame({'s':r.s,'tdd<5':r.tdd<5,'tdd>150':r.tdd>150,'kg<.2':r.tdd_kg<.2,'kg>2':r.tdd_kg>2,'pb<10%':r.part_b<.1,'pb>90%':r.part_b>.9,'sans_tdd':r.tdd.isna()}); print(im.groupby('s').sum().to_string())
show('basal med',['chgt_j','debits','repete24h','b_zero','cor0','cor30','cor60','cor120','corh0','corh30','corh60','corh120'],n=2)
print('\nchgt/j quantiles'); print(g.chgt_j.describe(percentiles=[.05,.25,.5,.75,.95]).round(1).to_string())
# doublons
E=pd.read_pickle(acces.OUT+r'\d1_empreintes.pkl'); L=np.array([len(e) for e in E]); h=np.concatenate(E); w=np.repeat(np.arange(len(E)),L); o=np.argsort(h,kind='stable'); h=h[o]; w=w[o]
from collections import Counter
c=Counter(); lim=np.flatnonzero(np.diff(h)!=0)+1
for k in np.split(w,lim) if len(h)<1 else (w[a:b] for a,b in zip(np.r_[0,lim],np.r_[lim,len(w)]) if b-a>1):
    k=sorted(set(k.tolist()))
    for a in range(len(k)):
        for b in range(a+1,len(k)): c[k[a],k[b]]+=1
print('\n-- doublons : patients sans empreinte',(L==0).sum(),'mediane',np.median(L),'paires partageant >=1:',len(c),'>=3:',sum(v>=3 for v in c.values()))
D=pd.DataFrame([(r.s[a],r.s[b],v,v/max(1,min(L[a],L[b])),a,b) for (a,b),v in c.items()],columns=['s1','s2','n','part','a','b']); D.to_pickle(acces.OUT+r'\doublons.pkl')
if len(D): print(D[D.n>=3].groupby(['s1','s2']).agg(paires=('n','size'),n_med=('n','median'),part_med=('part','median'),part_max=('part','max')).round(3).to_string()); print(D.groupby(['s1','s2']).size().to_string())
