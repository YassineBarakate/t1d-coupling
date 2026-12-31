"""Tests de l'etape 2 : rejeu d'A1 archive, causalite, positivite, ancrage, gradients, initialisation, reprise."""
from bras import *
import shutil,sys
T=[]; 
def ok(n,c,**k): T.append(dict(test=n,verdict='PASS' if c else 'FAIL',**k)); print(T[-1],flush=True)
for pid in P:
    for per,fo in (('P1',2),('P2',3)):
        r=verifier_pplus(pid,per,fo); ok(f'P+ sans fuite {pid} {per}',r['marge_min']>0,**r)
# 1. rejeu d'A1 archive (P2) : memes MARD de validation que validation.json
for pid in P:
    rd=R/f'T1D_V5_ADVANCED_COMPACT_EXTENDED/runs/G2_ANCHOR_60_C_{pid}_P2_s149_h0'
    if not rd.exists(): ok('rejeu A1 archive '+pid,False,raison='absent'); continue
    p,s=load(pid); D=Donnees(p,s,'P2',SPEC['B0']); n=Modele(D,SPEC['B0'],149); n.base.load_state_dict(torch.load(rd/'chosen.pt',map_location='cpu',weights_only=True)['state']); y,_,_=prevoir(D,n,D.val)
    ref={r['horizon']:r['MARD'] for r in json.loads((rd/'validation.json').read_text())}; m=s['mask'][D.val][:,HI]; yy=s['y'][D.val][:,HI].astype(float)
    e=max(abs(100*np.mean(abs(y[m[:,j],j]/yy[m[:,j],j]-1))-ref[h]) for j,h in enumerate(H)); ok('rejeu A1 archive '+pid,e<1e-3,ecart_max_MARD=e)
g=np.random.default_rng(3); pid='PAT2'; p,s=load(pid); t=s['t']; ref_init=None
for nom,sp in SPEC.items():
    D=Donnees(p,s,'P1',sp); T0=int(t[D.fit[-1]])+120; q={k:(v.copy() if isinstance(v,np.ndarray) else v) for k,v in p.items()}
    # 2. causalite : tout le futur apres T0 perturbe ; normalisations et sorties des origines <= T0 inchangees
    q['y'][T0//5+1:]=g.random(len(q['y'])-T0//5-1)*15+3; q['valid'][T0//5+1:]=True
    for k in ('u','B','D'): q[k][T0+1:]+=g.random(len(q[k])-T0-1)
    tx=t[:,None]//5+np.arange(1,25); s2=dict(s,mask=q['valid'][tx]); s2['y']=np.where(s2['mask'],q['y'][tx],0).astype(s['y'].dtype); s2['anchor']=q['y'][t//5].astype(s['anchor'].dtype)
    D2=Donnees(q,s2,'P1',sp); n=Modele(D,sp,149)
    with torch.no_grad():
        for w in n.parameters():
            if float(w.abs().sum())==0: w.normal_(0,.05,generator=torch.Generator(device=DEV).manual_seed(5))   # rend les ajouts actifs
    ix=np.flatnonzero(t<=T0)[-400:]; a=prevoir(D,n,ix); b=prevoir(D2,n,ix); e=max(float(abs(u-v).max()) for u,v in zip(a,b))
    ok('causalite '+nom,e==0 and D.norm==D2.norm,ecart=e)
    # 3. positivite et ancrage : CGM initial = mesure ; Gp0 borne
    gp0=D.d.base[ix,0].cpu().numpy(); r=a[1]/gp0; ok('positivite et borne Gp0 '+nom,a[0].min()>0 and r.min()>=np.exp(-BORNE)-1e-5 and r.max()<=np.exp(BORNE)+1e-5,ratio_min=float(r.min()),ratio_max=float(r.max()))
    ok('ancrage CGM '+nom,torch.equal(D.d.gs[ix].cpu(),torch.as_tensor(p['y'][t[ix]//5],dtype=torch.float32)))
    # 4. initialisation : base identique a B0 (G, F, B1) et sortie identique a B0 pour G et F
    n=Modele(D,sp,149); h=poids_sha(n.base.state_dict()); y0=prevoir(D,n,ix)[0]
    if nom=='B0': ref_init,ref_y=h,y0
    elif nom in('G','F'): ok('initialisation '+nom,h==ref_init and np.array_equal(y0,ref_y))
    elif nom=='B1': ok('initialisation B1',h==ref_init)
    # 5. gradients finis, non nuls, dont les ajouts ; difference finie en double precision impossible sur float32 -> verification directionnelle
    c=coef(s['mask'][D.fit],DEV); i=D.fit[:256]; obs,phy=perte(D,n,i,c); (obs*len(D.fit)/256+LAM*phy/256).backward(); gr={k:w.grad for k,w in n.named_parameters()}
    add=[k for k in gr if k in('g.2.weight','f.weight')]; fin=all(v is not None and torch.isfinite(v).all() for v in gr.values())
    v=[w.grad.clone() for w in n.parameters()]; nn_=float(sum((x**2).sum() for x in v)); eps=2e-3/max(nn_**.5,1e-9); L=[]
    for sg in (1,-1):
        with torch.no_grad(): [w.add_(sg*eps*x*(1 if sg==1 else 2)) for w,x in zip(n.parameters(),v)]
        o_,f_=perte(D,n,i,c); L.append(float(o_.double()*len(D.fit)/256+LAM*f_.double()/256))
    fd=(L[0]-L[1])/(2*eps); ok('gradients '+nom,fin and all(float(gr[k].abs().sum())>0 for k in add) and abs(fd/nn_-1)<.05,rapport_diff_finie=fd/nn_)
# 6. reprise : 4 epoques d'un trait == 2 + reprise + 2 ; ordre des lots identique
tmp=O/'etape2/tests_reprise'; shutil.rmtree(tmp,ignore_errors=True)
for nom in ('G','F'):
    D=Donnees(p,s,'P1',SPEC[nom]); a=entrainer(D,SPEC[nom],149,tmp/(nom+'_a'),stop=4)[1]; entrainer(D,SPEC[nom],149,tmp/(nom+'_b'),stop=2); b=entrainer(D,SPEC[nom],149,tmp/(nom+'_b'),stop=4)[1]
    ok('reprise '+nom,a['final']==b['final'] and a['ordre']==b['ordre'],identique_au_bit=a['final']==b['final'])
shutil.rmtree(tmp)
v=all(x['verdict']=='PASS' for x in T); (O/'etape2/TESTS_ETAPE_2.json').write_text(json.dumps(dict(verdict='PASS' if v else 'FAIL',tests=T),indent=1)); print('GLOBAL',v)
