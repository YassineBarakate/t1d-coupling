from bras import *
import shutil
out=[]; tmp=O/'etape2/mesure'; shutil.rmtree(tmp,ignore_errors=True)
for pid in P:
    for per in ('P1','P2'):
        for pr in ('HUBER','P+'): 
            g=gains(pid,per,pr); print(pid,per,pr,g['HUBER'].get('choix'),np.round(g['HUBER']['theta'],5),'SG',round(g['HUBER']['kinetics']['SG'],5),'tauC',g['HUBER']['kinetics']['tauC'])
p,s=load('PAT1')
for nom,sp in SPEC.items():
    a=time.perf_counter(); D=Donnees(p,s,'P2',sp); b=time.perf_counter(); _,i=entrainer(D,sp,149,tmp/nom); c=time.perf_counter()
    out.append(dict(bras=nom,patient='PAT1',pli='P2',n=len(D.fit),preparation_s=b-a,ajustement_s=c-b,calcul_s=i['sec'],pas=i['pas'],parametres=i['parametres'],vram_max_Mio=torch.cuda.max_memory_allocated()/2**20,perte_debut=i['hist'][0]['obs'],perte_fin=i['hist'][-1]['obs'])); print(out[-1],flush=True)
(O/'etape2/MESURE_DUREE.json').write_text(json.dumps(out,indent=1)); shutil.rmtree(tmp)
