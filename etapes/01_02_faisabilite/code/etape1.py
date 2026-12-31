"""Etape 1. python etape1.py verrou | grille | plis | select"""
import os,sys
os.environ.setdefault('OMP_NUM_THREADS','2'); os.environ.setdefault('LOKY_MAX_CPU_COUNT','10')
import json,datetime as dt,warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
from joblib import Parallel,delayed
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from donnees import *; import variables as V
E=O/'etape1'; CFG={'A':dict(learning_rate=.05,max_iter=300,max_leaf_nodes=15,min_samples_leaf=40,l2_regularization=1.),'B':dict(learning_rate=.05,max_iter=150,max_leaf_nodes=7,min_samples_leaf=100,l2_regularization=1.),'C':dict(learning_rate=.03,max_iter=300,max_leaf_nodes=31,min_samples_leaf=60,l2_regularization=1.)}
PROTO=dict(etape=1,date=None,patients=P,horizons=H,bras={'C':'CGM, bolus, glucides, basal, cascade, heure, passes','C+M':'C + proteines, graisses, fibres passees','C+A':'C + FC, pas, kcal, minutes de marche passes','C+A_sansFC':'C+A sans FC (variante ajoutee)','O1':'C + bolus, glucides, basal de (t,t+h]','O2':'O1 + macros et activite passees et de (t,t+h], sans FC'},
 modele='sklearn HistGradientBoostingRegressor(absolute_error), cible y(t+h)-y(t), poids 1/y, par patient et horizon, sans arret precoce, random_state 149',
 grille=CFG,choix_config='une seule configuration pour tous les bras : MARD longue 60/90/120 minimale, moyenne des 6 bras, 4 patients, plis P1 et P2',
 courbe='fractions 25, 50, 100 % : partie la plus recente du bloc d ajustement',partitions='P1, P2 (design.py) ; SELECT ouvert une fois apres CHOIX_ETAPE1.json ; TEST et CAL fermes',
 fc='Le fichier de FC (Sleep Data) n a ni rythme jour/nuit ni correlation avec les pas : horloge non credible. C+A est execute comme demande mais son resultat n est interpretable que si C+A_sansFC le confirme. O2 n utilise pas la FC.',
 activite='un intervalle est compte a sa minute de fin ; intervalles futurs comptes s ils finissent dans (t,t+h] (le premier peut avoir commence avant t)',
 contrastes=[['C+M','C'],['C+A','C'],['C+A_sansFC','C'],['O1','C'],['O2','C'],['O2','O1']],statistique='MARD longue 60/90/120, macro patients, bootstrap par jours calendaires, 2000 tirages, IC95, Holm sur les 6 contrastes de SELECT',
 lecture=dict(seuil_120='O2 > 12 % a 120 min : seuil non soutenu pour ces donnees et ce modele, pas une limite absolue',levier='O1 meilleur que C d au moins 5 % relatif (MARD longue, SELECT) : evenements futurs = levier a etudier ; sinon apport faible pour ce modele'),
 strates=dict(evenement='bolus ou glucides > 0 dans (t,t+h]',hausse='y(t+h)-y(t) > 3 mmol/L, repas note ou non dans (t-60,t+h]',heure='0-6,6-12,12-18,18-24',regime='cible <3.9, 3.9-10, >10 mmol/L'),
 reserve='heures de reception inconnues : retrospectif, evenements supposes connus a leur heure enregistree (STOP_CAUSAL)')
FILES=('donnees.py','variables.py','etape1.py','v3_core.py')
def verrou():
    f=E/'PROTOCOLE_ETAPE_1_LOCK.json'; assert not f.exists(); q=dict(PROTO,date=dt.datetime.now().isoformat(timespec='seconds'),code_sha256={n:sha(O/'code'/n) for n in FILES},tests_sha256=sha(E/'TESTS.json'))
    f.write_text(json.dumps(q,ensure_ascii=False,indent=1),encoding='utf-8'); (E/'PROTOCOLE_ETAPE_1_LOCK.sha256').write_text(sha(f)); print(sha(f))
