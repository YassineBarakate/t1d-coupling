import os, sys
import json,sys,platform,subprocess,time,importlib.metadata as im,datetime as dt
from pathlib import Path
import torch
O=Path(__file__).resolve().parent.parent; EXE=sys.executable
assert Path(sys.executable)==Path(EXE) and sys.dont_write_bytecode
assert torch.cuda.is_available(),'CUDA absent : arret, pas de repli CPU'
d=torch.device('cuda:0'); free,total=torch.cuda.mem_get_info(d)
g=torch.Generator().manual_seed(149); a=torch.randn(1024,1024,generator=g); w=torch.randn(1024,1024,generator=g)
t=time.perf_counter(); x=a.to(d).requires_grad_(); y=(x@w.to(d)); y.square().mean().backward(); torch.cuda.synchronize(); el=time.perf_counter()-t
z=a.clone().requires_grad_(); yy=z@w; yy.square().mean().backward()
ef=float((y.detach().cpu()-yy.detach()).abs().max()); eg=float((x.grad.cpu()-z.grad).abs().max())
ok=y.device.type=='cuda' and x.grad.device.type=='cuda' and ef<1e-2 and eg<1e-4
smi=subprocess.run(['nvidia-smi','--query-gpu=name,driver_version,memory.total,memory.free,memory.used','--format=csv,noheader'],capture_output=True,text=True,check=True).stdout.strip()
fr=subprocess.run([EXE,'-B','-m','pip','freeze'],capture_output=True,text=True,check=True).stdout.splitlines()
def v(n):
    try:return im.version(n)
    except im.PackageNotFoundError:return None
pk={n:v(n) for n in ('torch','numpy','pandas','scipy','scikit-learn','numba','matplotlib','lightgbm')}
exp=dict(python='3.13.5',torch='2.11.0+cu128',cuda=True,gpu='RTX 4060')
got=dict(python=platform.python_version(),torch=torch.__version__,cuda=True,gpu=torch.cuda.get_device_name(0))
match=got['python']==exp['python'] and got['torch']==exp['torch'] and exp['gpu'] in got['gpu']
r=dict(date=dt.datetime.now().isoformat(timespec='seconds'),executable=sys.executable,python_complet=sys.version,systeme=platform.platform(),
 attendu=exp,obtenu=got,conforme=match,cuda_runtime=torch.version.cuda,cudnn=torch.backends.cudnn.version(),nvidia_smi=smi,
 vram_total_Mio=round(total/2**20),vram_libre_Mio=round(free/2**20),
 calcul_cuda=dict(operation='produit 1024x1024 et retropropagation, compares au CPU',duree_s=round(el,3),ecart_max_sortie=ef,ecart_max_gradient=eg,verdict='PASS' if ok else 'FAIL'),
 paquets=pk,installation_effectuee=False,pip_freeze=fr)
(O/'ENVIRONNEMENT.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
r['pip_freeze']=f'{len(fr)} lignes'; print(json.dumps(r,ensure_ascii=False,indent=1))
