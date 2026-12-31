"""Tests avant verrou. Ecrit sorties\\TESTS_3B.json."""
from commun import *
import re,shutil,tempfile,acces,b_origines as bo,v3_core as core; from modeles3b import *; from scipy.integrate import solve_ivp
R={}
def t(n,ok,**k): R[n]=dict(resultat='PASS' if ok else 'FAIL',**k); print(R[n]['resultat'],n,k,flush=True)
L=verifier('DECOUPAGE_3B_LOCK'); rng=np.random.default_rng(5); p=pop()
# 1 causalite
mx=0; diff=0
for s in ('Loop','ReplaceBG','AZT1D'):
    r=bo.grille(acces.patient(s,L['DEV'][s][0],bo.P)); k,_=bo.origines(r,'DEV',False); k=k[rng.choice(len(k),6,replace=False)]; a,_=bo.variables(r,k)
    for j,kk in enumerate(k):
        q={c:(v.copy() if isinstance(v,np.ndarray) else v) for c,v in r.items()}; q['CGM'][kk+1:]=rng.uniform(50,390,len(q['CGM'])-kk-1)
        for c in ('basal','bolus','insulin','carbs'): q[c][kk:]=rng.uniform(0,30,len(q[c])-kk)
        b,_=bo.variables(q,np.array([kk])); mx=max(mx,*(float(np.nanmax(np.abs(a[c][j]-b[c][0]))) if np.isfinite(a[c][j]).any() else 0. for c in a))
        q2={c:(v.copy() if isinstance(v,np.ndarray) else v) for c,v in r.items()}; q2['bolus'][kk-1]=7.; diff+=abs(bo.variables(q2,np.array([kk]))[0]['x'][0]-a['x'][j]).max()>0
