"""F : eligibilite et VALIDATION. Criteres ecrits avant tout calcul de performance."""
import os
import acces, json, datetime, numpy as np, pandas as pd
R=os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3A'); G=20261222
regles=dict(statut='PROPOSE, NON VERROUILLE',ecrit_le=datetime.datetime.now().isoformat(timespec='seconds'),avant_toute_performance=True,
 jour_valide='CGM >= 70 % des pas, basal renseigne >= 80 %, au moins un bolus > 0 et un apport de glucides > 0',
 criteres=['C1 quatre entrees separees : au moins 1 jour valide','C2 basal delivre par pompe : injections exclues','C3 CGM natif 5 min non interpole : part de segments lineaires <= 5 %','C4 au moins 14 jours valides (meme duree minimale que v3_core.py:90)','C5 insuline plausible : dose totale mediane 0,1 a 2 U/kg/j (poids en livres / 2,20462 ; 5 a 150 U/j si poids absent) et part basale 10 a 90 %','C6 doublons : un seul patient par paire, celui qui a le plus de jours valides'])
json.dump(regles,open(acces.OUT+r'\CRITERES_AVANT_PERFORMANCE.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
q=pd.read_pickle(acces.OUT+r'\d3_table.pkl'); n0=pd.read_pickle(acces.OUT+r'\d1_patients.pkl'); q=q.reset_index().rename(columns={'source_file':'s','id':'i'}); assert (q.i.values==n0.i.values).all()
P=pd.read_pickle(acces.OUT+r'\passe1_train.pkl'); T=pd.read_pickle(acces.OUT+r'\passe1_test.pkl'); cm=set(zip(T.s,T.i)); q['commun']=[(a,b) in cm for a,b in zip(q.s,q.i)]
mod=q.insulin_delivery_modality; q['classe']=np.where(mod=='AID','pompe automatique',np.where(mod=='SAP','basal programme',np.where(mod=='MDI','injections','inconnu')))
kg=q.poids/2.20462; tk=q.tdd/kg
c1=q.j_bBC>0; c2=mod!='MDI'; c3=(q.lin_part<=.05)&(q.pas_natif==5); c4=q.j_bBC>=14
c5=np.where(kg.notna(),tk.between(.1,2),q.tdd.between(5,150))&q.part_b.between(.1,.9)
D=pd.read_pickle(acces.OUT+r'\doublons.pkl'); D=D[D.n>=3]; c6=np.ones(len(q),bool)
for _,x in D.iterrows(): a,b=int(x.a),int(x.b); c6[a if q.j_bBC[a]<q.j_bBC[b] else b]=False
m=np.ones(len(q),bool); L=[]
def note(nom,m):
    for s,g in list(q[m].groupby('s'))+[('TOTAL',q[m])]: L.append(dict(critere=nom,etude=s,patients=len(g),jours_calendaires=int(g.j_calend.sum()),jours_CGM70=int(g.j_cgm70.sum()),jours_valides=int(g.j_bBC.sum()),communs_avec_test=int(g.commun.sum())))
note('C0 etudes ouvertes',m)
for nom,c in (('C1 quatre entrees',c1),('C2 pompe',c2),('C3 CGM non interpole',c3),('C4 >=14 jours valides',c4),('C5 insuline plausible',c5),('C6 sans doublon',c6)): m=m&np.asarray(c); note(nom,m)
E=pd.DataFrame(L); q['elig']=m
print(E[E.etude=='TOTAL'].to_string(index=False)); print(E[E.critere.str.startswith('C6')].to_string(index=False)); print('perdus par C5',int((c1&c2&c3&c4&~c5).sum()))
q['ages']=np.where(q.age<18,'<18','>=18'); e=q[q.elig]; pool=e[~e.commun]; rng=np.random.default_rng(G); val=[]
for k,g in pool.groupby(['s','classe','ages']):
    n=len(e[(e.s==k[0])&(e.classe==k[1])&(e.ages==k[2])]); nv=min(len(g),max(1,round(.15*n))) if n>=5 else 0
    val+=list(rng.permutation(g.sort_values('i').index.to_numpy())[:nv])
q['part']=np.where(~q.elig,'EXCLU',np.where(q.index.isin(val),'VALIDATION','TRAIN')); assert not (q.commun&(q.part=='VALIDATION')).any()
E.to_csv(R+r'\ELIGIBILITE.csv',index=False,encoding='utf-8-sig'); q.to_pickle(acces.OUT+r'\f_table.pkl')
print(q[q.elig].groupby(['s','classe','ages','part']).agg(pat=('i','size'),jours=('j_bBC','sum'),comm=('commun','sum')).to_string())
print(q[q.elig].groupby('part')[['origines','origines_4','j_bBC','grille']].sum().to_string())
v=q[(q.part=='TRAIN')].origines_4; print('train origines 1/30min plafonnees',{c:int(np.minimum(v//6,c).sum()) for c in(500,1000,2000,4000)},'part Loop',round(q[(q.part=='TRAIN')&(q.s=='Loop')].origines_4.sum()/v.sum(),3))
print('variante >=28 jours',int((m&(q.j_bBC>=28)).sum()))
print('E4: jours valides>0 par etude/classe'); print(q.groupby(['s','classe']).agg(pat=('i','size'),q4=('j_bBC',lambda x:(x>0).sum()),q4_14=('j_bBC',lambda x:(x>=14).sum()),elig=('elig','sum')).to_string())
sp=e.poids.notna().groupby(e.s).agg(['size','sum']); print('poids present',sp.to_string())
