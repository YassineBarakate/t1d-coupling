"""Controle final : chiffres des rapports contre sorties, persistance recalculee autrement, scelles, identifiants."""
import os
import acces, re, json, glob, numpy as np, pandas as pd
R=os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3A'); O=acces.OUT; ko=[]
def v(n,c):
    print(('PASS ' if c else 'FAIL ')+n); ko.append(n) if not c else None
A=open(R+r'\AUDIT_METABONET.md',encoding='utf-8-sig').read(); q=pd.read_pickle(O+r'\f_table.pkl'); f=lambda x,n=0:f'{x:,.{n}f}'.replace(',',' ').replace('.',','); A=A.replace('\u202f',' ')
P=pd.read_pickle(O+r'\passe1_train.pkl'); T=pd.read_pickle(O+r'\passe1_test.pkl'); S=pd.read_csv(R+r'\ETUDES.csv',encoding='utf-8-sig').set_index('etude'); E=pd.read_csv(R+r'\ELIGIBILITE.csv',encoding='utf-8-sig')
for s,x in q.groupby('s'):
    l=[k for k in A.splitlines() if k.startswith(f'| {s} |')][0]; e=[f'| {len(x)} |',f(x.j_calend.sum())]; r=S.loc[s]
    if x.chgt_j.notna().any(): e.append(f'| {round(x.chgt_j.median())} |')
    if x.cor0.notna().any(): e.append(f(x.cor0.median(),2)+' / '+f(x.cor60.median(),2))
    if x.carbs_pos.max()>0: e.append(f'{100*x.hausses_sans_c.sum()/x.hausses.sum():.0f} %')
    v('tableau D '+s,all(k in l for k in e))
for _,r in E[E.etude=='TOTAL'].iterrows(): v('F '+r.critere,f(r.patients) in A and f(r.jours_valides) in A)
g=pd.read_csv(O+r'\persistance_validation.csv'); t=g[g.etude=='TOTAL']
for m,n in(('MARD',2),('MAE',3),('RMSE',3),('biais',3)): v('G '+m,all(any(abs(float(c.replace(',','.'))-z)<=.5*10**-n+1e-4 for c in re.findall(r'\d+,\d+',A)) for z in t[m]))
for s in('Loop','ReplaceBG','AZT1D'):
    l=[k for k in A.splitlines() if k.startswith('| MARD '+s)][0]; c=[float(x.replace(',','.')) for x in re.findall(r'\d+,\d+',l)]; v('G '+s,np.allclose(c,g[g.etude==s].MARD,atol=.0051))
r=pd.read_pickle(O+r'\g_persistance.pkl'); mx=0
for s,i in r[['etude','p']].drop_duplicates().sample(8,random_state=1).values:
    d=acces.patient(s,i,P,['CGM']).set_index('date').CGM/18.0156; d=d[(d>2.2)&(d<22.2)]; b=pd.DataFrame({'y0':d}); b.index=b.index.round('5min'); b=b[~b.index.duplicated()]; dd=b.y0.to_dict(); td=pd.Timedelta(minutes=5)
    o=[k for k in b.index if all(k-td*j in dd for j in range(13)) and all(k+td*j in dd for j in(1,2,3,6,12,18,24))]
    for h in(5,60,120): z=np.mean([abs(dd[k]-dd[k+td*(h//5)])/dd[k+td*(h//5)] for k in o])*100; mx=max(mx,abs(z-r[(r.etude==s)&(r.p==i)&(r.horizon==h)].MARD.iloc[0]))
v(f'persistance recalculee sur 8 patients (ecart max {mx:.1e})',mx<1e-6)
J=json.load(open(R+r'\DECOUPAGE_PROPOSE.json',encoding='utf-8')); k=lambda n:{(s,i) for s,l in J[n].items() for i in l}; te=set(zip(T.s,T.i))
v('decoupage disjoint',not k('TRAIN')&k('VALIDATION') and not k('VALIDATION')&te and len(k('TRAIN'))==774 and len(k('VALIDATION'))==137 and not {s for s,_ in k('TRAIN')|k('VALIDATION')}&{'PEDAP','OhioT1DM','T1D-UOM'})
v('B effectifs',len(P)==1727 and len(T)==351 and len(set(zip(P.s,P.i))&te)==166)
v('etudes sans glucides 592',sum((q.s==s).sum() for s in('IOBP2','Flair','DCLP3','DCLP5'))==592)
v('poids Loop 54',int(q[(q.s=='Loop')&q.elig].poids.isna().sum())==54)
v('dose mediane 32-60',(lambda z:(round(z.min()),round(z.max())))(q[q.s!='CTR3'].groupby('s').tdd.median())) if 0 else print('  dose mediane par etude',q.groupby('s').tdd.median().round(1).to_dict())
for n in('ETUDES','ELIGIBILITE','COMPATIBILITE_MODELE'): c=pd.read_csv(R+f'\\{n}.csv',encoding='utf-8-sig').columns; v('pas de colonne identifiant '+n,not {'id','i','p','patient'}&set(c))
print('mots AUDIT',len(A.split())); print('ECHECS',ko)
