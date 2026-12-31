"""Livrables CSV et JSON. Aucun identifiant de patient dans les CSV."""
import os
import acces, json, numpy as np, pandas as pd
R=os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPE_3A'); O=acces.OUT
P=pd.read_pickle(O+r'\passe1_train.pkl'); T=pd.read_pickle(O+r'\passe1_test.pkl'); q=pd.read_pickle(O+r'\f_table.pkl'); m=pd.read_pickle(O+r'\meta_train.pkl'); d3=pd.read_pickle(O+r'\d3_patients.pkl')
g=q.groupby('s'); L=[]; g3=d3.groupby('s')
lst=lambda s,c:' ; '.join(f'{k} ({v})' for k,v in m[m.source_file==s].groupby(c).id.nunique().sort_values(ascending=False).items() if k!='?') or 'non renseigne'
for s in sorted(P.s.unique()):
    p=P[P.s==s]; t=T[T.s==s]; ag=m[m.source_file==s].groupby('id').age.median().dropna()
    r=dict(etude=s,role='RESERVEE (mesures non lues)' if s in acces.RESERVEES else 'EXCLUE (T1D-UOM)' if s in acces.EXCLUES else 'ouverte',licence='INCONNU',patients_train=len(p),patients_test=len(t),patients_communs=len(set(p.i)&set(t.i)),lignes_train=int(p.n.sum()),lignes_test=int(t.n.sum()),patients_jours_train=round(p.n.sum()/288),age_median=round(ag.median(),1) if len(ag) else '',age_min=ag.min() if len(ag) else '',age_max=ag.max() if len(ag) else '',traitement=lst(s,'insulin_delivery_modality'),algorithme=lst(s,'insulin_delivery_algorithm'),pompe=lst(s,'insulin_delivery_device'),capteur=lst(s,'cgm_device'))
    for c in('CGM','basal','bolus','insulin','carbs'): r[f'presence_{c}_pct']=round(100*p[c].sum()/p.n.sum(),1)
    if r['role']=='ouverte':
        x=g.get_group(s); y=g3.get_group(s); md=lambda c,k=1,n=2: '' if x[c].isna().all() else round(x[c].median()*k,n)
        r|=dict(pas_natif_min=md('pas_natif'),jours_CGM70=int(x.j_cgm70.sum()),trous_sup15min_par_jour=md('trous15_j'),CGM_inf40_pct=md('sat_bas',100),CGM_sup400_pct=md('sat_haut',100),CGM_non_entier_pct=md('non_entier',100,1),segments_lineaires_pct=md('lin_part',100,1),autocorr_variations_CGM=md('acf1_diff'),
          hausses_sans_glucides_pct=round(100*x.hausses_sans_c.sum()/x.hausses.sum(),1) if x.carbs_pos.max()>0 else 'non evaluable',hausses_sans_glucides_jours_notes_pct=round(100*x.h_jc_sans.sum()/x.h_jc.sum(),1) if x.h_jc.sum() else 'non evaluable',
          insuline_U_jour=md('tdd',1,1),part_basale_pct=md('part_b',100,0),bolus_par_jour=md('bol_j',1,0),bolus_inf_03U_pct=md('bol_petit',100,0),patients_part_basale_inf10=int((x.part_b<.1).sum()),patients_part_basale_sup90=int((x.part_b>.9).sum()),patients_dose_implausible=int(np.where(x.poids.notna(),~(x.tdd/(x.poids/2.20462)).between(.1,2),~x.tdd.between(5,150))[x.tdd.notna()].sum()),patients_sans_dose_calculable=int(x.tdd.isna().sum()),
          basal_changements_jour=md('chgt_j',1,1),basal_repete_24h_pct=md('repete24h',100,0),**{f'corr_CGM_basal_{h}min':md(f'cor{h}') for h in(0,30,60,120)},jours_insuline_zero_pct=round(100*y.j_ins0.sum()/y.jp.sum(),1),jours_sans_glucides_pct=round(100*y.j_glu0.sum()/y.jp.sum(),1) if x.carbs_pos.max()>0 else 'non evaluable',patients_eligibles=int(x.elig.sum()))
    L.append(r)