t('causalite : futur et ligne insuline t modifies',mx==0,ecart_max=mx,origines=18); t('la ligne t-5 est bien utilisee',diff==18)
# 2 unites
n=600; b=np.repeat(rng.uniform(.02,.2,n//12),12); B=np.where(rng.random(n)<.03,rng.uniform(1,6,n),0); C=np.where(rng.random(n)<.03,rng.uniform(10,60,n),0); Z=bo.cascade5(b,B,C,bo.PHI,bo.GAM,core.NU); q=dict(u=np.repeat(b/5,5),B=np.zeros(5*n),D=np.zeros(5*n)); q['B'][::5]=B; q['D'][::5]=C; z1=core.cascade(q); e=max(abs(Z[k]-(z1[5*k]-np.r_[B[k],0,0,0,core.NU*C[k],0])).max() for k in range(1,n))
t('unites : cascade 5 min = cascade 1 min du projet (U/min, U, g)',e<1e-9,ecart_max=float(e)); t('unites : 180,156 mg/dL = 10 mmol/L',abs(180.156/MG-10)<1e-12)
# 3 solveur de reference
z=np.array(charge('DEV','z')[::53357],float)[:16]; u=np.array(charge('DEV','u')[::53357],float)[:16]; g=np.array(charge('DEV','gp0')[::53357],float)[:16]; g0=np.array(charge('DEV','g0')[::53357],float)[:16]; td=np.array(charge('DEV','tdd')[::53357],float)[:16]; q,pr=physique(z,u,g,td,p); r=rapport(td,p['TDD_reference']); kin=core.replace(K,SG=p['SG']) if hasattr(core,'replace') else v5.replace(K,SG=p['SG']); A,rho=v5.sensor_matrix(K.tauC); eg=es=0
for j in range(len(z)):
    ki=p['kappa_I']*r[j]; x0=np.array([g[j],ki*z[j,3],z[j,2],z[j,0],z[j,1],.85*z[j,4],.85*z[j,5],g0[j]]); s_=core.reference_solution(np.arange(0,121,5.),[],[(0.,u[j]*60)],(ki,p['kappa_M'],p['Gref']),kin,x0); eg=max(eg,abs(s_[:,0]-pr[j]).max()); es=max(es,abs(s_[1:,7]-(pr[j]@A+g0[j]*rho)).max())
t('solveur de reference : prior plasma et capteur (mmol/L)',eg<.05 and es<.05,plasma_max=float(eg),capteur_max=float(es),cas=len(z))
# 4 reseaux
J=Jeu('TRAIN',True,np.r_[0:6000,1000000:1006000]); E=Jeu('DEV',False,np.r_[0:4000,900000:904000]); nets={b:creer(b,149,J.c.shape[1]) for b in BRAS}; np_={b:sum(v.numel() for v in n.parameters()) for b,n in nets.items()}
t('parametres a 5 % pres',max(np_.values())/min(np_.values())<1.05,**np_); t('initialisation : encodeur identique, S=P0=P',len({poids_sha(n.enc.state_dict()) for n in nets.values()})==1 and len({poids_sha(nets[b].state_dict()) for b in ('S','P0','P')})==1)
i=torch.arange(256,device=DEV); pos=True; anc=0.
for b,n in nets.items():
    m=creer(b,1,J.c.shape[1]); [v.data.mul_(20) for v in m.parameters()]; y,gp=m(J.x[i]*5,J.c[i]*5,J.base(b,i),J.g0[i]); pos&=bool(torch.isfinite(y).all()&(y>0).all()); 
    if gp is not None: pos&=bool((gp>0).all()); anc=max(anc,float((gp[:,0]-J.gp0[i]).abs().max()))
t('positivite, poids x20 et entrees x5',pos); gx=np.array([7.,8.6,6.3,9.7,8.2]); cur=6.2; vv=[]
for j in range(4): cur=solve_ivp(lambda tt,yy:(gx[j]+(gx[j+1]-gx[j])*tt/5-yy)/K.tauC,(0,5),[cur],method='DOP853',rtol=1e-12,atol=1e-13).y[0,-1]; vv.append(cur)
a4=gx@A[:5,:4]+6.2*rho[:4]; t('ancrage : plasma a t et capteur parti de la mesure',anc==0 and abs(np.array(vv)-a4).max()<1e-9,plasma=anc,capteur_vs_solveur=float(abs(np.array(vv)-a4).max()))
def fd(b):
    n=creer(b,3,J.c.shape[1]).double(); i=torch.arange(64,device=DEV); Q=type('Q',(),{})(); [setattr(Q,k,getattr(J,k).double() if torch.is_tensor(getattr(J,k)) else getattr(J,k)) for k in ('x','c','y','g0','gp0','w','q','prior','ech')]; Q.base=lambda b,i:Jeu.base(Q,b,i); global WT; import modeles3b as mm; sv=mm.WT; mm.WT=sv.double(); lam=1. if b=='P' else 0.; f=lambda:(lambda o,h:o+lam*h)(*perte(Q,n,i,lam)); l=f(); g=torch.autograd.grad(l,list(n.parameters())); e=0; nul=sum(float(v.abs().max())==0 for v in g)
    for v,gg in list(zip(n.parameters(),g))[::4]:
        k=int(gg.abs().argmax()); h=1e-6; w=v.data.view(-1); o=w[k].item(); w[k]=o+h; a=f().item(); w[k]=o-h; c=f().item(); w[k]=o; e=max(e,abs((a-c)/2/h-gg.view(-1)[k].item())/max(1e-6,abs(gg.view(-1)[k].item())))
    mm.WT=sv; return e,nul
g_={b:fd(b) for b in BRAS}; t('gradients : autodiff = differences finies, aucun nul',all(e<1e-3 and n==0 for e,n in g_.values()),ecart_relatif_max=max(e for e,_ in g_.values()))
d=Path(tempfile.mkdtemp(dir=S)); a,_=entrainer(J,E,'P',149,1e-3,d/'a',epochs=3); entrainer(J,E,'P',149,1e-3,d/'b',stop=1,epochs=3); c,_=entrainer(J,E,'P',149,1e-3,d/'b',epochs=3); t('reprise : identique au bit pres',poids_sha(a.state_dict())==poids_sha(c.state_dict()) and sha(d/'a/meilleur.pt')!='' and lire(d/'a/fini.json')['DEV_long']==lire(d/'b/fini.json')['DEV_long']); shutil.rmtree(d)
# 5 fuites et scelles
kk=lambda x:{(s,i) for s,l in L[x].items() for i in l}; te=pd.read_pickle(A3/'sorties/passe1_test.pkl'); te=set(zip(te.s,te.i)); t('patients : TRAIN, DEV, VALIDATION disjoints ; DEV et VALIDATION absents de TEST',not kk('TRAIN')&kk('DEV') and not (kk('TRAIN')|kk('DEV'))&kk('VALIDATION') and not (kk('DEV')|kk('VALIDATION'))&te)
r=bo.grille(acces.patient('Loop',L['communs']['Loop'][0],bo.P)) if L['communs']['Loop'][0] in L['TRAIN']['Loop'] else None
if r is not None: k,_=bo.origines(r,'TRAIN',True); t('patients communs : derniere cible 24 h avant la fin',k.max()+24<=len(r['CGM'])-288,marge_pas=int(len(r['CGM'])-(k.max()+24)))
ok=True
for s,i in [(s,l[0]) for s,l in L['VALIDATION'].items()]:
    try: acces.patient(s,i,bo.P); ok=False
    except acces.ValidationFermee: pass
for s in ('PEDAP','OhioT1DM','T1D-UOM'):
    try: acces.patient(s,'x',bo.P); ok=False
    except acces.EtudeFermee: pass
try: acces.lire_test(['CGM']); ok=False
except acces.TestScelle: pass
MO=re.compile(r'(ParquetFile|read_table|read_parquet|read_schema)\('); ok&=not any(MO.search(f.read_text(encoding='utf-8-sig')) for f in Path('.').glob('*.py') if f.name not in ('acces.py','tests3b.py')); t('scelles : VALIDATION, etudes reservees, TEST',ok)
(S/'TESTS_3B.json').write_text(json.dumps(dict(date=maintenant(),tests=R),ensure_ascii=False,indent=1),encoding='utf-8'); print('BILAN','PASS' if all(v['resultat']=='PASS' for v in R.values()) else 'FAIL',len(R))
