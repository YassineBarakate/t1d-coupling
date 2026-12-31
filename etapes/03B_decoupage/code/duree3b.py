"""Duree : une epoque par bras, non retenue."""
from modeles3b import *; import tempfile,shutil
t=time.perf_counter(); J=Jeu('TRAIN',True); E=Jeu('DEV'); print('chargement',round(time.perf_counter()-t,1),'s',J.n,E.n); d=Path(tempfile.mkdtemp(dir=S)); r={}
for b in BRAS: _,h=entrainer(J,E,b,7,1e-3,d/b,stop=1); r[b]=h[0]['sec']; print(b,round(h[0]['sec'],1),'s',flush=True)
shutil.rmtree(d); tot=(EPOCHS*3*sum(r.values())+EPOCHS*2*r['D'])/3600; print('total reseaux + reglage (h)',round(tot,2),'VRAM Mio',round(torch.cuda.max_memory_allocated()/2**20)); (S/'DUREE_3B.json').write_text(json.dumps(dict(secondes_par_epoque=r,total_h=tot,VRAM_Mio=torch.cuda.max_memory_allocated()/2**20)))