pd.DataFrame(L).to_csv(R+r'\ETUDES.csv',index=False,encoding='utf-8-sig')
# compatibilite
C=[('CGM','CGM','mg/dL [DEDUIT des valeurs 39-401]','mmol/L','diviser par 18,0156 ; censurer <=40 et >=400 mg/dL avant conversion'),('basal','basal','U par pas de 5 min [DEDUIT : insulin = basal + bolus et sommes journalieres]','U/min','diviser par 5, constant sur les 5 minutes'),('bolus','bolus','U par pas de 5 min','U','aucune ; impulsion placee dans le pas (minute exacte inconnue)'),('glucides','carbs','g par pas de 5 min [DEDUIT]','g','aucune ; impulsion placee dans le pas (minute exacte inconnue)'),('insuline totale','insulin','U par pas de 5 min','non utilisee','controle : basal + bolus'),('poids','weight','livres [DEDUIT : mediane 142 a 177 chez les etudes d\'adultes]','kg','diviser par 2,20462 ; absent des equations, requis seulement par la regle v3_core.py:82')]
A=[dict(section='entree',nom=a,colonne=b,unite_source=c,unite_modele=d,conversion=e) for a,b,c,d,e in C]
for (s,c),x in q.groupby(['s','classe']): A.append(dict(section='effectifs',nom=s,classe=c,origine_classe='lue' if c!='inconnu' else 'non renseignee',patients=len(x),patients_quatre_entrees=int((x.j_bBC>0).sum()),patients_quatre_entrees_14_jours=int((x.j_bBC>=14).sum()),patients_eligibles=int(x.elig.sum()),note=''))
for s in acces.RESERVEES+acces.EXCLUES:
    p=P[P.s==s]; mm=m[m.source_file==s].groupby('id').insulin_delivery_modality.agg(lambda v:v.mode()[0])
    for c,ids in mm.groupby(mm): x=p[p.i.isin(ids.index)]; A.append(dict(section='effectifs',nom=s,classe={'AID':'pompe automatique','SAP':'basal programme','MDI':'injections'}.get(c,'inconnu'),origine_classe='lue',patients=len(x),patients_quatre_entrees=int((x[['CGM','basal','bolus','carbs']]>0).all(axis=1).sum()),note='presence de valeurs non nulles seulement ; mesures non lues'))
A=pd.DataFrame(A); A.to_csv(R+r'\COMPATIBILITE_MODELE.csv',index=False,encoding='utf-8-sig'); print(A[A.section=='effectifs'].drop(columns=['section','colonne','unite_source','unite_modele','conversion']).to_string(index=False))
# decoupage
ids=lambda x:{s:sorted(v.i.tolist()) for s,v in x.groupby('s')}; tr=q[q.part=='TRAIN']; va=q[q.part=='VALIDATION']
assert not set(zip(tr.s,tr.i))&set(zip(va.s,va.i)); assert not set(zip(va.s,va.i))&set(zip(T.s,T.i))
crit=json.load(open(O+r'\CRITERES_AVANT_PERFORMANCE.json',encoding='utf-8'))
J=dict(statut='NON VERROUILLE',avertissement='Contient des identifiants de patients pseudonymes : ne pas diffuser.',cle='(source_file, id) ; id seul n\'est pas unique',graine=20261222,sources={'train.parquet':'67175CEDF9A441CD8C50F6699E24E3D32C805DE392F216071693A964E9A1111A','test.parquet':'8B53E305B9B85EFE5DC2F3FEA8E24891D3BFE82AFD75F64D76520D6F86B603E5'},regles=crit,tirage='15 % par strate etude x traitement x age (<18, >=18), parmi les patients eligibles absents de test.parquet ; aucune validation dans une strate de moins de 5 patients',test_externe=list(acces.RESERVEES),exclue=list(acces.EXCLUES),
 test_officiel='test.parquet scelle, hors T1D-UOM et etudes reservees',proposition_patients_communs='les garder dans TRAIN, jamais en VALIDATION, retirer leurs dernieres 24 h de TRAIN, et rapporter TEST separement pour patients connus et nouveaux',
 effectifs={k:{s:int(n) for s,n in x.groupby('s').size().items()} for k,x in(('TRAIN',tr),('VALIDATION',va))},patients_TRAIN_communs_avec_test=ids(tr[tr.commun]),TRAIN=ids(tr),VALIDATION=ids(va))
json.dump(J,open(R+r'\DECOUPAGE_PROPOSE.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
v=tr.origines_4//6
for c in(1000,2000): w=np.minimum(v,c); print('plafond',c,int(w.sum()),'part Loop',round(w[tr.s=='Loop'].sum()/w.sum(),3))
print('train',len(tr),'val',len(va),'communs',int(tr.commun.sum()),'poids absents',tr.poids.isna().groupby(tr.s).sum().to_dict(),'val',va.poids.isna().groupby(va.s).sum().to_dict())
print('grille TRAIN Go 5 canaux',tr.grille.sum()*20/1e9)
x=q[q.elig]; print('jours valides % Loop',x[x.s=='Loop'].j_bBC.sum()/x.j_bBC.sum())
