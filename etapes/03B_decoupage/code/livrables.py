"""Livrables qui ne dependent pas de VALIDATION : PARAMETRES_POPULATION.csv."""
from commun import *
p=verifier('PARAMETRES_POPULATION_LOCK'); L=[]
U={'kappa_I':'1/(U/min) par mmol/L','kappa_M':'mmol/L par (g/min)','Gref':'mmol/L','SG':'1/min','TDD_reference':'U/jour'}
S_={'kappa_I':'sensibilite a l insuline','kappa_M':'effet des glucides','Gref':'glycemie de base','SG':'efficacite du glucose','TDD_reference':'dose quotidienne de reference (mediane de TRAIN hors DEV)'}
for k in ('kappa_I','kappa_M','Gref','SG','TDD_reference'):
    b=p['bornes'].get(k); L.append(dict(parametre=k,valeur=p[k],unite=U[k],sens=S_[k],borne_basse=b[0] if b else '',borne_haute=b[1] if b else '',a_la_borne=k in p['a_la_borne'],
      estimation='objectif I0 de P5 (least_squares, Huber 0,15 sur erreur relative, 7 horizons, 3 departs)' if b else 'mediane par patient puis entre patients',
      partition='TRAIN hors DEV',patients=p['patients'],origines=p['n_origines']))
L.append(dict(parametre='kappa_I par patient',valeur='kappa_I x (TDD_reference / TDD passee)',unite='idem kappa_I',sens='adaptation individuelle causale',borne_basse=.25,borne_haute=4.,a_la_borne=False,
  estimation='rapport borne ; kappa_M reste commun',partition='TRAIN hors DEV',patients=p['patients'],origines=p['n_origines']))
for n,v in (('MARD_prior_ajustement',p['MARD_ajustement_prior']),('MARD_persistance_ajustement',p['MARD_ajustement_persistance'])):
    for h,x in zip(H,v): L.append(dict(parametre=f'{n}_{h}min',valeur=x,unite='%',sens='controle de l ajustement du prior seul',borne_basse='',borne_haute='',a_la_borne=False,estimation='MARD moyenne par patient',partition='TRAIN hors DEV (origines d ajustement)',patients=p['patients'],origines=p['n_origines']))
pd.DataFrame(L).to_csv(O/'PARAMETRES_POPULATION.csv',index=False,encoding='utf-8-sig'); print(pd.DataFrame(L).head(6).to_string(index=False))
print('part des origines dont le rapport TDD est a la borne :',round(100*p['rapport_TDD_part_bornee'],2),'%')
