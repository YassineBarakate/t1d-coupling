import os
import json,hashlib,csv
from pathlib import Path
import numpy as np
O=Path(__file__).resolve().parent.parent
R=Path(os.path.join(os.environ['T1D_DONNEES'], 'archive_v5')); I=R/'T1D_V5_ADVANCED_COMPACT_EXTENDED/inputs'
P=('PAT1','PAT2','PAT3','PAT4'); H=(5,10,15,30,60,90,120); HI=np.array(H)//5-1
EXP=np.array([2.7745,5.1749,7.3654,12.9430,21.1897,26.2704,30.1082]); EN=dict(train=40461,select=8067,test=13489)
cnt={}; M=[]; N=[]; ali={}; plis={}
for p in P:
    s=dict(np.load(I/f'evaluation/{p}_support.npz')); c=dict(np.load(I/f'evaluation/{p}_clinical.npz')); tr=dict(np.load(I/f'train/{p}_support.npz'))
    cnt[p]={str(k):int(n) for k,n in zip(*np.unique(s['split'],return_counts=True))}
    q=s['split']=='train'
    ali[p]=dict(train_identique_t=bool(np.array_equal(s['t'][q],tr['t'])),
      train_identique_cible=bool(np.allclose(np.where(s['mask'][q],s['y'][q],0),np.where(tr['mask'],tr['y'],0),atol=2e-6)),
      ancre_egale_cgm_a_t=bool(np.array_equal(s['anchor'],c['y'][s['t']//5])))
    t=tr['t']; c6,c8=int(t[len(t)*60//100]),int(t[len(t)*80//100])
    plis[p]=dict(P1=[int((t+120<c6).sum()),int(((t>=c6)&(t+120<c8)).sum())],P2=[int((t+120<c8).sum()),int((t>=c8).sum())])
    e=s['split']=='test'; y=s['y'][e][:,HI].astype(float); m=s['mask'][e][:,HI]&np.isfinite(y)&(y>0); a=s['anchor'][e].astype(float)[:,None]
    M.append([100*np.mean((abs(a-y)/np.where(m,y,1))[m[:,j],j]) for j in range(7)]); N.append(m.sum(0).tolist())
tot={k:sum(cnt[p].get(k,0) for p in P) for k in ('train','select','cal','test')}
mac=np.mean(M,0); d=mac-EXP
plt={k:[sum(plis[p][k][i] for p in P) for i in (0,1)] for k in ('P1','P2')}
inv={}
with open(R/'SAUVEGARDE_MIGRATION_CODEX/02_INVENTAIRE_FICHIERS.csv',encoding='utf-8-sig',newline='') as f:
    for r in csv.DictReader(f): inv[r['chemin_absolu_windows'].lower().replace('/','\\')]=r['sha256']
sh={}
fs=[*I.rglob('*.npz'),R/'T1D_V5_ADVANCED_COMPACT_EXTENDED/design.py',R/'T1D_P6_LOSS_PINN/pilot.py',R/'T1D_P6_LOSS_PINN/RAPPORT_P6.md',R/'T1D_P5_IDENTIFIABILITE_DYNAMIQUE/p5.py',R/'T1D_P5_IDENTIFIABILITE_DYNAMIQUE/PARAMETER_ESTIMATES.csv',R/'T1D_P5_IDENTIFIABILITE_DYNAMIQUE/SELECTION_INTERNAL.csv']
for f in fs:
    h=hashlib.sha256(f.read_bytes()).hexdigest(); w=inv.get(str(f).lower(),''); sh[str(f.relative_to(R))]=dict(sha256=h,inventaire='identique' if h==w.lower() else ('absent' if not w else 'DIFFERENT'))
r=dict(effectifs=tot,effectifs_attendus=EN,effectifs_ok=all(tot[k]==n for k,n in EN.items()),par_patient=cnt,plis=plt,plis_attendus=dict(P1=[24179,7996],P2=[32271,8094]),
 plis_ok=plt==dict(P1=[24179,7996],P2=[32271,8094]),alignement=ali,horizons=H,persistance_test=mac.tolist(),attendu=EXP.tolist(),ecart=d.tolist(),ecart_max=float(abs(d).max()),persistance_ok=bool((abs(d)<=.001).all()),n_cibles_test_par_horizon=np.sum(N,0).tolist(),empreintes=sh)
(O/'ETAPE_0_CONTROLES.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
from collections import Counter
print({k:v for k,v in r.items() if k!='empreintes'}); print(Counter(x['inventaire'] for x in sh.values()))