def verifier():
    q=json.loads((E/'PROTOCOLE_ETAPE_1_LOCK.json').read_text(encoding='utf-8')); assert sha(E/'PROTOCOLE_ETAPE_1_LOCK.json')==(E/'PROTOCOLE_ETAPE_1_LOCK.sha256').read_text()
    for n,h in q['code_sha256'].items(): assert sha(O/'code'/n)==h,n
def job(pid,per,h,cfgs,fracs,part):
    p,s=load(pid,part); fit,val=rows(s,per); t=s['t']; k=h//5-1; ok=s['mask'][:,k]; y=s['y'][:,k].astype(float); a=s['anchor'].astype(float); out=[]
    for arm in V.ARMS:
        X=V.build(p,t,h,arm)[0]
        for c in cfgs:
            for fr in fracs:
                q=fit[int(len(fit)*(1-fr)):]; q=q[ok[q]]; v=val[ok[val]]
                m=HGB(loss='absolute_error',early_stopping=False,random_state=149,**CFG[c]).fit(X[q],(y-a)[q],sample_weight=1/y[q])
                for nm,r in (('ajustement',q),('evaluation',v)): out.append(dict(pid=pid,per=per,h=h,arm=arm,cfg=c,frac=fr,role=nm,t=t[r],y=y[r],anchor=a[r],pred=a[r]+m.predict(X[r])))
    return out
def run(jobs,part): 
    return [x for r in Parallel(n_jobs=10)(delayed(job)(*j,part) for j in jobs) for x in r]
def tab(res):
    return pd.DataFrame([dict(patient=x['pid'],periode=x['per'],horizon=x['h'],bras=x['arm'],config=x['cfg'],fraction=x['frac'],role=x['role'],**metrics(x['pred']-x['y'],x['y'],abs(x['anchor']-x['y']))) for x in res])
def main(a):
    if a=='verrou': return verrou()
    verifier()
    if a=='grille':
        d=tab(run([(p,q,h,tuple(CFG),(1.,)) for h in (60,90,120) for p in P for q in ('P1','P2')],'train')); d.to_csv(E/'GRILLE.csv',index=False)
        g=d[d.role=='evaluation'].groupby('config').MARD.mean(); print(g, d[d.role=='evaluation'].pivot_table(index='bras',columns='config',values='MARD'))
        (E/'CONFIG_ETAPE1.json').write_text(json.dumps(dict(config=g.idxmin(),scores=g.to_dict())))
    else:
        c=json.loads((E/'CONFIG_ETAPE1.json').read_text())['config']; per=('P1','P2') if a=='plis' else ('FULL',)
        if a=='select':
            f=E/'CHOIX_ETAPE1_LOCK.json'; assert not f.exists(),'SELECT deja ouvert'
            f.write_text(json.dumps(dict(config=c,plis_sha256=sha(E/'METRIQUES_PLIS.csv'),protocole=sha(E/'PROTOCOLE_ETAPE_1_LOCK.json'),ouverture_SELECT=dt.datetime.now().isoformat(timespec='seconds')),indent=1))
        res=run([(p,q,h,(c,),(.25,.5,1.)) for h in H[::-1] for p in P for q in per],'train' if a=='plis' else 'select')
        tab(res).to_csv(E/('METRIQUES_PLIS.csv' if a=='plis' else 'METRIQUES_SELECT.csv'),index=False)
        w=[]
        for x in res:
            if x['frac']==1. and x['role']=='evaluation': w.append(pd.DataFrame(dict(patient=x['pid'],partition='SELECT' if a=='select' else x['per'],horizon=x['h'],bras=x['arm'],t=x['t'],cible=x['y'],ancre=x['anchor'],prediction=x['pred'])))
        w=pd.concat(w).pivot_table(index=['patient','partition','horizon','t','cible','ancre'],columns='bras',values='prediction').reset_index()
        w.to_csv(E/f'PREDICTIONS_{a.upper()}.csv.gz',index=False,float_format='%.5f'); print(a,len(w))
if __name__=='__main__': main(sys.argv[1])
