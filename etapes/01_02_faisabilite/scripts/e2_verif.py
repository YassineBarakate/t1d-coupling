import os
import json,numpy as np
from pathlib import Path
E=Path(os.path.join(os.environ['T1D_SORTIES'], 'T1D_V6_ETAPES_1_2', 'etape2')); n=k=0
for f in (E/'ecarte_avant_complements/runs').glob('*/fini.json'):
    g=E/'runs'/f.parent.name/'fini.json'; n+=1; k+=json.loads(f.read_text())['final']==json.loads(g.read_text())['final']
print('poids finaux identiques au bit :',k,'/',n)
D={}
for f in (E/'runs').glob('G_*/evaluation.npz'):
    D.setdefault(f.parent.name.split('_')[2],[]).append(np.exp(np.load(f)['delta']))
for p,v in D.items(): v=np.concatenate(v); print('G facteur Gp0',p,np.quantile(v,[0,.05,.5,.95,1]).round(3))
L=[json.loads(f.read_text()) for f in (E/'runs').glob('*/fini.json')]; print('ajustements',len(L),'calcul total min',sum(x['sec'] for x in L)/60)
import collections; o=collections.defaultdict(set); [o[(x['patient'],x['pli'],x['graine'])].add(x['ordre']) for x in L]; print('ordres de lots identiques entre bras',all(len(v)==1 for v in o.values()))
